---
title: RunnableBinding：.bind() 與 .with_config()
aliases: [RunnableBinding, bind, with_config]
tags: [rag, langchain, runnable]
created: 2026-08-31
related: ["[[07-runnable-lambda-and-tools]]", "[[01-with-retry]]", "[[02-with-fallbacks]]", "[[04-callbacks]]"]
---

# RunnableBinding — `.bind()` / `.with_config()` 等修飾方法

> 所有 `.with_*()` / `.bind*()` 方法都回傳一個新的 `RunnableBinding` 包住原物件，**原物件不變**，所以可以無限串下去。

| 方法 | 例子 | 綁定什麼 |
|---|---|---|
| `.bind()` | `llm.bind(stop=["\n\n"], temperature=0)` | 底層元件參數 |
| `.bind_tools()` | `llm.bind_tools([search_tool])` | tool schema（見 [07-runnable-lambda-and-tools.md](07-runnable-lambda-and-tools.md)） |
| `.with_config()` | `.with_config(run_name="rerank", tags=["prod"])` | tracing / callback |
| `.with_types()` | `.with_types(output_type=GradeSource)` | 覆寫 schema 推導 |
| `.with_listeners()` | `.with_listeners(on_end=log_fn)` | lifecycle callback |
| `.with_retry()` | `.with_retry(stop_after_attempt=3)` | 見 [resilience-and-routing/01-with-retry.md](../resilience-and-routing/01-with-retry.md) |
| `.with_fallbacks()` | `.with_fallbacks([backup])` | 見 [resilience-and-routing/02-with-fallbacks.md](../resilience-and-routing/02-with-fallbacks.md) |

---
## `.bind()` vs `.with_config()`

最常混淆的一組：

```python
# bind：改的是 LLM 本身的行為（送給 API 的參數變了）
strict_llm = llm.bind(temperature=0, max_tokens=200)

# with_config：改的是執行框架，LangSmith 上 span 名稱變成 hybrid_rerank
traced = RunnableLambda(retriever.retrieve).with_config(run_name="hybrid_rerank")
```

| | `.bind()` | `.with_config()` |
|---|---|---|
| 影響 | 底層元件參數 | tracing、callback、concurrency、recursion limit |
| 會改變輸出嗎 | ✅ 會 | ❌ 不會 |

`.bind()` 的實際作用是「先填好一部分 kwargs」—— 之後 `invoke` 時這些參數自動帶上，不用每次傳。

---
## `.with_config()` 常用欄位

| 欄位 | 作用 |
|---|---|
| `run_name` | LangSmith trace 上這個 span 的名字（預設是類別名，很難認） |
| `tags` / `metadata` | 之後在 LangSmith 上篩選、分組 |
| `callbacks` | 掛 handler，見 [resilience-and-routing/04-callbacks.md](../resilience-and-routing/04-callbacks.md) |
| `max_concurrency` | `batch()` 的併發上限 |
| `recursion_limit` | LangGraph 的最大步數 |

> 只想在 trace 上看到有意義的名字，`RunnableLambda(fn).with_config(run_name=...)` 就夠了，不需要自訂類別。

---
## `.with_types()`

LangChain 會從 Runnable 推導 `input_schema` / `output_schema`（LangServe 的 `/input_schema` endpoint、playground 表單靠它生成）。`RunnableLambda` 這類推不出來的就會是 `Any`，此時手動覆寫：

```python
chain = RunnableLambda(grade).with_types(input_type=dict, output_type=GradeSource)
```

只影響 schema 內省，**不做執行期驗證**。

---
## 執行期才決定的參數

`.bind()` 是建構時就定死。如果要在 `invoke()` 當下才決定（例如 playground 上拉一個 temperature slider），用 `configurable_fields` / `configurable_alternatives` —— 見 [13-runnable-configurable.md](13-runnable-configurable.md)。
