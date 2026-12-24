# LangGraph Agent 筆記：索引

從一份 `Graph (Agent).md` export 拆出來，2026-10-28 依學習順序重新編號：folder 前綴 `01`–`09` 就是建議的閱讀順序，`projects/` 是把前面概念組合起來的完整專案。

---
## 學習路線（Roadmap）

這份筆記在整個 AI 學習路線裡的位置：

**Phase 1：進階 Chain 與邏輯（第 1–2 個月）**

能取得資料之後，要學會讓 AI 在開口之前先「思考」那些資料。
- **LCEL（LangChain Expression Language）**：熟練 `|` pipe operator，從基本 chain 進到複雜的 `RunnableParallel` 和 `RunnablePassthrough` 結構。
- **Output Parser**：強迫 LLM 回傳合法的 **JSON**、**Markdown table** 或 **Pydantic object**，而不只是原始字串。
- **Query Transformation**：在打到 `retriever.invoke()` 之前，讓 AI 把爛問題「改寫」成更好的搜尋 query。

**Phase 2：Memory 與對話 context（第 3 個月）**

一個說一句話就忘了你名字的個人助理沒有用。
- **對話歷史管理**：用 `SQLChatMessageHistory` 把對話存進 SQL database（PostgreSQL / SQLite）。
- **Context trimming**：對話有 100 則 message 時怎麼辦？學 **Summarization Memory**（AI 摘要過去）和 **Window Memory**（只記最後 k 則）。
  - 本資料夾對應：[05-memory/01-message-pruning.md](05-memory/01-message-pruning.md)

**Phase 3：「Agent」革命（第 4–5 個月）**

最大的一步：不再是線性 chain（Step A → Step B），而是建一個能**決定**要用哪個 tool 的 **Agent**。
- **Tool Calling**：教 AI 用 Python REPL、搜尋 Google（透過 Serper / Tavily）或查你的 SQL database。
- **LangGraph**：目前的業界標準。建「state machine」，讓 AI 能 loop、回溯，在第一次 retrieval 失敗時自我修正。
- **ReAct 邏輯**：理解驅動現代 agent 的「Reason + Act」loop。
  - 本資料夾對應：`01-graph-basics/` 到 `08-subgraph-and-parallel/`

**Phase 4：Production 化與評估（第 6–7 個月）**

這是業餘和專業的分界：怎麼知道你的助理沒有在幻覺？
- **LangSmith**：熟練「Tracing」，看清楚 chain 在哪裡失敗、每個 request 花多少錢。
- **RAGAS（RAG Assessment）**：用 **Faithfulness**、**Answer Relevance**、**Context Precision** 數學化地替 RAG pipeline 打分。
- **Deployment pattern**：熟練「Ingestion Worker」pattern，用 Celery 或 Redis 做背景處理。
  - 本資料夾對應：`09-deployment/`

**Phase 5：Multi-Modal 與專門的 RAG（第 8 個月）**

- **Multi-Modal RAG**：用 **CLIP** 或 **Gemini 1.5 Pro** index 圖片（圖表、diagram），讓助理能「看懂」你的 PDF。
- **Parent Document Retrieval**：更進階的 chunking：retrieve 小片段，但把整個「Parent」段落交給 LLM，提供更好的 context。

---
## 01 Graph 基礎

- [01-graph-basics/01-node-signatures.md](01-graph-basics/01-node-signatures.md) — Node 的五種寫法（global / closure / partial / class / chain）、build time vs invoke time、陷阱速查
- [01-graph-basics/02-state-schema.md](01-graph-basics/02-state-schema.md) — `TypedDict` vs `dataclass` vs Pydantic、`default` vs `default_factory`
- [01-graph-basics/03-multiple-schema.md](01-graph-basics/03-multiple-schema.md) — 一個 graph 三份 schema：internal / input / output
- [01-graph-basics/04-reducers.md](01-graph-basics/04-reducers.md) — `Annotated` + `add_messages` 的三條規則、custom reducer

---
## 02 Tools 與 Routing

- [02-tools-and-routing/01-conditional-edges.md](02-tools-and-routing/01-conditional-edges.md) — Conditional edge、routing function、ReAct pattern
- [02-tools-and-routing/02-tools.md](02-tools-and-routing/02-tools.md) — `bind_tools`、三種傳 tool 的方式、`AIMessage.tool_calls` 結構、`ToolMessage`
- [02-tools-and-routing/03-toolnode.md](02-tools-and-routing/03-toolnode.md) — `ToolNode` 實作與執行流程、手動 tools node、多個 LLM node 共用 ToolNode、`messages_key`
- [02-tools-and-routing/04-parallel-tool-calls.md](02-tools-and-routing/04-parallel-tool-calls.md) — `parallel_tool_calls=True` vs `False`

---
## 03 Runtime Config

- [03-runtime-config/01-config-basics.md](03-runtime-config/01-config-basics.md) — `config` 怎麼被注入 node、config vs closure 的分工、把 config 往下傳
- [03-runtime-config/02-dynamic-runtime-injection.md](03-runtime-config/02-dynamic-runtime-injection.md) — 欄位注入時間軸、`langgraph_step` / `langgraph_node` / `langgraph_triggers` / `callbacks`
- [03-runtime-config/03-execution-guardrails.md](03-runtime-config/03-execution-guardrails.md) — `recursion_limit`、傳 config 副本而不是 in-place 修改

---
## 04 Persistence

- [04-persistence/01-checkpointer-and-thread-id.md](04-persistence/01-checkpointer-and-thread-id.md) — Checkpointer 與 `thread_id`、state 合併流程、SQLite / Postgres checkpointer、connection pool
- [04-persistence/02-get-state.md](04-persistence/02-get-state.md) — `get_state`、`StateSnapshot` 結構、`get_state_history`
- [04-persistence/03-time-travel.md](04-persistence/03-time-travel.md) — Checkpoint 屬性、replay vs fork、`update_state`、在 breakpoint 時編輯 state
- [04-persistence/04-async-checkpointer.md](04-persistence/04-async-checkpointer.md) — 為什麼用 async checkpointer：non-blocking I/O、throughput、async pool

---
## 05 Memory

- [05-memory/01-message-pruning.md](05-memory/01-message-pruning.md) — `RemoveMessage`、summarization pattern、`trim_messages`、context window 策略比較表
- [05-memory/02-memory-store.md](05-memory/02-memory-store.md) — Long-term `MemoryStore`、namespace、在 node 裡用 `BaseStore`、short-term + long-term
- [05-memory/03-postgres-store.md](05-memory/03-postgres-store.md) — `PostgresStore`：跨 process 保留 memory、`setup()` 建的 table、pool 的 `autocommit` 陷阱、和 `PostgresSaver` 共用 pool、`AsyncPostgresStore`
- [05-memory/04-schema-structured-output.md](05-memory/04-schema-structured-output.md) — User profile schema、`with_structured_output`、複雜 schema 的天花板
- [05-memory/05-trustcall.md](05-memory/05-trustcall.md) — TrustCall、JSON Patch / PatchDoc、collection schema、`enable_inserts`
- [05-memory/06-memory-types.md](05-memory/06-memory-types.md) — MemoryStore vs TrustCall 的資料結構、`response_metadata`
- [05-memory/07-debugging-with-listeners.md](05-memory/07-debugging-with-listeners.md) — `with_listeners(on_end=spy)`、看 TrustCall 呼叫了哪些 tool

---
## 06 Streaming

- [06-streaming/01-streaming-and-invoke.md](06-streaming/01-streaming-and-invoke.md) — 五種 streaming mode、`updates` vs `values`、token streaming、多 mode 組合
- [06-streaming/02-astream-events.md](06-streaming/02-astream-events.md) — `astream_events`、event 生命週期、event 類型、辨認 state update event
- [06-streaming/03-http-streaming-response.md](06-streaming/03-http-streaming-response.md) — Chunked transfer vs SSE、header 策略、JSON framing、MIME type
- [06-streaming/04-streaming-flow.md](06-streaming/04-streaming-flow.md) — FastAPI + `astream_events` 的 request / response 完整流程、`/chat` 範例

---
## 07 Human-in-the-Loop

- [07-human-in-the-loop/01-static-breakpoints.md](07-human-in-the-loop/01-static-breakpoints.md) — `interrupt_before` / `interrupt_after`、用 `stream(None, config)` 繼續
- [07-human-in-the-loop/02-dynamic-breakpoints.md](07-human-in-the-loop/02-dynamic-breakpoints.md) — `interrupt()`、`Command(resume=...)`、`NodeInterrupt`（已 deprecated）

---
## 08 Sub-graph 與平行

- [08-subgraph-and-parallel/01-sub-graph.md](08-subgraph-and-parallel/01-sub-graph.md) — Manager / worker pattern、巢狀 graph、跨 graph 的 state 翻譯、log 分析範例
- [08-subgraph-and-parallel/02-map-reduce.md](08-subgraph-and-parallel/02-map-reduce.md) — Fan-out / fan-in、`Send`、`operator.add`、Joke 專案
- [08-subgraph-and-parallel/03-parallel-branch.md](08-subgraph-and-parallel/03-parallel-branch.md) — 菱形 pattern、`InvalidUpdateError`、等待多個 node、排序 reducer

---
## 09 Deployment

- [09-deployment/01-deployment-localhost.md](09-deployment/01-deployment-localhost.md) — Deployment 架構、`langgraph dev`、Studio 的混合架構、目錄結構
- [09-deployment/02-langgraph-json-and-agent.md](09-deployment/02-langgraph-json-and-agent.md) — `langgraph.json` 逐欄位、`agent.py` 的要求、LangSmith UI
- [09-deployment/03-deployment-cloud.md](09-deployment/03-deployment-cloud.md) — `langgraph build`、docker-compose、Redis / Postgres 的 recompile
- [09-deployment/04-host-connecting-and-threads.md](09-deployment/04-host-connecting-and-threads.md) — `langgraph_sdk` 連線、thread 生命週期、state / history、search 與 count
- [09-deployment/05-host-time-travel-and-runs.md](09-deployment/05-host-time-travel-and-runs.md) — 透過 host API fork / resume、`runs.stream` / `create` / `wait` / `get` / `cancel` / `create_batch`
- [09-deployment/06-host-stores.md](09-deployment/06-host-stores.md) — `client.stores`、常用 import 清單

---
## Projects

- [../projects/memory-agent.md](../projects/memory-agent.md) — 三種 long-term memory（profile / todo / instruction）的 agent：schema、prompt、node、graph
- [../projects/website-generator.md](../projects/website-generator.md) — Architect → Map-Reduce 開發 → 素材 → 整合 → QA，加上 3 種 RAG 策略
- [../projects/research-assistant/01-project-design.md](../projects/research-assistant/01-project-design.md) — 設計、demo 流程、parent graph（map / reduce / 寫報告）
- [../projects/research-assistant/02-generate-analysts-subgraph.md](../projects/research-assistant/02-generate-analysts-subgraph.md) — Generate Analysts sub-graph、human feedback 迴圈
- [../projects/research-assistant/03-conduct-interview-subgraph.md](../projects/research-assistant/03-conduct-interview-subgraph.md) — Conduct Interview sub-graph：提問、平行搜尋、回答、寫 section
- [../projects/claims-agent/design-spec.md](../projects/claims-agent/design-spec.md) — 醫療保險理賠審核 agent 的 design spec（面試專案，未實作）：流程、規則計算、條款檢索、MCP、安全、50 宗 eval
