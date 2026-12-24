---
title: Retriever 介面
aliases: [Retriever, as_retriever]
tags: [rag, langchain, retrieval]
created: 2026-08-03
related: ["[[03-base-retriever-and-callbacks]]", "[[02-retriever-parameters]]"]
---

# Retriever

---
# Retriever（interface）

程式設計裡，interface 或 abstract class 指的是一份通用的規格。

LangChain 的「Retriever」規格只說一件事：

- 「給我一個 query 字串，我保證回傳一個 list 的文字 chunk。」

---
## 同一個 Retriever interface 底下的 4 種實作

**Vector store retriever**：執行 `vector_store.as_retriever()`，之後每次呼叫就去查 **Chroma vector database**，跑 ANN similarity search，帶回 chunk。

**Search engine retriever**：初始化 `TavilySearchAPIRetriever`。它完全不碰 vector database，而是送 HTTP request 給 **Google/Tavily Search**，取前 3 個網頁，當成文字 chunk 回傳。

**SQL database retriever**：自己寫一個 retriever，呼叫時在 **PostgreSQL database** 執行傳統的 `SELECT * FROM welfare_reports WHERE text LIKE '%query%'`。

**Local file retriever**：打開**本機的 `notes.txt`**，用 Python 基本的字串比對逐行檢查，回傳符合的句子。

![BaseRetriever 是統一介面：LLM application 同樣呼叫 retriever.invoke(query)，背後可以是 vector database、search engine、SQL database 或 local file，最後都回傳 LangChain documents 的 list](images/image16.png)

---
## 這樣設計的好處

- 基礎設施換掉時，應用程式其他的 code 不用改
- 它是一個 runnable

---
# as_retriever

---
# as_retriever

- 一個 utility method，把 **Vector Store** object 轉成 **Retriever** object
- 讓它從被動的資料倉庫，變成標準化的主動元件，可以接進 LangChain 的 pipeline、agent 或 chain

---
# **similarity_search** vs **as_retriever**

## 低階存取

- 輸入：該 database 專用的參數

```python
vector_store.similarity_search(query, k=4, filter={...})
vector_store.max_marginal_relevance_search(...)
```

---
## Retriever interface（框架的高階標準）

`as_retriever` 產生的 object 可以直接放進 **chain**，AI 在回答之前就會自動「取回」自己的 context。

- 輸入：query prompt
- 不在乎資料*從哪裡*來（vector database、Google Search API、SQL database、本機文字檔都可以）

```python
retriever.invoke(query)
```

| 面向 | vector_store.similarity_search() | retriever = vector_store.as_retriever() |
| :---- | :---- | :---- |
| **本質** | 直接查 index 的 class method | 建立 wrapper 元件的 factory method |
| **執行時機** | **立即**：一執行就查 database | **延後**：呼叫 .invoke() 才執行 |
| **回傳** | 固定的 Python list[Document] | VectorStoreRetriever object（一個 Runnable） |
| **能不能接 pipeline** | 不容易放進 LCEL chain | 直接接進 LCEL chain、agent、graph |
| **演算法彈性** | 固定用基本的 vector distance | 可以用 search_type="mmr" 或 threshold 切換策略 |

---
# retriever.invoke(*query*)

- 叫 retriever「去拿資料」的主要指令

---
## 步驟

1. **Embed query**：用 embedding model（例如 Gemini）把文字 query 變成 vector（一串數字）。
2. **算相似度**：到 **ChromaDB** 找數學上最接近這個 vector 的 chunk。
3. **套用你設定的規則**：套用之前設定的 `search_type`（例如用 MMR 增加多樣性）和 `k`（結果數量）。
4. **回傳 Document list**：回傳的是 object 的 list，不只是文字。

---
## 回傳的 object

- 一個 list 的 document

```python
[
    Document(
        page_content="DevOps engineers earn an average of $120,000.",
        metadata={'source': 'hr_manual.pdf', 'page': 5}
    ),
    Document(
        page_content="Senior DevOps roles include a 15% bonus.",
        metadata={'source': 'hr_manual.pdf', 'page': 6}
    )
]
```

---
## Code

```python
query = "Tell me about the 401k match."
docs = retriever.invoke(query)
```
