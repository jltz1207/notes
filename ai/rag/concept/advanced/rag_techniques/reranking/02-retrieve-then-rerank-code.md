---
title: Contextual Retrieval + Hybrid Search + Rerank — pipeline 與 FlashrankRerank code
aliases: [retrieve then rerank code, FlashrankRerank, ContextualCompressionRetriever]
tags: [rag, reranking, langchain, code]
created: 2026-08-17
related:
  - "[[01-cross-encoders-and-rerankers]]"
  - "[[01-concept]]"
  - "[[02-ensemble-retriever-rrf]]"
---
# Retrieve-Then-Rerank — pipeline 與 code

> [!summary] TL;DR
> - 完整 pipeline：**contextual ingestion → hybrid search（recall，top ~50–100）→ cross-encoder rerank（precision，top 3–5）→ LLM**。rerank 用時間換準確度。
> - LangChain 的寫法：`ContextualCompressionRetriever(base_compressor=FlashrankRerank(top_n=2), base_retriever=...)`。
> - 實測：dense 先撈 5 筆，FlashRank 留 2 筆，第一名分數 0.969、第二名只有 0.0016。**`top_n` 是固定筆數，不會依分數過濾**，第二名其實已經不相關。
> - `FlashrankRerank` 的預設模型是 `ms-marco-MultiBERT-L-12`（**實測**），不是原筆記寫的 `ms-marco-TinyBERT-L-6-v2`；直接用 `flashrank.Ranker()` 的預設才是 `ms-marco-TinyBERT-L-2-v2`。
> - 本篇 code 只示範 **dense + rerank**；要接成完整 pipeline，把 `base_retriever` 換成 [hybrid-search/03](../hybrid-search/03-hybrid-code-example.md) 的 `EnsembleRetriever`，文件換成 [contextual-retrieval/02](../contextual-retrieval/02-code-example.md) 產出的 contextual docs。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、langchain-core 1.6.11、langchain-classic 1.0.8、langchain-community 0.4.2、FlashRank 0.2.10、fastembed 0.9.0。
> - 和原筆記的替換：`HuggingFaceEmbeddings(all-MiniLM-L6-v2)` → `FastEmbedEmbeddings(BAAI/bge-small-en-v1.5)`（不必裝 torch）；移除沒用到的 `FAISS` import。
> - 第一次執行 FlashRank 會下載模型（MultiBERT-L-12 約 98.7 MB）。

---
## 1. 完整 pipeline

### 1.1 圖解

用 <u>Section 2</u> 的 deadlock 範例走一遍；括號裡是完整版該換成什麼：

```mermaid
flowchart TD
    R["6 個 raw chunk<br>（完整版：先做 contextual ingestion）"] --> I[("InMemoryVectorStore<br>bge-small embedding")]
    Q["query<br>How do I fix database deadlock issues?"] --> S1
    I --> S1["Stage 1 recall：dense k=5<br>（完整版：dense + BM25 hybrid，top ~50–100）"]
    S1 -->|"5 筆：deadlock、locks、timeouts、<br>LangChain、FastAPI"| S2["Stage 2 precision：FlashrankRerank top_n=2<br>（完整版：top 3–5）"]
    S2 -->|"deadlock 0.9688<br>locks 0.0016"| L["LLM prompt"]
```

- Stage 1 撈得廣，連 LangChain、FastAPI 這種無關的都進來；Stage 2 用分數把真正相關的那筆和其他拉開。
- 完整版每一步的細節：[contextual-retrieval/01](../contextual-retrieval/01-concept.md)、[hybrid-search/02](../hybrid-search/02-ensemble-retriever-rrf.md)、[01-cross-encoders-and-rerankers.md](01-cross-encoders-and-rerankers.md)。
- 「~50–100」「3–5」是原筆記的經驗值，不是量測結果。

---
## 2. Code：dense retrieval + FlashRank rerank

### 2.1 完整範例

```python
from langchain_community.document_compressors import FlashrankRerank
from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_classic.retrievers import ContextualCompressionRetriever

# 1. 範例資料（模擬資料庫裡的 chunk）
raw_documents = [Document(page_content=t) for t in [
    "To resolve database deadlock errors, ensure transactions access tables in a consistent order.",
    "Python FastAPI is a modern, fast web framework for building APIs with Python 3.8+.",
    "Database locks happen when one process holds access to a resource, blocking others.",
    "Vector databases store high-dimensional embeddings for fast similarity search.",
    "When troubleshooting database timeouts, check your connection pool limits and slow queries.",
    "LangChain provides abstractions for combining LLMs with retrievers and vector stores.",
]]
vector_store = InMemoryVectorStore.from_documents(raw_documents, FastEmbedEmbeddings(model_name="BAAI/bge-small-en-v1.5"))

# 2. Stage 1：bi-encoder 快速撈候選（top 5）
base_retriever = vector_store.as_retriever(search_kwargs={"k": 5})

# 3. Stage 2：cross-encoder rerank，留 top 2
compressor = FlashrankRerank(top_n=2)
print("flashrank model:", compressor.model)
pipeline = ContextualCompressionRetriever(base_compressor=compressor, base_retriever=base_retriever)

# 4. 比較兩個階段
query = "How do I fix database deadlock issues?"
print("=== Stage 1 ===")
for i, d in enumerate(base_retriever.invoke(query), 1):
    print(f"[{i}] {d.page_content}")
print("=== Stage 2 ===")
for i, d in enumerate(pipeline.invoke(query), 1):
    print(f"[{i}] (Score: {d.metadata.get('relevance_score')!r}) {d.page_content}")
```

---
### 2.2 實測輸出

```text
flashrank model: ms-marco-MultiBERT-L-12
=== Stage 1 ===
[1] To resolve database deadlock errors, ensure transactions access tables in a consistent order.
[2] Database locks happen when one process holds access to a resource, blocking others.
[3] When troubleshooting database timeouts, check your connection pool limits and slow queries.
[4] LangChain provides abstractions for combining LLMs with retrievers and vector stores.
[5] Python FastAPI is a modern, fast web framework for building APIs with Python 3.8+.
=== Stage 2 ===
[1] (Score: np.float32(0.9687877)) To resolve database deadlock errors, ensure transactions access tables in a consistent order.
[2] (Score: np.float32(0.0016358197)) Database locks happen when one process holds access to a resource, blocking others.
```

---
### 2.3 怎麼讀

- 這個例子 Stage 1 的前兩名已經正確，rerank 沒有改變順序；它的價值在於**分數**：0.969 vs 0.0016，清楚指出只有第一筆真的在回答「怎麼修 deadlock」。
- `top_n=2` 還是把 0.0016 那筆送出去。要過濾雜訊，可以在後面加分數門檻；但 [01-cross-encoders-and-rerankers.md](01-cross-encoders-and-rerankers.md) <u>Section 3.3</u> 實測同一對的分數會隨同批候選浮動，門檻要留餘裕（**推論**）。
- `relevance_score` 是 `np.float32`，不是 Python `float`。

---
## 3. 細節

### 3.1 和原筆記的差異

> [!note] 預設模型與格式化
> - 原筆記註解寫「Flashrank uses ms-marco-TinyBERT-L-6-v2」。實測 `FlashrankRerank` 的 `DEFAULT_MODEL_NAME = "ms-marco-MultiBERT-L-12"`（`langchain_community/document_compressors/flashrank_rerank.py`）；`flashrank.Ranker()` 自己的預設是 `ms-marco-TinyBERT-L-2-v2`。兩者都不是 L-6。要指定模型用 `FlashrankRerank(model="...")`。
> - 原筆記用 `doc.metadata.get("relevance_score", "N/A")` 再 `f"{score:.4f}"`。如果真的拿到 `"N/A"`，對字串做 `:.4f` 會丟 `ValueError`；這裡改成 `!r` 直接印。
> - 原筆記標題是「Context Retrieval + Hybrid Search + Rerank」，但 code 只有 dense + rerank，本篇在 TL;DR 說明怎麼接成完整版。

---
## Self-Test

1. 在 retrieve-then-rerank 裡，`ContextualCompressionRetriever` 的 `base_retriever` 和 `base_compressor` 各負責哪一階段？
2. `FlashrankRerank(top_n=2)` 會不會把低分文件過濾掉？
3. `FlashrankRerank` 和 `flashrank.Ranker()` 的預設模型分別是什麼？
4. 要把本篇 code 接成「contextual + hybrid + rerank」完整版，要換掉哪兩樣東西？

<details>
<summary>答案</summary>

1. `base_retriever`：Stage 1 recall（bi-encoder 撈候選）；`base_compressor`：Stage 2 precision（cross-encoder 重排並截斷）。
2. 不會。`top_n` 是固定筆數，實測第二名只有 0.0016 仍被回傳。
3. `FlashrankRerank`：`ms-marco-MultiBERT-L-12`；`flashrank.Ranker()`：`ms-marco-TinyBERT-L-2-v2`。
4. `base_retriever` 換成 BM25 + dense 的 `EnsembleRetriever`；文件換成 contextual ingestion 產出的 contextual docs。

</details>
