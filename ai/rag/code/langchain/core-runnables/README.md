# Core Runnables & LCEL — Index

> langchain-core 的 Runnable 家族：一個 runnable type 一個 file。

---
## 基礎

- [01-runnable-basics.md](01-runnable-basics.md) — `Runnable` 介面、`.invoke()`/`.stream()`/`.batch()`、`Runnable[In, Out]` 型別參數、自訂 Runnable
- [02-runnable-serializable.md](02-runnable-serializable.md) — `RunnableSerializable`、Pydantic 限制、序列化 API、該不該繼承
- [03-lcel-basics.md](03-lcel-basics.md) — LCEL 語法與資料流總覽

---
## 組合（Composition）

- [04-runnable-sequence.md](04-runnable-sequence.md) — `a | b | c`、In/Out 對齊、型別退化
- [05-runnable-parallel.md](05-runnable-parallel.md) — `RunnableParallel`、dict 隱式轉換、並行執行
- [06-runnable-each.md](06-runnable-each.md) — `.map()`，以及它跟 `.batch()` 的差別

---
## 包裝（Adapter）

- [07-runnable-lambda-and-tools.md](07-runnable-lambda-and-tools.md) — `RunnableLambda`、隱式轉換、只吃一個位置參數、`bind_tools()`
- [08-runnable-generator.md](08-runnable-generator.md) — `RunnableGenerator`，串流中做 transform

---
## 資料流控制

- [09-runnable-passthrough.md](09-runnable-passthrough.md) — `RunnablePassthrough`、`.assign()`
- [10-runnable-pick.md](10-runnable-pick.md) — `RunnablePick`，從 dict 抽出欄位

---
## 分支與設定

- [11-runnable-branch.md](11-runnable-branch.md) — `RunnableBranch`，LCEL 的 if/elif/else
- [12-runnable-binding.md](12-runnable-binding.md) — `.bind()` / `.with_config()` / `.with_types()` / `.with_listeners()`
- [13-runnable-configurable.md](13-runnable-configurable.md) — `configurable_fields` / `configurable_alternatives`

> 容錯（`with_retry` / `with_fallbacks` / callbacks）在隔壁 [../resilience-and-routing/](../resilience-and-routing/)。

---
## 選用判準

| 情境 | 選擇 |
|---|---|
| 線性、無狀態資料流 | `RunnableSequence`（`\|`） |
| 多來源並行（hybrid fan-out） | `RunnableParallel` 或 `asyncio.gather`（型別較佳） |
| 同一條 chain 套用到一個 list | `.batch()`（要並行）／`.map()`（要當管線的一節） |
| 保留原始輸入、只追加欄位 | `RunnablePassthrough.assign()` |
| 管線尾端只留需要的欄位 | `RunnablePick` |
| 插入自訂邏輯 | `RunnableLambda`；需串流用 `RunnableGenerator` |
| 條件分支 ≤ 2–3 條 | `RunnableBranch` |
| 分支多 / 有狀態 / 有 loop | **LangGraph**，不要用 LCEL |
| 只想要 tracing span | `RunnableLambda(fn).with_config(run_name=...)` |
| 建構時定死參數 | `.bind()` |
| 執行期才決定參數（playground） | `configurable_fields` / `configurable_alternatives` |
| 需存成 JSON 再重建 | 繼承 `RunnableSerializable` |
| 其他自訂類別 | 純 Python class + Protocol，需要時再 lift |

---
## 共通陷阱

| 陷阱 | 說明 |
|---|---|
| **泛型會退化** | `a \| b \| c` 靜態型別變 `Runnable[Any, Any]`，mypy 檢查不到中間步驟 |
| **dict 載體 stringly-typed** | `x["docs"]` 打錯字要跑到那一步才發現 |
| **`RunnableLambda` 阻斷 streaming** | 需串流改用 `RunnableGenerator` |
| **`.map()` 不是並行** | 要並行用 `.batch()` |
| **retriever 回 `list[Document]`** | Prompt 只吃字串，中間要插 `format_docs`，否則被硬轉成含 metadata 的雜訊 |
| **retry / fallback 順序** | `.with_retry().with_fallbacks([b])` 才是「重試耗盡才換備胎」 |
| **回傳型別標註過寬** | `-> RunnableSerializable` 丟失 OUT 型別；改 `Runnable[In, Out]` |
| **與 LangGraph 重疊** | graph 對外已是 Runnable；node 內再疊 LCEL = 兩套 orchestration |
