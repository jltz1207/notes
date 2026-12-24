---
title: LangGraph Node 的五種寫法
aliases: [LangGraph node, closure node, class node, node signature]
tags: [langgraph, agent, python, pattern, dependency-injection]
created: 2026-08-31
related: ["[[02-state-schema]]", "[[04-reducers]]"]
updated: 2026-10-28
---
# LangGraph Node 的五種寫法

> 核心問題：node 的 signature 第一格被 state 佔死，**外部依賴（llm / retriever / client）要從哪裡進去？** 五種寫法都在答這題。

---
## 1. Node 契約

- 任何 callable，第一個參數是 state
- 回傳 partial dict（只含要更新的欄位）、`Command`、或 `None`

---
## 2. 五種寫法

### 2.1 為什麼不能直接多加一個參數

LangGraph 只會用 `(state)` 呼叫 node，不會幫你多傳 llm：

```python
# 想這樣傳 —— 但 graph 不會這樣呼叫，這是錯的
async def finalize(state, llm):        # ❌ graph 只給 state，llm 永遠沒人傳
    ...
graph.add_node("finalize", finalize)
```

要讓 llm 真的進得去，就得在**加進 graph 之前**先把它綁好。綁法有三種，對應下面的 ②③④：

```python
# 綁法 A → 就是 ② closure
graph.add_node("finalize", make_finalize_node(llm))

# 綁法 B → 就是 ③ partial
graph.add_node("finalize", partial(finalize, llm=llm))

# 綁法 C → 就是 ④ class
graph.add_node("finalize", FinalizeNode(llm))
```

---
### 2.2 五種寫法的 code

同一個需求：拿一個 `plain_llm` 呼叫它。

```python
# ① Plain function + global —— 依賴在 import time 建立
plain_llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

async def finalize(state):
    return {"chat_history": [await plain_llm.ainvoke(state.chat_history)]}
```

```python
# ② Closure factory —— 預設選這個
def make_finalize_node(plain_llm):
    """plain_llm must have no tools bound."""     # 依賴前置條件寫這裡
    async def finalize(state):
        return {"chat_history": [await plain_llm.ainvoke(state.chat_history)]}
    return finalize

graph.add_node("finalize", make_finalize_node(plain_llm))
```

```python
# ③ functools.partial —— 依賴少時的簡寫
async def finalize(state, *, plain_llm):
    return {"chat_history": [await plain_llm.ainvoke(state.chat_history)]}

graph.add_node("finalize", partial(finalize, plain_llm=plain_llm))
```

```python
# ④ Class + __call__ —— 只有「需要多個 helper method」才值得
class FinalizeNode:
    def __init__(self, plain_llm):
        self._llm = plain_llm
    def _build_stubs(self, pending): ...          # 能放 private method
    async def __call__(self, state):
        return {"chat_history": [await self._llm.ainvoke(state.chat_history)]}

graph.add_node("finalize", FinalizeNode(plain_llm))
```

```python
# ⑤ Chain 包在 factory 內 —— 已經有現成 LCEL chain 時
def make_finalize_node(plain_llm):
    chain = FINALIZE_PROMPT | plain_llm
    async def finalize(state):
        return {"chat_history": [await chain.ainvoke({"chat_history": state.chat_history})]}
    return finalize
```

---
## 3. 對比

| | ① Global | ② **Closure** | ③ partial | ④ Class | ⑤ Chain |
|---|---|---|---|---|---|
| 依賴建立時機 | import time | build time | build time | build time | build time |
| 可建多個 instance | ✗ | ✓ | ✓ | ✓ | ✓ |
| 能藏 mutable state | 全域（危險） | ✗ | ✗ | ✓（**危險**） | ✗ |
| 多個 private helper | ✗ | 尚可 | ✗ | ✓ | ✗ |
| 依賴前置條件寫哪 | 無處 | docstring | 無處 | `__init__` | docstring |
| 樣板量 | 最少 | 中 | 少 | 最多 | 中 |
| 建議 | 僅**無依賴**時 | **預設** | 依賴少 | 要 helper | 有 chain |

兩條分野線：
1. 依賴由呼叫端決定嗎？ → global 不是，其餘都是（決定可測試性、多租戶）
2. node 能藏 mutable state 嗎？ → class 能，其餘不能（並發服務裡「不能」是優點）

---
## 4. Build time 到底差在哪

「Build time」= 呼叫 factory 那一刻，在專案裡通常是 app startup。

---
### 差異一：建幾次（其實都一樣）

②③④⑤ 的 client 都只建 **1 次**，效能沒差別。真正會爆的是**把 client 建在 node body 內**（反模式）：

```python
async def finalize(state: LookupAgentState) -> dict:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")   # ❌ 建在 function body 內，每次 node 執行都重建 connection pool
    response = await llm.ainvoke(state.chat_history)
    return {"chat_history": [response]}
```

- function body 每次被呼叫都會從頭執行一遍，所以這個 client 的生命週期跟 node 執行綁在一起：node 執行幾次，client 就建幾次。

agent loop 是 `generate → tools → generate → ...`，同一個 node 在**一次 request 內**就跑多次，100 requests 可能建幾百個 client，等於放棄 keep-alive。

---
### 差異二：失敗在哪浮現（build time 最理想）

| 依賴建構失敗（key 錯 / endpoint 不通） | 例外浮現點 | 後果 |
|---|---|---|
| ① Global | import time | **pytest collect 就炸**，無關的 test 也跑不了 |
| ②③④⑤ | build time（startup） | fail fast，壞服務接不到流量 |
| ❌ node body 內 | 第一個 request | 進 production 才發現 |

---
### 差異三：能不能建多個（closure 的重點）

Closure 不複製依賴，是建一個 cell 指向外層變數：

```python
node.__closure__[0].cell_contents is plain_llm   # True
```

**每呼叫一次 factory 就是一格新 cell** → 能建多個獨立 instance。
Global 全 process 共用一格 → 只能有一個。這就是差別的來源，不是效能。

---
### Late binding 陷阱

```python
# ❌ 迴圈變數只有一格 cell，所有 lambda 最後都指向 llms[-1]
nodes = [lambda s: llm.ainvoke(...) for llm in llms]

# ✅ 每次呼叫 factory 產生獨立 cell
nodes = [make_finalize_node(llm) for llm in llms]
```

---
## 5. Signature 與回傳值

**額外參數**（第一格永遠是 state）：

| 參數 | 用途 | 時機 |
|---|---|---|
| `config: RunnableConfig` | `thread_id`、`user_id`、per-run 設定 | invoke time（每次變） |
| closure 捕捉的依賴 | llm / client | build time（不變） |

> ⚠️ 把 per-run 值（如 `thread_id`）塞進 closure 是典型並發 bug。llm 用 closure，`thread_id` 用 `config`。

**回傳值**：

| 回傳 | 用途 |
|---|---|
| partial dict | 預設，路由交給 conditional edge |
| `Command[Literal[...]]` | 同時更新 state + 跳轉，適合「路由依據就是這 node 剛算出的值」 |
| `list[Send]` | fan-out / map-reduce |
| `None` | 純 side effect（log） |

---
## 6. 陷阱速查

| 陷阱 | 說明 |
|---|---|
| client 建在 node body 內 | 每次執行重建 connection pool，失敗延到 production |
| 回傳整個 state | 覆蓋平行分支的更新，永遠只回 delta |
| delta 與絕對值混用 | `chat_history` 回新增訊息、`token_count` 卻回累加值；同一份 state 內要統一 |
| class instance 放 mutable state | 不進 checkpoint、並發 race condition |
| per-run 值塞進 closure | closure 全 process 共用一格 |
| async node 內 blocking I/O | 卡住 event loop |
| loop 內寫 lambda 捕捉變數 | late binding，全指向最後一個值 |
| 懸空 tool_calls | `AIMessage` 帶 tool_calls 卻無對應 `ToolMessage` → 下一輪整段 history 回 400，**永久毀掉 per-thread 對話** |
| `raise e` 而非裸 `raise` | 前者重設 traceback 起點 |

---
## 7. 決策流程

```text
有外部依賴嗎？
├─ 沒有 → plain function
└─ 有
   ├─ 已有現成 chain？    → closure 包 chain
   ├─ 需要多個 helper？   → class + __call__（instance 要唯讀）
   ├─ 依賴只 1–2 個？     → functools.partial
   └─ 其餘 →→→→→→→→→→→→ closure factory ← 預設
```

---
## 相關
- [02-state-schema.md](02-state-schema.md)
- [04-reducers.md](04-reducers.md)
