---
title: Hybrid Search code（BM25 + dense，EnsembleRetriever）
aliases: [hybrid search code, BM25 + FAISS, EnsembleRetriever example]
tags: [rag, hybrid-search, langchain, code]
created: 2026-08-17
related:
  - "[[01-dense-vs-sparse-bm25]]"
  - "[[02-ensemble-retriever-rrf]]"
---
# Hybrid Search code

> [!summary] TL;DR
> - 4 份文件、兩個 query：keyword 型（`HTTP 500 status code`）和語意型（`Tell me about slithering reptiles`）。BM25 `k=2` + dense `k=2`，`EnsembleRetriever` 權重 0.5 / 0.5。
> - 實測兩個 query 的第 1 名都正確，但**兩邊的第 2 名都是雜訊**，合併後也一起留下來（3 筆）。
> - 負面結果：BM25 在分數全為 0 時仍回傳 `k` 筆；`snake` 這個 query BM25「命中」Snakes 純屬巧合。
> - `from langchain.retrievers import EnsembleRetriever` 在 langchain 1.4.6 會失敗，要改 `langchain_classic.retrievers`。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、langchain-core 1.6.11、langchain-classic 1.0.8、langchain-community 0.4.2、rank-bm25 0.2.2、fastembed 0.9.0。
> - 和原筆記的替換：`OpenAIEmbeddings(text-embedding-3-small)` → `FastEmbedEmbeddings(BAAI/bge-small-en-v1.5)`（環境沒有 OpenAI key）；`FAISS` → `InMemoryVectorStore`（沒裝 faiss）。dense 的排名會因 embedding model 不同而變，BM25 部分不受影響。

---
## 1. Code

### 1.1 完整範例

```python
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever
from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_core.documents import Document

# 1. 範例資料
documents = [
    Document(page_content="The Python programming language is great for data science and AI."),
    Document(page_content="Java is an object-oriented programming language popular in enterprise environments."),
    Document(page_content="The HTTP 500 status code means Internal Server Error."),
    Document(page_content="Snakes are limbless, elongated reptiles of the suborder Serpentes."),
]

# 2. Sparse retriever（BM25，keyword）
bm25_retriever = BM25Retriever.from_documents(documents)
bm25_retriever.k = 2

# 3. Dense retriever（語意）
embeddings = FastEmbedEmbeddings(model_name="BAAI/bge-small-en-v1.5")
dense_retriever = InMemoryVectorStore.from_documents(documents, embeddings).as_retriever(search_kwargs={"k": 2})

# 4. Hybrid：weights 對應 retrievers 的順序 [sparse, dense]
ensemble_retriever = EnsembleRetriever(retrievers=[bm25_retriever, dense_retriever], weights=[0.5, 0.5])

# 5. 查詢，並把三種結果並排比較
for q in ["HTTP 500 status code", "Tell me about slithering reptiles", "snake"]:
    print(f"--- {q}")
    print("  bm25 :", [d.page_content[:30] for d in bm25_retriever.invoke(q)])
    print("  dense:", [d.page_content[:30] for d in dense_retriever.invoke(q)])
    print("  ens  :", [d.page_content[:30] for d in ensemble_retriever.invoke(q)])
```

---
## 2. 實測輸出

### 2.1 輸出

```text
--- HTTP 500 status code
  bm25 : ['The HTTP 500 status code means', 'Snakes are limbless, elongated']
  dense: ['The HTTP 500 status code means', 'Java is an object-oriented pro']
  ens  : ['The HTTP 500 status code means', 'Snakes are limbless, elongated', 'Java is an object-oriented pro']
--- Tell me about slithering reptiles
  bm25 : ['Snakes are limbless, elongated', 'The HTTP 500 status code means']
  dense: ['Snakes are limbless, elongated', 'The Python programming languag']
  ens  : ['Snakes are limbless, elongated', 'The HTTP 500 status code means', 'The Python programming languag']
--- snake
  bm25 : ['Snakes are limbless, elongated', 'The HTTP 500 status code means']
  dense: ['Snakes are limbless, elongated', 'The Python programming languag']
  ens  : ['Snakes are limbless, elongated', 'The HTTP 500 status code means', 'The Python programming languag']
```

---
### 2.2 怎麼讀

- **keyword query**：BM25 和 dense 都把 HTTP 500 排第一，兩邊同意 → RRF 第一。
- **語意 query**：`reptiles` 剛好字面出現在 Snakes 那份文件，所以 BM25 也命中；dense 不靠字面也找得到。
- **兩邊的第 2 名都是雜訊**：BM25 的第 2 名分數是 0（例如 HTTP 500 query 的 Snakes），dense 的第 2 名只是「最不遠」。`EnsembleRetriever` 不會過濾低分，所以合併後 3 筆裡有 2 筆無關。
- **`snake` 的 BM25 結果是巧合**：`snake` 對不到 `Snakes`（大小寫 + 單複數），4 份文件分數全是 0；`get_top_n` 取排序後的前 `k` 筆，同分時剛好取到索引最大的 Snakes。原理見 [01-dense-vs-sparse-bm25.md](01-dense-vs-sparse-bm25.md) <u>Section 4.4</u>。

> [!warning] 合併後要再過濾或 rerank
> RRF 只排名次，不判斷「夠不夠相關」。要避免雜訊進 prompt，後面接 reranker（[reranking/01](../reranking/01-cross-encoders-and-rerankers.md)）或分數門檻。

---
### 2.3 圖解：`snake` 為什麼「命中」Snakes

```mermaid
flowchart TD
    Q["query：snake"] -->|"split()"| T["token：snake"]
    T -.->|"對不到：原文是 Snakes<br>大小寫和單複數都不同"| X["Snakes are limbless …"]
    T --> S["4 份文件的 BM25 分數<br>index 0 Python：0 · index 1 Java：0<br>index 2 HTTP 500：0 · index 3 Snakes：0"]
    S -->|"argsort 遇到同分<br>由大到小取 index 3、2"| R["BM25 回傳 k=2<br>1. Snakes …  2. HTTP 500 …"]
```

- 看起來對，其實和相關度無關。把 Snakes 那份移到 list 最前面（index 0）再查 `snake`，BM25 回傳的變成 `['The HTTP 500 status …', 'Java is an object-or…']`，Snakes 不見了（**實測**）。

---
## 3. 細節

### 3.1 和原筆記的差異

> [!note] import 路徑
> 原筆記寫 `from langchain.retrievers import EnsembleRetriever`。在 langchain 1.4.6 實測：
> ```text
> ModuleNotFoundError: No module named 'langchain.retrievers'
> ```
> 舊的 chains / retrievers 搬到 `langchain-classic` 套件，要寫 `from langchain_classic.retrievers import EnsembleRetriever`。另外 import `langchain_community` 會出現 `DeprecationWarning: langchain-community is being sunset and is no longer actively maintained`，`BM25Retriever` 目前仍在這個套件裡。

---
## Self-Test

1. `weights=[0.5, 0.5]` 對應的是哪兩個 retriever？順序由什麼決定？
2. 為什麼 HTTP 500 query 的合併結果裡會出現 Snakes 那份文件？
3. `snake` 這個 query，BM25 把 Snakes 排第一，代表 BM25 有找到它嗎？

<details>
<summary>答案</summary>

1. 依 `retrievers=[bm25_retriever, dense_retriever]` 的順序，第一個權重給 BM25、第二個給 dense。
2. BM25 `k=2`，第 2 名即使分數是 0 也會回傳；RRF 只看名次，不會把它過濾掉。
3. 沒有。四份文件分數都是 0（大小寫和單複數都不符），排第一只是 `argsort` 處理同分時的結果。

</details>
