---
title: astream_events
aliases: [astream_events, on_chat_model_stream, event streaming]
tags: [langgraph, agent, python, streaming, astream-events]
created: 2026-08-17
related: ["[[01-streaming-and-invoke]]", "[[03-http-streaming-response]]"]
updated: 2026-10-30
---
# astream_events

## 1. astream_events（God Mode）

`astream_events` 即時顯示整個 graph 的**執行過程**。

- 每次 iterate `astream_events`，都會拿到一個叫 **StreamEvent** 的 dict。
- 它的命名慣例是 `on_[type]_[action]`：
  - `on_chain_start` / `on_chain_end`：graph 本身或某個 sub-graph 開始 / 結束。
  - `on_chat_model_stream`：LLM 產生了一個字（token）。
  - `on_tool_start` / `on_tool_end`：呼叫了一個外部 tool（例如 database 搜尋）。

---
### 1.1 astream_events vs astream

| Feature | astream | astream_events |
| :---- | :---- | :---- |
| **層級** | **巨觀輸出**。處理最終結果或逐步的 state 變動 | **微觀執行**。掛進 LangChain 內部的 callback 系統 |
| **輸出型別** | 依設定的 mode 輸出 state payload 或 message chunk | 輸出高度結構化的 event dict（StreamEvent）或 typed projection（v3） |
| **設定** | 需要 `stream_mode`（例如 `"values"`、`"updates"`、`"messages"`）決定要 yield 什麼 | 預設輸出*所有東西*；用 filter（`include_types`、`exclude_names`）控制 |
| **複雜度** | 簡單、乾淨、好處理 | 高頻、雜訊多，要過濾掉樣板 event |
| **最適合** | 追蹤高層進度，或印出完整的 node 轉換 | 串流原始 LLM token、顯示 tool 執行中的 loader、捕捉 nested 子流程 |

---
### 1.2 一個 node 內的 event 生命週期

`astream_events` 會針對 node *裡面*發生的**每一個微動作**，給你一大串超細粒度的 event 瀑布：

```text
[Node Starts]
  1. on_chain_start      -> "agent_node" has started execution.

  [Prompt Formatting]
  2. on_prompt_start      -> The prompt template inside the node is formatting.
  3. on_prompt_end        -> The prompt template finished formatting.

  [LLM Invocation]
  4. on_chat_model_start  -> The LLM (GPT-4) was invoked with the prompt.

  [Token Streaming (The "Firehose")]
  5. on_chat_model_stream -> Token chunk: "I"
  6. on_chat_model_stream -> Token chunk: " can"
  7. on_chat_model_stream -> Token chunk: " help"
  ... (repeats 50 times for every single token) ...

  [LLM Finishes]
  8. on_chat_model_end    -> The LLM finished generating. Here is the full message.

  [Output Parsing]
  9. on_parser_start      -> Output parser started cleaning up the LLM text.
  10. on_parser_end       -> Output parser finished.

[Node Finishes]
  11. on_chain_end        -> "agent_node" has finished execution.
```

---
## 2. Event object 是怎麼被送過來的

**① Node 執行（`generator_execution`）**
- graph route 到你的 generator node。
- 執行到 line 15：`await llm_with_tools.ainvoke(messages)`。

**② 對外的 HTTP stream（google-genai & aiohttp）**
- LangChain-Google integration 和 Google Gemini server 建立一條 HTTP chunked-transfer 連線。

**③ Gemini 產生 token，從 backend 串流回來**
- Gemini 開始處理，每產生一些 token，它的 server 就沿著開著的 HTTP pipeline 推回原始 JSON chunk：
  - TCP 連線保持開啟。
  - 送出格式化成 **JSON text string** 的結構化資料封包：
  - `data: {"candidates": [{"content": {"parts": [{"text": "Hello"}], "role": "model"}}], "usageMetadata": {...}}`

**④ Event loop 攔截（`aiohttp.streams`）**
- `aiohttp` 用 `readline()` 讀原始 bytes。
- 一有一行資料到達，event loop 就喚醒被暫停的 `ainvoke` task。

> **aiohttp 是什麼**：用 Python 寫的 async HTTP client / server framework。
> - Python 有名的 `requests` library 是為傳統同步 code 設計的；`aiohttp` 則是專為 `async` / `await`（`asyncio`）workflow 打造。

<br/>

> **Event loop 是什麼**：在你啟動 server application 的那一刻就開始，持續執行到 server 關閉為止。
>
> client 打到你的 endpoint 時：
> 1. event loop 偵測到新進來的 socket 連線。
> 2. 把 FastAPI route handler 和 LangGraph workflow 包成一個 async task object。
> 3. 把那個 task 丟進 **Ready Queue**，下一個 loop tick 開始處理。
>
> ```text
> +-----------------------------+
> |  1. Fetch Next Task         | <------+
> |  Grabs a task from "Ready"  |        |
> |  queue                      |        |
> +-----------------------------+        |
>               |                        |
>               ▼                        |
> +-----------------------------+        |
> |  2. Execute Code             |        |
> |  Runs until it hits an       |        |
> |  'await' key                 |        |
> +-----------------------------+        |
>               |                        |
>               ▼                        |
> +-----------------------------+        |
> |  3. Pivot & Archive          |        |
> |  Moves task to "Waiting Pool";|      |
> |  Frees up the CPU thread     |        |
> |  immediately                 |        |
> +-----------------------------+        |
>               |                        |
>               ▼                        |
> +-----------------------------+        |
> |  4. Check OS Signals         |        |
> |  Moves awakened tasks from   |        |
> |  "Pool" back into the        |        |
> |  "Ready" queue                | ------+
> +-----------------------------+
> ```

---
## 3. Event object（StreamEvent class）

### 3.1 on_chat_model_stream

`on_chat_model_stream` event object 範例：

```json
{
  "event": "on_chat_model_stream",
  "name": "ChatOpenAI",
  "run_id": "a1b2c3d4-e5f6-g7h8-i9j0",
  "tags": ["langgraph", "node:my_research_node"],
  "metadata": {
    "thread_id": "jason_session_001",
    "langgraph_step": 1,
    "langgraph_node": "my_research_node"
  },
  "data": {
    "chunk": {
      "content": "Hello",
      "type": "AIMessageChunk",
      "additional_kwargs": {},
      "response_metadata": {
        "finish_reason": null
      },
      "id": "run-a1b2c3d4..."
    }
  }
}
```

---
### 3.2 on_chain_end

```json
{
  "event": "on_chain_end",
  "name": "generate",
  "run_id": "8f2b1a3c-4d5e-6f7a-8b9c-0d1e2f3a4b5c",
  "tags": ["seq:step:2"],
  "metadata": {
    "langgraph_node": "generate",
    "langgraph_step": 3,
    "checkpoint_id": "1ef4-5678-90ab"
  },
  "parent_ids": ["c0a8-0102-0304-0506"],
  "data": {
    "input": {
      "user_id": "user_123",
      "question": "What is the capital of France?",
      "chat_messages": [
        {
          "content": "What is the capital of France?",
          "type": "human"
        }
      ]
    },
    "output": {
      "model_used": "gpt-4o",
      "chat_messages": [
        {
          "content": "What is the capital of France?",
          "type": "human"
        },
        {
          "content": "The capital of France is Paris.",
          "type": "ai",
          "response_metadata": {
            "token_usage": {
              "completion_tokens": 7,
              "prompt_tokens": 14,
              "total_tokens": 21
            },
            "model_name": "gpt-4o-2024-05-13"
          },
          "usage_metadata": {
            "input_tokens": 14,
            "output_tokens": 7,
            "total_tokens": 21
          }
        }
      ]
    }
  }
}
```

<br/>

> **node 層級 vs graph 層級的 `on_chain_end`**：
> - 上面的 JSON 是 **node** 層級的 `on_chain_end`（`name` 是 node 名稱 `generate`）。
> - 整個 graph 跑完時還會再送一個 `on_chain_end`，`name` 是 `"LangGraph"`（compile 後 graph 的預設名稱），`output` 是 graph 的最終 state。
>
> 兩個都叫 `on_chain_end`，要靠 `name` 分開。

取得 node 的 output 和 graph 的最終 state：

```python
async for event in graph.astream_events(inputs, version="v2"):
    kind = event["event"]

    # node 層級：generate 這個 node 跑完（就是上面那個 JSON）
    if kind == "on_chain_end" and event["name"] == "generate":
        node_output = event["data"].get("output", {})

    # graph 層級：整個 graph 跑完，output 是最終 state
    elif kind == "on_chain_end" and event["name"] == "LangGraph":
        final_state_data = event["data"].get("output", {})
```

- 只判斷 `kind == "on_chain_end"` 不夠：每個 node、每個 sub-chain 跑完都會觸發，會抓到一堆中間結果。
- `"LangGraph"` 是預設名稱；compile 時用 `graph.with_config(run_name=...)` 改過名，這裡的判斷也要跟著改（推論，未實測）。

---
### 3.3 `data` 在 event 生命週期中怎麼變

| Event 後綴 | 範例 event 名稱 | `data` 內容 | 為什麼 |
| :---- | :---- | :---- | :---- |
| `_start` | `on_chain_start` | `{"input": ...}` | 元件剛觸發，只知道收到哪些參數，還沒有 output 或 token |
| `_stream` | `on_chain_stream`、`on_chat_model_stream` | `{"chunk": ...}` | 元件正在執行，一個一個 yield 增量的 token 或 output chunk |
| `_end` | `on_chain_end` | `{"input": ..., "output": ...}` | **完整包裹**。執行結束，把原始 input 和最終 output 放在一起，方便稽核 / tracing |
| `_error` | `on_chain_error` | `{"input": ..., "error": ...}` | run crash 了。提供造成 crash 的 input，以及對應的 exception / traceback |

---
## 4. Event 類型

### 4.1 Chat models

| Event Type | 什麼時候觸發 |
| :---- | :---- |
| `on_chat_model_start` | chat model 開始執行（收到 prompt / messages） |
| `on_chat_model_stream` | model 串流出一個新 chunk（token 或 tool-call chunk） |
| `on_chat_model_end` | chat model 產生完完整的 response |
| `on_chat_model_error` | chat model 遇到 API 或執行錯誤 |

---
### 4.2 Chains 與 Runnables（chain）

這是包山包海的類別：任何建在 LCEL（LangChain Expression Language）上的 LangChain 元件，例如 pipeline、custom function、parser，甚至整個 LangGraph node，都會觸發這些 event。

| Event Type | 什麼時候觸發 |
| :---- | :---- |
| `on_chain_start` | LCEL pipeline、custom lambda function 或 graph node 開始 |
| `on_chain_stream` | sub-chain 或 output parser 送出中間輸出的 chunk |
| `on_chain_end` | 整個 runnable / chain run 完成（任何 runnable 的 END） |
| `on_chain_error` | chain 執行中 raise error |

---
### 4.3 Tools（tool）

用 `@tool` decorator 定義的 tool，或繼承 `BaseTool` 的 class，被呼叫時觸發。

| Event Type | 什麼時候觸發 |
| :---- | :---- |
| `on_tool_start` | tool 開始執行 |
| `on_tool_stream` | tool yield 增量的 stream chunk（主要用在生成式或複雜的 tool 執行） |
| `on_tool_end` | tool 完成並回傳最終輸出 |
| `on_tool_error` | tool raise exception |

---
### 4.4 Code 範例

```python
# 'version="v2"' is the current standard for event schemas
async for event in graph.astream_events(inputs, version="v2"):
    kind = event["event"]
    name = event["name"]

    # 1. Capture when a Node starts
    if kind == "on_chain_start" and name == "my_research_node":
        print(f"\n[Entering Node: {name}]")

    # 2. Capture LLM Tokens (The Typewriter)
    elif kind == "on_chat_model_stream":
        content = event["data"]["chunk"].content
        if content:
            print(content, end="|", flush=True)

    # 3. Capture Tool usage
    elif kind == "on_tool_start":
        print(f"\n[Calling Tool: {name} with args: {event['data'].get('input')}]")
```

---
## 5. 進階：釐清 on_chain_* event

### 5.1 Streaming event 的三層

| 層 | 元件類型 | 觸發的 event（Start / End） |
| :---- | :---- | :---- |
| 🟩 **1. Graph** | compile 好的 graph 本身 | `on_chain_start` / `on_chain_end` |
| 🟦 **2. Nodes** | LangGraph 的 node function | `on_chain_start` / `on_chain_end` |
| 🟨 **3. Node 內部** | Chat Model（例如 Gemini） | `on_chat_model_start` / `on_chat_model_end` |
| | agent 呼叫的 Tool | `on_tool_start` / `on_tool_end` |
| | 搜尋文字的 Retriever | `on_retriever_start` / `on_retriever_end` |

- 所有繼承 `Runnable` base class 的東西，都會觸發 start 和 end event（`on_chain_start` / `on_chain_end`）。

範例：

```text
1. 🟩 on_chain_start       (Name: "LangGraph" - The overall container starts)
│
├── 🟦 on_chain_start     (Name: "agent_node" - The node begins execution)
│   │
│   ├── 🟨 on_prompt_start  (The internal prompt template formats)
│   ├── 🟨 on_prompt_end
│   │
│   ├── 🟨 on_chat_model_start (The LLM starts generating)
│   │   ├── 🫧 on_chat_model_stream (Token 1)
│   │   ├── 🫧 on_chat_model_stream (Token 2)
│   │   └── 🟨 on_chat_model_end  (The LLM stops generating)
│   │
│   └── 🟦 on_chain_end   (Name: "agent_node" - Node finishes & returns state update)
│
└── 🟩 on_chain_end       (Name: "LangGraph" - The complete run finishes)
```

---
### 5.2 怎麼辨認「state update」event

兩個條件：
1. **`event == "on_chain_end"`**：某個元件剛執行完。
2. **`metadata.get("langgraph_node")`**：LangGraph 會把正在執行的 node 名稱注入 event 的 metadata dict。

範例：

```json
{
  "event": "on_chain_end",
  "name": "my_agent_node",
  "run_id": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "tags": [
    "graph:step:num",
    "langgraph:node:my_agent_node"
  ],
  "metadata": {
    "langgraph_step": 1,
    "langgraph_node": "my_agent_node",
    "langgraph_triggers": [
      "__start__"
    ],
    "langgraph_task_idx": 0,
    "checkpoint_id": "1ef4b89c-8671-6c40-8001-c67d1214a1a3",
    "thread_id": "session-xyz-123"
  },
  "data": {
    "input": {
      "messages": [
        {
          "content": "Hello, how can you help me today?",
          "type": "human",
          "additional_kwargs": {},
          "response_metadata": {},
          "id": "user-msg-001"
        }
      ]
    },
    "output": {
      "messages": [
        {
          "content": "I am an AI assistant prepared to help you process backend tasks.",
          "type": "ai",
          "additional_kwargs": {},
          "response_metadata": {
            "finish_reason": "stop",
            "model_name": "gemini-1.5-pro"
          },
          "id": "ai-msg-002"
        }
      ]
    }
  },
  "parent_run_id": "9f8e7d6c-5b4a-3f2e-1d0c-b9a8f7e0d5c4"
}
```
