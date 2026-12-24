---
title: config 怎麼被傳進 node
aliases: [RunnableConfig, configurable, config 傳遞]
tags: [langgraph, agent, python, config, runtime]
created: 2026-09-01
related: ["[[01-node-signatures]]", "[[02-dynamic-runtime-injection]]"]
updated: 2026-10-29
---
# `config` 怎麼被傳進 node

短答：**你不傳，LangGraph 幫你傳。** 你只要在 node 的 signature 宣告它，runtime 就會用 introspection 判斷要不要塞給你。

---
## 1. 觸發機制：signature introspection

LangGraph 在包裝你的 node 時，會用 `inspect.signature()` 看你宣告了哪些參數，再決定注入什麼。所以這兩種寫法都合法：

```python
async def node(state): ...                          # 只拿 state
async def node(state, config: RunnableConfig): ...  # 也拿 config
```

它認的是**參數的名字 / 型別**，不是位置慣例。第二格叫 `config` 時就會被填入當次 run 的 `RunnableConfig`。第一格永遠是 state。

> 這跟 `config` 是不是 keyword、有沒有 type hint 的細節，跨版本略有差異，`[VERIFY]` 你 lock 的版本。但「宣告了才注入」這個原則是一致的。

---
## 2. config 從哪裡來：invoke 時傳入，一路往下滲

`config` 的源頭是你呼叫 graph 的那一刻：

```python
await compiled.ainvoke(
    state,
    config={                          # ← 你在這裡給
        "configurable": {"thread_id": "user-123", "kb_id": "abc"},
        "recursion_limit": 25,
        "callbacks": [...],
    },
)
```

LangGraph 收下這個 config 後，會在執行**每一個 node、每一條 edge、每一次下游 runnable 呼叫**時，把它（可能加料後）往下傳。你不需要手動接力——框架負責讓它滲透整條執行路徑。

---
## 3. config 裡有什麼

| key | 內容 | 你關心的 |
|---|---|---|
| `configurable` | 使用者自訂的 per-run 值 | `thread_id`、`user_id`、`kb_id` 這類 |
| `recursion_limit` | 防 agent 無限 loop 的上限 | 偶爾要調 |
| `callbacks` | tracing / streaming 的 callback | 通常框架管 |
| `metadata`、`tags` | LangSmith 觀測用 | debug 時 |

在你的多租戶 RAG 裡，最典型的用法就是把 `knowledge_base_id` 放進 `configurable`，node 內取出來做 collection 隔離：

```python
async def retrieve(state: LookupAgentState, config: RunnableConfig) -> dict:
    kb_id = config["configurable"]["knowledge_base_id"]
    docs = await retriever.ainvoke(state.query, config=config)   # ← 往下傳，見 Section 5
    return {"documents": docs}
```

---
## 4. config vs closure：兩種「從外面來的東西」的分工

這是關鍵區別，也是最容易寫錯並發 bug 的地方：

| | closure 捕捉的依賴 | `config` |
|---|---|---|
| 例子 | llm client、retriever | `thread_id`、`kb_id`、`user_id` |
| 綁定時機 | **build time**（組 graph 時一次） | **invoke time**（每次 request 不同） |
| 整個 process | 共用同一個 | 每 request 各自帶 |
| 進入 node 的方式 | closure cell | 框架注入 signature |

> ⚠️ **不要把 per-run 的值（如 `thread_id`）塞進 closure。** closure 是 build time 綁死、全 process 共用一格，你會讓所有並發 request 看到同一個 `thread_id`。per-run 的東西一律走 `config`。

一句話分工：**client 走 closure，request 身分走 config。**

---
## 5. 一個常被漏掉的動作：把 config 往下傳

你在 node 裡呼叫其他 runnable（retriever、llm、sub-chain）時，**應該把 `config` 傳下去**：

```python
docs = await retriever.ainvoke(state.query, config=config)   # ✓ 傳
response = await llm.ainvoke(messages, config=config)        # ✓ 傳
```

原因：tracing 的 callback、`thread_id`、metadata 都在 `config` 裡。不傳的話，下游那次呼叫在 LangSmith 上會斷成孤立的一段，追不回同一條 trace。功能上通常還是會動，但觀測性會破。

---
### 5.1 為什麼 Section 2 說會「往下滲」，這裡又要自己傳

框架只負責把 config 送到 **node 的入口**；node **裡面**的 code 是你寫的，框架看不到你又呼叫了什麼：

```text
compiled.ainvoke(state, config)
   │  ← 框架負責傳
   ▼
retrieve(state, config)          ← node：框架注入 config
   │  ← 這一段是你寫的 code，框架不管
   ▼
retriever.ainvoke(query, ???)    ← 有沒有 config，看你有沒有傳
```

> 所以在 node 裡呼叫下一層 runnable，要自己把手上的 `config` 交下去。

---
### 5.2 不傳的後果

`config` 裡除了 `configurable`，還有 `callbacks`、`metadata`、`tags`（見 <u>Section 3</u> 的表）。LangSmith 靠 `callbacks` 判斷「這次呼叫是誰的子步驟」：

- **有傳**：retriever 那次呼叫掛在 `retrieve` node 底下，整條 trace 是一棵完整的樹。
- **沒傳**：retriever 那次呼叫在 LangSmith 上變成孤立的一筆 trace。
    - retriever 照樣回傳文件、graph 照樣跑完；壞掉的是 debug 能力：看不到這次 retrieval 屬於哪個 request、花多久、回了什麼。
- **例外：下游自己也讀 `configurable`**（例如 sub-chain 裡讀 `knowledge_base_id`）時，沒傳就讀不到，這時壞的是**功能**，不只是觀測性（推論，未實測）。

---
### 5.3 Python 版本差異：3.11 是分水嶺

> [!note] 查證日期：2026-10-29（引自官方文件，未實測）
> LangSmith 文件：asyncio 到 **Python 3.11** 才完整支援傳遞 context（`contextvars`），所以舊版 Python 的 async 呼叫與 streaming 會讓 trace 斷開；建議先升級，不能升級就**手動把 parent config 傳給下游呼叫**。
> LangGraph reference：`get_config()` / `get_store()` 靠 contextvar 傳遞，在 **Python 3.11 以下的 async** 環境無法使用（`get_config` 會丟 `RuntimeError`）。
>
> 來源：[LangSmith: Nest traces](https://docs.langchain.com/langsmith/nest-traces)、[LangGraph reference: config](https://reference.langchain.com/python/langgraph/utils/config)

- **Python 3.11 以上**：config 透過 `contextvars` 自動帶到 node 內呼叫的 runnable，不手動傳 trace 也接得上。
    - 手動傳仍是好習慣：意圖明確，換到舊環境也不會壞。
- **Python 3.10 以下 + async**：自動傳遞不可靠，**一定要手動傳** `config=config`。
    - 同步（sync）code 不受這個限制影響（推論：限制來自 asyncio 的 context 傳遞，未實測）。

> 一句話：舊版 Python 是「必須傳」，新版是「建議傳」。

---
## 6. 較新版本：typed runtime context

近期 LangGraph 引入 `Runtime` / typed context，把「per-run 但不屬於 state 的東西」與傳統 `RunnableConfig` 做了更清楚的區分：

```python
from langgraph.runtime import get_runtime      # [VERIFY] import path 與 API 隨版本變動

async def node(state: MyState) -> dict:
    runtime = get_runtime(MyContext)
    kb_id = runtime.context.kb_id
    ...
```

概念沒變（都是 invoke time 注入的 per-run 資料），只是型別更安全。你要用哪套取決於版本，`[VERIFY]` 一下再決定筆記寫哪個。

---
## 小結

1. node 宣告 `config` 參數 → 框架自動注入，**你不手動傳給 node**
2. config 的源頭是 `compiled.ainvoke(state, config=...)`
3. 它是 **per-run** 的：request 身分、tracing、recursion limit 都在裡面
4. 跟 closure 依賴分工：**client 走 closure（build time），request 身分走 config（invoke time）**
5. node 內呼叫下游 runnable 時記得 `config=config` 傳下去，否則 trace 會斷；Python 3.10 以下的 async code 是**必須**傳，3.11 以上靠 `contextvars` 會自動帶

- node signature 與回傳值的完整對照見 [01-node-signatures.md](../01-graph-basics/01-node-signatures.md) <u>Section 5</u>。
