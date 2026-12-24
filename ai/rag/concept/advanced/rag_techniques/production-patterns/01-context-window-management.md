---
title: Context Window 管理（upstream / midstream / downstream）
aliases: [context window limits, token budget, prompt assembly, token allocation]
tags: [rag, production, context-window, token-budget]
created: 2026-08-17
related:
  - "[[02-asynchronous-verification-updates]]"
  - "[[01-cross-encoders-and-rerankers]]"
  - "[[01-cjk-basics]]"
  - "[[01-radix-tries-and-caching]]"
---
# Context Window 管理

> [!summary] TL;DR
> - Context window = system prompt + 對話歷史 + 檢索 context + user query + **輸出保留（`max_tokens`）**。輸入 + 輸出超過上限，請求會失敗或被截斷。
> - 三層策略（依 pipeline 位置）：**upstream** 控制進來多少（token 預算檢索、chunk 大小、壓縮、rerank 縮到 top-K、parent-child）；**midstream** 在組 prompt 時給每個元件分配預算、截斷歷史；**downstream** 只做送出前的最後把關（用目標模型的 tokenizer 算組好的 prompt + `max_tokens`）。
> - 原筆記的 token counter 有 bug：函式收了 `chat_history` 卻**完全沒算、也沒放進 prompt**（**實測**：20 輪歷史被靜默忽略）。本篇附上修正版並實測。
> - 原筆記用 `cl100k_base`；GPT-4o 系列用的是 `o200k_base`，中文 token 數差很多（見 [chunking/01](../chunking/01-cjk-basics.md) <u>Section 3</u>）。**要用目標模型自己的 tokenizer**。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、tiktoken 0.14.0。
> - <u>Section 4</u> 的 code 是實測。<u>Section 1</u>–<u>Section 3</u> 的數字（250–500 tokens 的 chunk、8k window 的分配比例）是原筆記的經驗值，**未實測**。
> - 原筆記開頭用「產業的最前端 / 末端」解釋 upstream / downstream，那是供應鏈的定義；這裡改成 pipeline 的意思。
> - 原筆記把 rerank、parent-child 放在 downstream（「系統架構」）；它們發生在組 prompt **之前**，依 pipeline 位置應該屬於 upstream，2026-10-19 搬到 <u>Section 2.2</u>。Downstream 只留送出前的檢查。

---
## 1. 三層策略總覽

### 1.1 圖解

用 <u>Section 4.2</u> 實測的 request（8,192-token window、query「How do I fix deadlocks?」）對應三層：

```mermaid
flowchart LR
    subgraph UP["Upstream：控制撈進來多少"]
        U1["檢索回 30 個 chunk<br>依相關度排序"] --> U2["不固定 k<br>依 token 預算挑"]
    end
    subgraph MID["Midstream：組 prompt"]
        M1["20 輪歷史 → 只留最近 9 輪<br>1,395 / 1,500 tokens"] --> M2["剩下 5,684 tokens 給 context<br>放進 18 / 30 個 chunk"]
    end
    subgraph DOWN["Downstream：送出前把關"]
        D1["prompt 6,902 + max_output 1,000<br>≤ 8,192 ✅"]
    end
    UP --> MID --> DOWN --> API["LLM API"]
```

>Upstream 的 rerank、parent-child（<u>Section 2.2</u>）不在這個實測裡，沒有數字；實測的 30 個 chunk 是直接當成已排序的檢索結果。

| 層 | 在 pipeline 的哪裡 | 回答的問題 | 筆記裡的手段 |
| :-- | :-- | :-- | :-- |
| **Upstream**（上游） | chunking、檢索、rerank | 要撈多少東西、哪些東西進來？ | 資料流的上游，從 chunking、檢索到 rerank，決定「有多少東西、哪些東西被撈進來」。<br/> 不固定 `k`，改用 token 預算挑 chunk；chunk 控制在 250–500 tokens；先壓縮或摘要（<u>Section 2.1</u>）；rerank 縮到 top 3–5、parent-child（<u>Section 2.2</u>） |
| **Midstream**（中段） | 組 prompt | 撈進來的東西、歷史、system prompt 怎麼分預算？ | 中段，把撈到的東西和歷史、system prompt 組成最終 prompt。<br/> 每個元件分配固定預算；對話歷史用 sliding window 截斷；一定要幫 `max_tokens` 留位置（<u>Section 3</u>） |
| **Downstream**（下游） | 靠近送出 API 的一端 | 送出前怎麼確保不超限？ | 用目標模型的 tokenizer 算組好的整段 prompt + `max_tokens`（<u>Section 5.1</u>） |

判斷一個手段屬於哪一層，看它**在組 prompt 之前、之中、還是之後**作用，而不是看它是不是「架構層面」的做法。

---
## 2. Upstream：chunking、檢索與 rerank

### 2.1 做法

控制 context window 最簡單的方法，是控制有多少檢索資料進入 prompt：

- **用 token 預算檢索**：不要固定撈 `k=10` 份，而是設嚴格的 token 預算（例如 context 最多 3,000 tokens），持續加入相關 chunk 直到預算用完。
- **chunk 不要太大**：原筆記建議 250–500 tokens 是保留語意和節省空間的平衡點（**未實測**）。CJK 用字元數控制會不準，見 [chunking/01](../chunking/01-cjk-basics.md) <u>Section 3</u>。
- **語意壓縮 / 摘要**：
  - **Contextual compression**：用較小較快的模型（或 LLMLingua 這類工具）先刪掉檢索 chunk 裡多餘的字和不相關的句子，再放進 prompt。
  - **Map-reduce / refine**：一定要摘要長文件時，分批平行或迭代彙整，不要把原文一次塞進同一個 prompt。

---
### 2.2 檢索後、組 prompt 前：縮小候選

這兩個做法以前被歸在 downstream，但它們決定的是「哪些 chunk 進得了 midstream」，所以屬於 upstream：

- **Rerank（cross-encoder）**：初步 vector search 會撈回低相關的 chunk 浪費空間。把 top K（例如 k=20）交給 reranker（Cohere Rerank、BGE-Rerank），只留最高分的 3–5 個。見 [reranking/01](../reranking/01-cross-encoders-and-rerankers.md)。
- **Parent-child / 階層式檢索**：用小 chunk（例如 100–200 tokens）做細粒度的向量搜尋，但存著指向 parent chunk（或摘要）的參照，只在高度相關時才把 parent 放進 prompt。

---
## 3. Midstream：動態組 prompt

### 3.1 Token 分配預算

在 runtime **動態**計算並管理 prompt token。把總 context window 切成幾個預算：

| 元件 | 範例分配（8k window） | 說明 |
| :-- | :-- | :-- |
| System instruction | ~500 tokens | 固定的基本規則 |
| Chat history | ~1,500 tokens | 會變動，要 rolling window 截斷 |
| Retrieved context（RAG） | ~4,000 tokens | 動態上限，依歷史和輸入調整 |
| User query | ~500 tokens | 使用者輸入 |
| Output buffer（`max_tokens`） | ~1,500 tokens | **關鍵**：保留給模型生成的空間 |

> [!warning] 一定要幫 `max_tokens` 留位置
> 輸入 token + 輸出 token > context 上限時，請求會失敗或輸出被突然截斷。只算輸入是最常見的漏洞。

---
### 3.2 截斷與歷史管理

- **Sliding window 歷史**：刪掉較舊的對話輪次，只保留最近 N 輪，或動態塞進歷史的預算內。
- **System message + recency bias**：保留原始 system prompt 和最新的 user query，context 滿了時壓縮或丟掉中間的對話輪次。

---
## 4. 實測：token budget code

### 4.1 原筆記版本的問題

```python
def build_rag_prompt(system_prompt, query, chat_history, chunks, max_context=8192, max_output=1000):
    encoder = tiktoken.get_encoding("cl100k_base")
    sys_tokens = len(encoder.encode(system_prompt))
    query_tokens = len(encoder.encode(query))
    available_budget = max_context - max_output - sys_tokens - query_tokens - 100
    ...  # 依序塞 chunk 直到 available_budget 用完
    return f"{system_prompt}\n\nContext:\n{context_str}\n\nQuery: {query}"
```

傳入約 8,000 tokens 的歷史實測：

```text
sys=6 query=7 budget=7079 used=6860 kept=28/30
```

> [!warning] `chat_history` 被靜默忽略
> 預算算式沒有扣歷史，回傳的 prompt 也沒有放歷史。函式本身不會超限，但歷史整個消失；如果呼叫端之後自己把歷史接上去，就會遠超 8,192。這種錯誤不會有任何錯誤訊息。

---
### 4.2 修正版

```python
import tiktoken

def build_rag_prompt(system_prompt, query, chat_history, chunks,
                     max_context=8192, max_output=1000, history_budget=1500,
                     encoding="o200k_base"):
    enc = tiktoken.get_encoding(encoding)   # 依目標模型選 tokenizer
    n = lambda s: len(enc.encode(s))

    # 1. 固定成本：system + query + 輸出保留 + 安全緩衝
    fixed = n(system_prompt) + n(query) + max_output + 100

    # 2. 對話歷史：從最新往回取，直到 history_budget 用完（sliding window）
    kept_history, used_h = [], 0
    for turn in reversed(chat_history):
        t = n(turn)
        if used_h + t > history_budget:
            break
        kept_history.insert(0, turn); used_h += t

    # 3. 剩下的才給檢索 context（chunks 應該已經依相關度排序）
    context_budget = max_context - fixed - used_h
    selected, used_c = [], 0
    for chunk in chunks:
        t = n(chunk)
        if used_c + t > context_budget:
            break
        selected.append(chunk); used_c += t

    prompt = "\n\n".join([system_prompt, *kept_history, "Context:\n" + "\n\n".join(selected), "Query: " + query])
    print(f"history kept={len(kept_history)}/{len(chat_history)} ({used_h} tok)  "
          f"context budget={context_budget} used={used_c} chunks={len(selected)}/{len(chunks)}  "
          f"prompt={n(prompt)} + max_output={max_output} <= {max_context}: {n(prompt) + max_output <= max_context}")
    return prompt

chunks = [f"Chunk {i}: " + "database deadlock troubleshooting guide " * 60 for i in range(30)]
history = [f"turn {i}: " + "we discussed connection pool settings " * 30 for i in range(20)]
build_rag_prompt("You are a helpful assistant.", "How do I fix deadlocks?", history, chunks)
build_rag_prompt("You are a helpful assistant.", "How do I fix deadlocks?", [], chunks)
```

```text
history kept=9/20 (1395 tok)  context budget=5684 used=5490 chunks=18/30  prompt=6902 + max_output=1000 <= 8192: True
history kept=0/0 (0 tok)  context budget=7079 used=7015 chunks=23/30  prompt=7032 + max_output=1000 <= 8192: True
```

有歷史的那次，8,192 tokens 實際怎麼分：

```mermaid
pie showData
    title 8,192-token window（有歷史的那次）
    "Context：18 個 chunk" : 5490
    "Chat history：9 輪" : 1395
    "max_output 保留" : 1000
    "沒用到（含 100 安全緩衝）" : 290
    "System + query + 分隔字元" : 17
```

- 17 = system 6 + query 7 + 組 prompt 時多出的 4 個 token（分隔字元和 `Context:`、`Query:` 標籤；6,902 − 6 − 7 − 1,395 − 5,490 = 4）。
- 290 = 8,192 − 6,902 − 1,000：其中 100 是安全緩衝；context 預算還剩 194（5,684 − 5,490），但第 19 個 chunk 放不下，所以空著。

- 有歷史時：保留最近 9 輪（1,395 tokens，在 1,500 預算內），context 預算相應縮小，只放 18 個 chunk。
- 沒有歷史時：context 拿到全部剩餘預算，放 23 個 chunk。
- 兩種情況最後都驗證 `prompt + max_output <= max_context`。
- 遇到第一個放不下的 chunk 就 `break`，不會跳過它去塞後面較小的 chunk；因為 chunk 依相關度排序，這樣保證留下的是最相關的連續前段（設計選擇）。

---
### 4.3 限制

- 原筆記的 `cl100k_base` 是 GPT-4 / GPT-3.5 的 tokenizer；GPT-4o 系列是 `o200k_base`。Claude 要用 Anthropic 的 `count_tokens` API，tiktoken 算出來的數字對 Claude 只是近似（**未實測**）。
- `"\n\n".join` 的分隔字元也算 token，所以最後一定要用組好的 `prompt` 再算一次，不能只加總各段。

---
## 5. Downstream：送出前的檢查

### 5.1 做法

- **送出前的 guardrail token 計數**：在呼叫 API 之前，用模型專屬的 tokenizer（OpenAI 用 tiktoken、HuggingFace / Llama 用 transformers 的 tokenizer、Claude 用 Anthropic 的 `count_tokens`）程式化檢查 `prompt + max_tokens` 有沒有超過 context 上限。
- 要算的是**組好的整段 prompt**，不是各段加總：分隔字元也佔 token（<u>Section 4.3</u>）。<u>Section 4.2</u> 修正版最後那行 `prompt=6902 + max_output=1000 <= 8192: True` 就是這個檢查。
- 這一層不再調整內容；檢查沒過代表 upstream 或 midstream 的預算算錯了，要回去修預算，而不是在這裡臨時截斷（**推論**）。

---
## Self-Test

1. Context window 由哪五個部分組成？最常被忘記的是哪一個？
2. Upstream、midstream、downstream 在 RAG pipeline 裡各指什麼？
3. 原筆記的 `build_rag_prompt` 有什麼 bug？為什麼它不會報錯？
4. 修正版為什麼要在最後用組好的 prompt 重新算一次 token？
5. 為什麼不能把 `cl100k_base` 的計數直接套用到 GPT-4o 或 Claude？

<details>
<summary>答案</summary>

1. System prompt、對話歷史、檢索 context、user query、輸出保留（`max_tokens`）。最常忘的是輸出保留。
2. Upstream：chunking、檢索、rerank、parent-child（控制撈進來多少、哪些）；midstream：組 prompt（分配預算、截斷歷史）；downstream：送出前用 tokenizer 檢查組好的 prompt + `max_tokens`。
3. `chat_history` 沒有被計入預算，也沒有被放進 prompt。函式回傳的 prompt 本身不超限，所以不會報錯，歷史只是靜默消失。
4. 段落之間的分隔字元也會產生 token，各段加總會低估。
5. 不同模型的 tokenizer 不同。GPT-4o 用 `o200k_base`，中文實測 718 vs 1127 tokens / 1000 字；Claude 要用 Anthropic 的 `count_tokens`。

</details>
