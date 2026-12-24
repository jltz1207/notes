---
title: Chunking 技巧總覽
aliases: [chunking techniques, fixed-size chunking, overlap, parent-child]
tags: [rag, chunking]
created: 2026-08-03
related: ["[[01-chunking-classification]]", "[[03-chunk-size-selection]]"]
---

# 0. Chunking Topics

## Lookup

- [1. Fixed-Size Chunking (with Overlap)](#1-fixed-size-chunking-with-overlap)
- [2.1 Recursive Character Spliting](#21-recursive-character-spliting)
- [2.2 Markdown/Code](#22-markdowncode)
- [2.3 Table Handling](#23-table-handling)
- [3.1 Multi-Vector Pattern](#31-multi-vector-pattern)
- [3.2 Parent-Child Hierarchy](#32-parent-child-hierarchy)
- [4. Sementic Chunking](#4-sementic-chunking)
- [5. Late Chunking](#5-late-chunking)

---
# 1. Fixed-Size Chunking (with Overlap)

## Fixed-Size Chunking

![Fixed-size chunking：每 500 字元硬切，會切在單字中間、失去 context；優點是簡單、快、大小可預測，只適合 quick prototype，不適合 production](images/fixed-size-chunking.png)

最簡單的切法：決定固定的字元數或 token 數，到了就切。

- **邏輯**：「每 500 個字元，在 database 新增一列。」
- **風險**：它「看不到 context」，可能切在句子中間：
  - *Chunk 1*："...the most important rule is that you should never"
  - *Chunk 2*："press the red button under any circumstances."
- **結論**：適合簡單的文字，用在技術手冊很危險。

---
## Overlap 策略

為了解決「切在句子中間」的問題，我們用 **overlap**：Chunk 1 的結尾和 Chunk 2 的開頭共用同一段文字。

- **設定**：
  - Chunk size：500 個字元。
  - Chunk overlap：100 個字元。
- **結果**：關鍵事實剛好在 chunk 最後面時，下一個 chunk 也會帶著這段 context，意思不會斷掉。

---
### Code 說明

```python
from langchain_text_splitters import CharacterTextSplitter

# Load your raw text
text = "Your long salary policy document text goes here..."

# Define the Level 1 strategy
splitter = CharacterTextSplitter(
    separator = "\n\n",     # Try to split by double newlines first
    chunk_size = 1000,      # Max size of 1000 characters
    chunk_overlap = 200,    # Keep 200 characters from the previous chunk
    length_function = len   # Use character length for Level 1
)

chunks = splitter.split_text(text)

print(f"Created {len(chunks)} chunks.")
print(f"Sample Chunk: {chunks[0][:100]}...")
```

---
## Token vs 字元（模型看到的樣子）

做 AI engineering 時，要從「字元」改成用 **token** 思考。

- **字元**："Hello" 是 5 個字元。
- **Token**："Hello" 是 1 個 token。
- **問題**：Gemini、GPT 等 LLM 有 **token 上限**（例如 8k、32k 或 1M）。
- **做法**：切 chunk 時用 **token counter**（例如 OpenAI 的 `tiktoken` 或 Gemini 的 tokenizer），確保 chunk 不會意外超過 embedding model 的容量。

---
## Level 1 的陷阱

新手最常犯的錯，是把 `chunk_size` 設得太小（例如 100 個字元）。

- **為什麼？** Vector 需要足夠的內容才有清楚的意思。如果 chunk 只有 "The manager said,"，這個 vector 就沒有用，因為這句話什麼意思都可能。
- **建議值**：一般筆記通常 **500–1000 個字元**，技術文件 **200–400 tokens**。

---
# 2.1 Recursive Character Spliting

## Recursive Character Splitting

![Recursive chunking：依序嘗試用段落、換行、句號、逗號、空白切，仍太大才往下一層，最後才切字元；圖中標為 recommended default](images/recursive-chunking.png)

---
### Separator

- Splitter 有一份依優先順序排列的 separator 清單
- 運作方式像 decision tree
- 超過長度時「往回找」，再依序 fallback

**例子**

1. `"\n\n"`（兩個換行 / 段落）
2. `"\n"`（一個換行 / 行）
3. `" "`（空格 / 單字）
4. `""`（單一字元，最後手段）

---
### 例子

Chunk size：100 個字元

**Step 1：先試 Level 1（`\n\n`）**。Splitter 找 `\n\n`，在中間找到一個。

* *Part A*："Python is a great language. It is used for AI."（**46 chars**）→ **成功**。小於 100，成為 **Chunk 1**。
* *Part B*："FastAPI is a modern web framework for Python. It is built on top of Starlette and Pydantic."（**91 chars**）→ **成功**。也小於 100，成為 **Chunk 2**。

**Step 1(b)**：如果 Part B **超過** 100 個字元，就開始「遞迴」：

- Fallback 到 `\n`：splitter 從第 100 個字元開始**往回找**優先順序最高的 separator `["\n\n", "\n", " "]`
- Fallback 到空格：完全沒有換行時，找最後一個空格（例如第 95 個字元），避免把單字切成兩半

---
### Overlap

最佳做法：**10% – 20% overlap**（例如 `chunk_size=500`，`chunk_overlap=50` 到 `100`）。

為了不讓 AI 在 chunk 之間失去上下文，recursive splitter 會把 Chunk 1 的結尾帶一點到 Chunk 2 的開頭。

- **Chunk 1**："...It is used for AI."
- **Chunk 2**："(Overlap) It is used for AI. FastAPI is a modern..."

這樣 Chunk 2 的 vector 仍然知道它在講 AI 和 Python。

相對於 fixed-length 的優點：避免 Level 1 切在句子中間的問題。它會稍微縮短或拉長 chunk，讓結尾落在自然的停頓處。

#### 例子

```python
splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=200, separators=["\n\n", "\n", " ", ""])
```

```text
[ Document Start ] ----------------------------------------------------------->

Chunk 1:  |============== 500 chars ================|
Chunk 2:                |-- 200 overlap --|
                         |============== 500 chars ==============|
Chunk 3:                                  |-- 200 overlap --|
                                          |============== 500 chars ==============|
```

- 200 指 200 個字元（包含空格）

---
### Code

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

# 1. Sample text with varied structure
# Notice the different "natural breaks": Paragraphs, Newlines, and Sentences.
raw_text = """1. Introduction to Python
Python is a high-level, general-purpose programming language. Its design
philosophy emphasizes code readability.

2. Web Frameworks
FastAPI is a modern, fast (high-performance), web framework for building APIs
with Python 3.8+ based on standard Python type hints.
It is built on top of Starlette for the web parts and Pydantic for the data
parts.

3. Final Thoughts
AI Engineering requires a solid understanding of data pipelines and vector
databases."""

# 2. Initialize the Splitter
# We set a small chunk_size here to see the "recursion" in action.
splitter = RecursiveCharacterTextSplitter(
    chunk_size=150,        # The maximum characters allowed per chunk
    chunk_overlap=20,      # How many characters to "carry over" from the previous chunk
    separators=["\n\n", "\n", " ", ""],  # The Priority List (Step 2 logic)
    length_function=len    # Measure by character count
)

# 3. Execute the Split
chunks = splitter.split_text(raw_text)

# 4. Inspect the results
for i, chunk in enumerate(chunks):
    print(f"--- Chunk {i+1} (Length: {len(chunk)}) ---")
    print(f"'{chunk}'")
    print("\n")
```

---
## Code 和技術文件要另外設定

```python
from langchain_text_splitters import Language, RecursiveCharacterTextSplitter

python_splitter = RecursiveCharacterTextSplitter.from_language(
    language=Language.PYTHON,
    chunk_size=500,
    chunk_overlap=50
)
```

---
# 2.2 Markdown/Code

## 切 Markdown 和 code

替 **Salary App** 或 **LoginFastapi** 的 code 做助理時，不能把 Markdown 或 Python 當成純文字處理。

- **邏輯**：chunker 找 Markdown 標題（`#`、`##`、`###`）或 code block 標記（` ``` `）。
- **目標**：把一個 function 或一節 policy 放在同一個 chunk。
- **補上 context**：切 Markdown 時，有些進階的 Level 2 splitter 會把該節標題帶進每個 chunk，讓 AI 知道它讀的是*哪一條* policy。

**Code**

```python
from langchain_text_splitters import MarkdownHeaderTextSplitter

markdown_document = """
# Salary Policy
## DevOps
DevOps engineers get a 10% bonus.
## Backend
Backend engineers got a 5% bonus.
"""

# Define which headers to "watch"
headers_to_split_on = [
    ("#", "Header 1"),
    ("##", "Header 2"),
]

splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
chunks = splitter.split_text(markdown_document)

# Now, look at the result!
# Each chunk is split exactly at the '##' and includes metadata.
for chunk in chunks:
    print(f"Content: {chunk.page_content}")
    print(f"Metadata: {chunk.metadata}")
    print("-" * 20)
```

---
## Level 2 的陷阱

Level 2 仍然可能失去「全域 context」。段落寫 "As mentioned in Section 1..." 時，如果 Section 1 在另一個 chunk，AI 就不知道它說了什麼。所以最後需要 **Level 3**。

---
# 2.3 Table Handling

## 處理 table

- Table 是 AI engineering 最難處理的內容之一，因為它本質上**不是線性的**。人讀 table 是看行和列的交叉點，一般的 chunker 卻把它當成一串平的文字。
- 如果**從中間切開 table**，AI 會失去**標題列**，第二個 chunk 裡的數字就變成沒有意義的雜訊。

**2. 策略 A：Markdown table splitting**

2026 年處理 table 的「標準」做法，是切 chunk 之前先轉成 **Markdown 格式**。

- **邏輯**：用能辨認 `| --- |` 語法的專用 splitter。
- **目標**：讓整張 table **留在同一個 chunk**。Table 太大放不下時，在每一段開頭**重複標題列**。

**3. 策略 B：語意表示（textualization）**

非常複雜的 table，企業不會用格子的形式儲存，而是把每一列轉成**獨立的句子**。

- **原始的列**：`DevOps | $120k | 10%`
- **轉換後的 chunk**：*"The salary for a DevOps role is $120k with a 10% bonus."*

為什麼比較好：把一列變成句子，vector 會精準很多。有人搜尋 "DevOps pay" 時，這個句子的 vector 會很符合；原始的 table 列對 embedding model 來說雜訊可能太多。

**4. 策略 C：懂版面的 OCR（企業做法）**

Table 在排版混亂的 PDF 裡時，`pypdf` 可能讀不對欄位。大企業會用 **Azure Document Intelligence** 或 **AWS Textract** 之類的工具：

1. 這些工具「看得到」table 的線。
2. 把 table 轉成 **JSON object**。
3. 你再 embed 這份 JSON，或它的摘要。

---
# 3.1 Multi-Vector Pattern

---
# Multi-Vector Pattern

Multi-Vector Retriever 把兩種文字分開：用來 embedding / vector search 的，和給 LLM 當 context 的。

- 標準 RAG：embed 進 vector database 的 chunk，就是餵給 LLM 的內容。
- Multi-Vector：同一份文件或 payload，可以建立**多個 vector 或表示法**。

```text
[ Summary / Question / Sub-chunk Vector ] --(Points to ID)--> [ Raw / Parent Document in Docstore ]
```

---
## 例子

另一個 Level 3 技巧，是替**同一段文字建立多個 vector**。

- **文字**：一份 5 頁的 PDF，講 "Login Logic"。
- **Vector**：產生 5 種不同的摘要。
- **DB**：把這 5 個摘要存進 vector DB，全部連到同一個原始檔案。

**為什麼？** 使用者會用不同的方式問問題。有多個「摘要」vector，搜尋命中的機會就比較高。

---
## 常見的 multi-vector 用法

* **摘要**：替長文件 / table 產生簡短摘要，embed 摘要，但檢索時回傳完整的原始文件。
* **假設性問題**：產生 3–5 個這個 chunk 能回答的使用者問題，embed 這些問題，再指回原本的 chunk。
* **Multi-modal**：embed 圖片說明或抽取出來的 table，指回原本的頁面或圖片。

| 項目 | Multi-Vector Retriever | Parent-Child Splitter |
| :---- | :---- | :---- |
| **關係** | 上層的**架構 design pattern** | 使用 multi-vector 概念的一種**具體 chunking / 檢索實作** |
| **Index 什麼** | 摘要、產生的問題、sub-chunk、圖片說明 | 只 index **小的 child 文字 chunk** |
| **取回什麼** | 完整的原始文件、摘要，或指定的 payload | **較大的 parent context 區塊** |
| **主要目標** | 彈性的對應方式（例如用意圖比對、回傳細節） | 解決 context 長度和搜尋精準度的取捨 |

---
## Code

```python
# 1. Setup Models & Stores
llm = ChatOpenAI(temperature=0, model="gpt-4o-mini")
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

# Vectorstore stores summary vectors; Docstore stores full raw documents
vectorstore = Chroma(collection_name="summaries", embedding_function=embeddings)
store = InMemoryByteStore()
id_key = "doc_id"

# Initialize MultiVectorRetriever
retriever = MultiVectorRetriever(
    vectorstore=vectorstore,
    byte_store=store,
    id_key=id_key,
)
```

```python
# 2. Sample Long Documents
docs = [
    Document(
        page_content="""
        Project Alpha Q2 2026 Financial Update:
        Revenue reached $14.2M, representing a 22% year-over-year growth driven mainly by enterprise contracts.
        Gross margin expanded to 68% due to improved server utilization and automated deployment pipelines.
        Operating expenses increased by 15% due to aggressive engineering hires in the platform team.
        Cash flow from operations remains strong at $3.8M. The board approved a $1M R&D budget increase.
        """
    ),
    Document(
        page_content="""
        Project Beta Technical Architecture & Migration Strategy:
        We are transitioning the legacy monolithic SQL Server database to a PostgreSQL cluster.
        Task queues will be decoupled using Celery workers backed by Redis for async processing.
        Vector search capabilities will be integrated via ChromaDB with multi-tenant isolation.
        Deployments are configured on AWS EC2 with auto-scaling groups and EFS persistent storage.
        """
    ),
]

# 3. Generate Summaries using LLM Chain
chain = (
    {"doc": lambda x: x.page_content}
    | ChatPromptTemplate.from_template("Summarize the following document in 1-2 concise sentences:\n\n{doc}")
    | llm
    | StrOutputParser()
)

print("Generating summaries...")
summaries = chain.batch(docs, {"max_concurrency": 5})

# 4. Link Summaries to Documents and Index
doc_ids = [str(uuid.uuid4()) for _ in docs]

summary_docs = [
    Document(page_content=s, metadata={id_key: doc_ids[i]})
    for i, s in enumerate(summaries)
]

# Add summary vectors to Vector Store
retriever.vectorstore.add_documents(summary_docs)

# Add full original documents to Docstore mapped by ID
retriever.docstore.mset(list(zip(doc_ids, docs)))

print(f"Indexed {len(docs)} documents and summaries successfully.\n")

# 5. Query the Retriever
query = "How is the background task processing designed?"

print(f"Query: '{query}'")
retrieved_docs = retriever.invoke(query)
```

```python
# Loop through all top results (e.g., top 4)
for i, doc in enumerate(retrieved_docs):
    print(f"--- Result {i + 1} ---")
    print(doc.page_content)
    print("\n")
```

---
## Multi-Vector Retriever 的架構

- 兩個儲存空間

```text
User Query
    |
    ▼
[ 1. Vector Store ]  ---> Searches summary / child embeddings
    |
    ▼  (Returns matching doc_ids, e.g., ["id_101", "id_202"])
[ 2. Docstore ]      ---> Fetches raw full documents by key
    |
    ▼
Returns Full Parent Docs
(Passed to the LLM)
```

---
### 1. Vector store

**Vector store**（例如 Chroma、Qdrant、Pinecone）專門做高速、高維度的 similarity search。

* **存什麼**：資料的**輕量表示法**（摘要、sub-chunk / child chunk、產生的假設性問題），轉成數字的 embedding。
* **存的 metadata**：附在每個 vector 上的唯一識別碼（`doc_id` 或 `parent_id`）。
* **角色**：處理使用者的 query、計算 vector 相似度（例如 cosine distance）、找出最相關的輕量內容。它**不**儲存完整的來源 context。

---
### 2. Docstore（存放完整內容）

**Docstore**（例如 Redis、MongoDB、`InMemoryByteStore`、本機磁碟）是快速的 key-value 儲存空間。

* **存什麼**：**完整、沒有截斷的原始文件**（或大的 parent chunk），以唯一 ID 為 key。
* **角色**：確定性的 key-value store。Retriever 從 vector store 拿到符合的 ID 後，直接查詢（`docstore.mget([id1, id2])`），取回完整的文字給 LLM。

---
## Metadata 的對應

```python
id_key = "doc_id"

# Initialize MultiVectorRetriever
retriever = MultiVectorRetriever(
    vectorstore=vectorstore,
    byte_store=store,
    id_key=id_key,
)
```

**Step 1：Vector search**
- 回傳符合的 vector Document：`Document(page_content="...", metadata={"doc_id": "a8f3b210-..."})`

**Step 2：取出 ID**
- 讀 `retriever.id_key`（設定為 "doc_id"）
- 取出值：`doc_id = doc.metadata["doc_id"]`，得到 "a8f3b210-..."

**Step 3：從 docstore 取回**
- 用 key 查詢：`docstore.mget(["a8f3b210-..."])`
- 回傳完整的原始 Document

---
# 3.2 Parent-Child Hierarchy

## Parent-Child Hierarchy

- Parent-Child 是 Multi-Vector 這個較大概念的一種具體實作。

> - 小 chunk 適合 vector DB：意思「精準」，容易找到。
> - 大 chunk 適合 LLM：提供完整的內容，AI 不用猜。
> - Level 3 的解法，是把「搜尋用的」和「閱讀用的」分開。

---
### 關鍵概念

- **Parent chunk**：較大的文字區段（例如 500–2000 tokens，像是一節或一章），保留整體主題和 context。
- **Child chunk**：從 parent 切出來的較小區段（例如 100–500 tokens，像是句子或段落），用於精準的相似度比對。
- **階層關係**：child chunk 存進 vector database，metadata 帶著唯一 ID（例如 `parent_id`）連回 parent chunk。

**檢索怎麼進行**

1. **Query**：拿使用者的 query 和小的 **child chunk** 的 embedding 比對，找出最相關的具體資訊。
2. **查詢 ID**：找到相關的 child 之後，查出它們的 `parent_id`。
3. **回傳**：把完整的 **parent chunk**（或幾個相關 child 的 parent 合起來）送給 LLM 生成。

---
### Code

```python
import os
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.retrievers import ParentDocumentRetriever
from langchain.storage import InMemoryStore
from langchain_community.document_loaders import PyPDFLoader

load_dotenv()

# 1. Initialize the Embedding Model (The Translator)
embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")

# 2. Setup the Vector Store (For the Child Chunks)
# This only stores the tiny vectors for searching
vectorstore = Chroma(
    collection_name="salary_policy_parts",
    embedding_function=embeddings,
    persist_directory="./chroma_db"
)

# 3. Setup the Docstore (For the Parent Chunks)
# This stores the full-sized text blocks that the LLM will actually read
store = InMemoryStore()

# 4. Define the Two-Level Splitter Strategy
# Parent: Big enough to provide full context
parent_splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=0)
# Child: Small enough to be very specific during search
child_splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
```

```python
# 5. Initialize the ParentDocumentRetriever
retriever = ParentDocumentRetriever(
    vectorstore=vectorstore,
    docstore=store,
    child_splitter=child_splitter,
    parent_splitter=parent_splitter,
)

# 6. Load and Add Documents
loader = PyPDFLoader("salary_policy.pdf")
docs = loader.load()

# This command:
# a) Splits docs into Parents
# b) Splits Parents into Children
# c) Adds Children to VectorDB & Parents to Docstore
retriever.add_documents(docs)

# 7. Testing the Retrieval
query = "What is the vesting period for stock options?"
# This finds the best Child chunk but RETURNS the full Parent chunk
retrieved_docs = retriever.invoke(query)

print(f"Retrieved {len(retrieved_docs)} parent documents.")
print("--- Full Context for LLM ---")
print(retrieved_docs[0].page_content)
```

**說明**

- `retriever.add_documents(docs)`：最關鍵的一步。它替每個 parent 區塊產生唯一的 `parent_id`，由這個 parent 切出的每個 child 都在 metadata 帶著這個 ID。
- **Vector store**：ChromaDB 只「知道」300 個字元的 child chunk。
- **Docstore**：`InMemoryStore` 基本上就是一個 dictionary（`{parent_id: "full text..."}`）。
- **檢索**：搜尋時，LangChain 找出最好的 `child_id`，查它的 `parent_id`，再從 `InMemoryStore` 取出 1500 個字元的區塊。

---
## 取捨

| 面向 | 一般 chunking | Parent-Child chunking |
| :---- | :---- | :---- |
| **儲存架構** | 簡單（一個 vector store） | 兩個儲存空間（child 用 vector store + parent 用 key-value doc store） |
| **檢索速度** | 快（一步 vector search） | 稍慢（vector search + 查 parent ID） |
| **維護** | 低 | 較高（更新 / 刪除資料時，兩層要同步） |
| **適合** | 短文章、FAQ、簡單的 Q&A | 複雜、多頁、互相關聯的文件 |

---
## Usecase

---
## 另一種做法：Multi-Vector

---
# 4. Sementic Chunking

## Semantic Chunking

![Semantic chunking：折線圖比較 S1 到 S7 相鄰句子的 similarity，在 S4 驟降處切開，前面是 OAuth 主題、後面是 Rate Limiting 主題](images/semantic-chunking.png)

- 用 embedding model 讀文字，只在**意思**（主題）真的改變時才切
- splitting 已經用 Embedding Function（早一步，正常是在 add_document 時才用）
- 用 Semantic Chunker 時，chunk 大小不會一致：Chunk 1 可能 300 個字元，Chunk 2 可能 1,500，Chunk 3 可能 80

---
## 步驟

Semantic Chunker 不是數字母，而是對文字做數學分析：

1. **切句子**：先把整份 PDF 拆成個別的句子。
2. **轉成 vector**：把每個句子送給 embedding model（例如 Gemini），變成 vector。
3. **計算距離**：比較句子 1 和句子 2、句子 2 和句子 3……檢查它們之間的 cosine distance。
4. **決定切在哪裡**：
   - 兩個句子很相似（例如都在講 401k matching）→ 放進同一個 chunk。
   - 距離突然「飆高」（例如從 401k matching 變成 disciplinary procedures）→ 判定主題改變，切開。

---
## Threshold 怎麼調

上面最重要的參數是 `breakpoint_threshold_amount`，由它控制切得多細。

- `breakpoint_threshold_type="percentile"`：評估文件裡所有句子之間的轉換。
- 設成 `95`：只在主題大幅改變時才切（例如從 "Health Benefits" 跳到 "Server Architecture"）。Chunk 較少、很大。
- 設成 `50`：每個小轉變都會切（例如從 "Dental" 到 "Vision"）。Chunk 很多、很小。

---
## Code 範例

```python
from langchain_experimental.text_splitter import SemanticChunker
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.document_loaders import PyPDFLoader

# 1. Load the HR Policy
loader = PyPDFLoader("2026_Corporate_Policies.pdf")
raw_docs = loader.load()

# 2. Initialize the Embedding Model (The "Brain" for the chunker)
embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")

# 3. Create the Semantic Chunker
# We use the "percentile" method to determine what qualifies as a "topic shift"
semantic_splitter = SemanticChunker(
    embeddings,
    breakpoint_threshold_type="percentile",
    breakpoint_threshold_amount=80  # Only cut on the top 20% most drastic topic shifts
)

# 4. Execute the Split
# Note: This takes longer than Recursive chunking because it has to embed the text FIRST
semantic_chunks = semantic_splitter.split_documents(raw_docs)

print(f"Created {len(semantic_chunks)} highly-focused semantic chunks.")

# 5. Now you add these to ChromaDB exactly as we did in Level 3
# vector_store.add_documents(semantic_chunks)
```

---
## Semantic vs Recursive

| 項目 | Level 3（Recursive） | Level 4（Semantic） |
| :---- | :---- | :---- |
| **Context 品質** | 好，但可能把一條薪資規則切成兩半 | 完美，完整的想法會放在一起 |
| **Ingestion 速度** | 非常快（在本機以毫秒計） | 較慢（切之前要呼叫 API 做 embedding） |
| **Ingestion 成本** | 免費 | 花 API 額度：切的時候 embed 一次，存進 ChromaDB 時再 embed 一次 |
| **適合** | 大量文件、簡單的 FAQ | 複雜的法律、財務，或嚴格的 HR policy |

---
# 5. Late Chunking

![Traditional 與 Late Chunking 對比：前者先切 chunk 再各自 embed，失去跨 chunk 的 context；後者先 embed 整份文件得到 token embeddings，再切 chunk 並 pooling，保留全文 context](images/late-chunking.png)
