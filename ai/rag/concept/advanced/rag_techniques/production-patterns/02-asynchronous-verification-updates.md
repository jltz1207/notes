---
title: Asynchronous Verification Updates（先串流答案、背景查核）
aliases: [async verification, background fact-checking, live citation badges]
tags: [rag, production, ux, streaming, citation]
created: 2026-08-17
related:
  - "[[01-context-window-management]]"
---
# Asynchronous Verification Updates

> [!summary] TL;DR
> - UI 設計策略：不讓使用者等整條 pipeline（search → rerank → generate → fact-check）跑完才看到東西，而是拆成 **Fast Stream**（答案立刻串流、citation 先顯示「未驗證」）和 **Background Check**（背景查核，完成後透過 SSE / WebSocket 即時更新 citation 徽章）。
> - 實測模擬（生成 2 句各 0.5 s、查核 1.5 s / 2.0 s）：blocking 模式 **3.0 s** 才顯示第一個字；async 模式 **0.5 s** 就開始顯示，最後一個徽章也在 3.0 s 更新。**總運算時間沒變，只是移出 critical path**。
> - 代價：使用者會先讀到之後被判定「不支持」的句子。UI 必須讓「未驗證」狀態夠明顯，查核失敗時要有清楚的視覺提示。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4（純 `asyncio`）。
> - <u>Section 3</u> 是用 `asyncio.sleep` 模擬延遲的實測；延遲數字是設定值，不是真實 LLM / NLI 模型的量測。原筆記「fact-check 會多 1–3+ 秒」**未實測**。

---
## 1. 流程

### 1.1 為什麼要注意

Fact-check（用小型 NLI 模型或第二次 LLM 呼叫比對答案和來源）很慢。如果它卡在顯示之前，即使生成本身很快，整個系統也感覺很慢。

---
### 1.2 圖解

用 <u>Section 3</u> 模擬的兩句答案和時間點：

```mermaid
sequenceDiagram
    participant U as UI
    participant S as Server
    participant V as Background verifier
    U->>S: User request（t=0）
    Note over S: 生成句子 1（0.5 s）
    S-->>U: t=0.5s SSE text：Product A grew 14% in 2024 [doc_12 未驗證]
    S->>V: 查核 doc_12（1.5 s）
    Note over S: 生成句子 2（0.5 s）
    S-->>U: t=1.0s SSE text：Product B holds 28% of Asia [doc_45 未驗證]
    S->>V: 查核 doc_45（2.0 s）
    V-->>S: doc_12 verified
    S-->>U: t=2.0s SSE badge：doc_12 ✅
    V-->>S: doc_45 NOT supported
    S-->>U: t=3.0s SSE badge：doc_45 ⚠️
```

- 使用者 0.5 s 就開始讀；1.0–3.0 s 之間讀到的第二句，最後被標成 NOT supported。
- 實際系統還會在生成前送 searching / reranking 之類的中間狀態，模擬裡沒有。

1. **立即送出（Fast Stream）**：LLM 生成的文字直接串流到畫面；inline citation 立刻出現，但處於「未驗證」或中性狀態（一般文字、灰色 icon）。
2. **平行查核（Background Task）**：生成完成後（或每生成一句），背景 worker 把答案裡的 claim 和來源文件比對。
3. **即時更新 UI（Live UI Patching）**：每個 citation 查核完，透過同一條串流（SSE / WebSocket）送一個輕量 event。UI 不必重新整理，直接加上視覺標記（綠色勾、標示徽章、信心分數）。

---
## 2. 優點與代價

### 2.1 優點

- **降低感知延遲（perceived latency）**：查核可能多花幾秒，但文字立刻串流，系統感覺是即時的。
- **UI 保持可互動**：後端跑重的驗證邏輯時，畫面仍可閱讀、可操作。
- **透明度建立信任**：使用者看得到 claim *如何*、*何時* 被驗證，而不是盯著 loading spinner。

---
### 2.2 代價（推論自 Section 3 的實測）

- 使用者可能在查核完成前就讀完、甚至複製了之後被判定錯誤的句子。
- 總運算量和總完成時間不變，只是重新安排順序；它改善的是體驗，不是成本。

---
## 3. 實測：blocking vs async 時間軸

### 3.1 code

```python
import asyncio, time

T0 = time.perf_counter()
def log(msg): print(f"t={time.perf_counter() - T0:4.1f}s  {msg}")

ANSWER = [("Product A grew 14% in 2024", "doc_12"), ("Product B holds 28% of Asia", "doc_45")]

async def generate(events: asyncio.Queue):
    for sentence, cite in ANSWER:
        await asyncio.sleep(0.5)                        # 模擬 LLM 串流
        await events.put(("text", f"{sentence} [{cite}: unverified]"))
    await events.put(("generation_done", None))

async def verify(cite: str, events: asyncio.Queue, delay: float, ok: bool):
    await asyncio.sleep(delay)                          # 模擬 NLI / 第二次 LLM 查核
    await events.put(("badge", f"{cite} -> {'verified' if ok else 'NOT supported'}"))

async def main(mode: str):
    global T0; T0 = time.perf_counter()
    events: asyncio.Queue = asyncio.Queue()
    print(f"--- {mode} ---")
    if mode == "blocking":
        await generate(asyncio.Queue())                 # 先全部生成
        await asyncio.gather(verify("doc_12", events, 1.5, True), verify("doc_45", events, 2.0, False))
        log("first content shown to user (everything at once)")
        return
    gen = asyncio.create_task(generate(events))
    checks = []
    while True:
        kind, payload = await events.get()              # 每個 event 就是一個 SSE 訊息
        if kind == "text":
            log(f"SSE text  : {payload}")
            cite = payload.split("[")[1].split(":")[0]
            checks.append(asyncio.create_task(verify(cite, events, 1.5 if cite == "doc_12" else 2.0, cite == "doc_12")))
        elif kind == "badge":
            log(f"SSE badge : {payload}")
        elif kind == "generation_done":
            log("generation done")
        if gen.done() and all(c.done() for c in checks) and events.empty():
            break

asyncio.run(main("blocking"))
asyncio.run(main("async"))
```

---
### 3.2 輸出

```text
--- blocking ---
t= 3.0s  first content shown to user (everything at once)
--- async ---
t= 0.5s  SSE text  : Product A grew 14% in 2024 [doc_12: unverified]
t= 1.0s  SSE text  : Product B holds 28% of Asia [doc_45: unverified]
t= 1.0s  generation done
t= 2.0s  SSE badge : doc_12 -> verified
t= 3.0s  SSE badge : doc_45 -> NOT supported
```

```mermaid
flowchart LR
    subgraph BL["Blocking"]
        b1["0–1.0 s<br>生成 2 句（畫面空白）"] --> b2["1.0–3.0 s<br>平行查核 1.5 s / 2.0 s（畫面空白）"] --> b3["t=3.0s<br>答案和徽章一次出現"]
    end
    subgraph AS["Async"]
        a1["t=0.5s<br>句子 1"] --> a2["t=1.0s<br>句子 2"] --> a3["t=2.0s<br>doc_12 ✅"] --> a4["t=3.0s<br>doc_45 ⚠️"]
    end
```

- 第一個字出現：blocking 3.0 s → async 0.5 s。
- 每句一生成就開始查核（per-sentence），所以 doc_12 在 2.0 s（0.5 + 1.5）就有結果，不必等整段生成完。
- 最後完成時間兩者都是 3.0 s。
- 使用者在 1.0–3.0 s 之間讀到的「Product B holds 28% of Asia」，最後被標成 NOT supported。

---
## Self-Test

1. Async verification 把 pipeline 拆成哪兩個階段？
2. 它降低的是總延遲還是感知延遲？實測數字是多少？
3. 為什麼 per-sentence 查核比「生成完再查核」更快拿到第一個徽章？
4. 這個設計有什麼 UX 風險？

<details>
<summary>答案</summary>

1. Fast Stream（立即串流答案與未驗證 citation）和 Background Check（背景查核、透過 SSE / WebSocket 更新徽章）。
2. 感知延遲。第一個字從 3.0 s 降到 0.5 s；最後完成時間都是 3.0 s。
3. 第一句一生成就開始查核，和第二句的生成重疊（doc_12 在 2.0 s 完成），不必等整段生成完。
4. 使用者可能在查核完成前就讀到、相信或複製之後被判定不支持的內容；「未驗證」狀態和失敗提示必須夠明顯。

</details>
