# 0\. Chunking Topics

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

# 1\. Fixed-Size Chunking (with Overlap)

## Fixed-Size Chunking

![Fixed-size chunking：每 500 字元硬切，會切在單字中間、失去 context；優點是簡單、快、大小可預測，只適合 quick prototype，不適合 production](images/fixed-size-chunking.png)

This is the simplest way to "shred" a document. You decide on a fixed number of characters or tokens and cut the text exactly at that limit.

- **The Logic:** "Every 500 characters, create a new row in the database."
- **The Risk:** It is "context blind." It might cut a sentence right in the middle:
  - *Chunk 1:* "...the most important rule is that you should never"
  - *Chunk 2:* "press the red button under any circumstances."
- **Verdict:** Great for simple text, but dangerous for technical manuals.

---

## Overlap Strategy

To solve the "Mid-Sentence Cut" problem, we use **Overlap**. This means the end of Chunk 1 and the beginning of Chunk 2 share the same text.

- **How it works:** * Chunk Size: 500 characters.
  - Chunk Overlap: 100 characters.
- **The Result:** The AI always has "peripheral vision." If a key fact is at the very end of a chunk, the next chunk carries that context forward so the meaning isn't lost.

### Code Illustration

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

## Tokenization vs. Characters (The "Model's Eye" View) 

As an AI Engineer, you must stop thinking in "Characters" and start thinking in **"Tokens."**

- **Characters:** "Hello" is 5 characters.
- **Tokens:** "Hello" is 1 token.
- **The Problem:** LLMs like Gemini or GPT have a **Token Limit** (e.g., 8k, 32k, or 1M).
- **The Pro Move:** When you chunk, you should use a **Token Counter** (like `tiktoken` for OpenAI or the Gemini tokenizer). This ensures that your chunk doesn't accidentally exceed the "memory capacity" of the embedding model.

---

## The "Level 1" Trap

The biggest mistake beginners make is setting the `chunk_size` too small (e.g., 100 characters).

- **Why?** A vector needs enough "meat" to have a distinct meaning. If the chunk is just "The manager said," the vector is useless because that phrase could mean anything.
- **The Sweet Spot:** Usually **500–1000 characters** for general notes, or **200–400 tokens** for technical documentation.

# 2.1 Recursive Character Spliting

## Recursive Character Splitting

![Recursive chunking：依序嘗試用段落、換行、句號、逗號、空白切，仍太大才往下一層，最後才切字元；圖中標為 recommended default](images/recursive-chunking.png)

\- \- \- \- \- \- \- \- \-

### Seperator

- The splitter has a prioritized list of Separators  
- works like a decision tree  
- “rewind” search, look fallback if exceed

**Example**

1. `"\n\n"` (Double Newline / Paragraphs)
2. `"\n"` (Single Newline / Lines)
3. `" "` (Space / Words)
4. `""` (Individual Characters - The "Nuclear Option")

\- \- \- \- \- \- \- \- \-

### Example

Chunk Size: 100 character

**Step 1: Try Level 1 (`\n\n`)** The splitter looks for `\n\n`. It finds one in the middle.

* *Part A:* "Python is a great language. It is used for AI." (**46 chars**) — **SUCCESS.** This is smaller than 100, so it becomes **Chunk 1**.  
* *Part B:* "FastAPI is a modern web framework for Python. It is built on top of Starlette and Pydantic." (**91 chars**) — **SUCCESS.** This is also under 100, so it becomes **Chunk 2**.

**Step 1(b):** If Part B **was too long** for the 100-character box, the **"Recursion"** kicks in:

- Fallback to \\n: The splitter starts at your 100th character and **looks backward** for your highest-priority separator \["\\n\\n", "\\n", " "\]   
- Fallback to Space: If there are no newlines at all, it looks for the last space (character 995\) so it doesn't cut a word in half.

---

### Overlap 

Best Practice: Aim for **10% – 20% overlap** (e.g., `chunk_size=500`, `chunk_overlap=50` to `100`). 

To ensure the AI doesn't lose the "vibe" between chunks, the recursive splitter pulls a bit of the end of Chunk 1 into the start of Chunk 2.

- **Chunk 1:** "...It is used for AI."
- **Chunk 2:** "(Overlap) It is used for AI. FastAPI is a modern..."

This ensures that the "Smart Vector" for Chunk 2 knows it is still talking about AI and Python.

Concept: Pros (vs Fixed-Length) — It prevents the "Mid-Sentence Cut" from Level 1. It will "shrink" or "stretch" the chunk slightly to make sure it ends at a natural stop.

#### Example 

splitter \= RecursiveCharacterTextSplitter(chunk\_size=500, chunk\_overlap=200, separators=\["\\n\\n", "\\n", " ", ""\])

```
[ Document Start ] ----------------------------------------------------------->

Chunk 1:  |============== 500 chars ================|
Chunk 2:                |-- 200 overlap --|
                         |============== 500 chars ==============|
Chunk 3:                                  |-- 200 overlap --|
                                          |============== 500 chars ==============|
```

- 200 means 200 character (including space

\- \- \- \- \- \- \- \- \- \-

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

## specify for code & technical files

```python
from langchain_text_splitters import Language, RecursiveCharacterTextSplitter

python_splitter = RecursiveCharacterTextSplitter.from_language(
    language=Language.PYTHON,
    chunk_size=500,
    chunk_overlap=50
)
```

# 2.2 Markdown/Code

## Markdown & Code Splitting 

If you are building an assistant for your **Salary App** or your **LoginFastapi** code, you cannot treat Markdown or Python like plain text.

- **The Logic:** The chunker looks for Markdown headers (`#`, `##`, `###`) or code block markers (` ``` `).
- **The Goal:** To keep a "Function" or a "Policy Section" in one single chunk.
- **Context Injection:** If you split a Markdown file, some advanced Level 2 splitters will even "carry over" the Title of the section into every chunk so the AI knows *which* policy it's reading.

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

## Trap in Level 2

Even at Level 2, you can lose "Global Context." If a paragraph says "As mentioned in Section 1...", the AI won't know what Section 1 said if it's in a different chunk. This is why we eventually need **Level 3**. 

# 2.3 Table Handling

## Table Handling

- It is one of the most difficult challenges in AI Engineering because tables are inherently **non-linear**. Humans read them by looking at row/column intersections, but standard chunkers read them as a flat stream of text.  
- If you **split a table in the middle**, the AI loses the **"Headers,"** and the numbers in the second chunk become meaningless noise.

**2. Strategy A: Markdown Table Splitting**

The "standard" way to handle tables in 2026 is to ensure they are converted to **Markdown format** before chunking.

- **The Logic:** You use a specialized splitter that recognizes the `| --- |` syntax.
- **The Goal:** It forces the entire table to **stay in one single chunk.** If the table is too big for one chunk, it **duplicates the header** at the top of every fragment.

**3. Strategy B: Semantic Representation (Textualization)**

For very complex tables, enterprises don't store the table as a grid. They convert each row into a **standalone sentence**.

- **Raw Row:** `DevOps | $120k | 10%`
- **Transformed Chunk:** *"The salary for a DevOps role is $120k with a 10% bonus."*

Why this is better: By turning the row into a sentence, you create a much "sharper" vector. When someone searches for "DevOps pay," the vector for that sentence will match perfectly, whereas a raw table row might be too "noisy" for the embedding model to understand.

**4. Strategy C: Layout-Aware OCR (The Enterprise Way)**

If your table is inside a messy PDF, `pypdf` might fail to read the columns correctly. Big enterprises use tools like **Azure Document Intelligence** or **AWS Textract**.

1. These tools "see" the table lines.
2. They convert the table into a **JSON object**.
3. You then embed the JSON or a summarized version of it.

---

# 3.1 Multi-Vector Pattern

# Multi-Vector Pattern 

The Multi-Vector Retriever decouples the text used for embedding/vector search from the text used for LLM context generation. 

In standard RAG, the exact chunk you embed in the vector database is what you feed to the LLM. With a Multi-Vector setup, you can create **multiple vectors or representations** for a single underlying document or payload. 

```
[ Summary / Question / Sub-chunk Vector ] --(Points to ID)--> [ Raw / Parent Document in Docstore ]
```

\- \- \- \- \- \- \- \- \- \-

## Example:

Another Level 3 technique is to create **multiple vectors for one piece of text**.

- **The Text:** A 5-page PDF about "Login Logic."
- **The Vectors:** You generate 5 different summaries of the document.
- **The DB:** You store those 5 summaries in the Vector DB, all linked to the one original file.

**Why?** Users ask questions in different ways. By having multiple "summarized" vectors, you increase the chances of hitting the "bullseye" during a search.

\- \- \- \- \- \- \- \- \- \-

## Common Multi-Vector Use Cases 

* **Summaries:** Generate a concise summary of a long document/table, embed the summary, but return the full original document upon retrieval.  
    
* **Hypothetical Questions:** Generate 3–5 hypothetical user questions that a chunk answers, embed those questions, and point them back to the original chunk.  
    
* **Multi-Modal:** Embed image captions or extracted tables, pointing back to the original page or image.

\- \- \- \- \- \- \- \- \- \-

| Feature | Multi-Vector Retriever | Parent-Child Splitter |
| :---- | :---- | :---- |
| **Relationship** | The overarching **architectural design pattern**. | A specific **chunking/retrieval implementation** using the multi-vector concept. |
| **Indexing Mechanism** | Can index summaries, generated questions, sub-chunks, or image captions. | Specifically indexes **small child text chunks**. |
| **Retrieved Payload** | Can retrieve full raw documents, summaries, or specific mapped payloads. | Retrieves the **larger parent context block**. |
| **Primary Goal** | Flexible representation mapping (e.g., matching intent vs. returning detail). | Resolving the context-length vs. search-precision trade-off. |

\- \- \- \- \- \- \- \- \- \-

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

## Multi-Vector Retriever architecture  

- Dual-storage

```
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

\- \- \- \- \- \- \- \- \-

### 1\. Vector store

The **Vector Store** (e.g., Chroma, Qdrant, Pinecone) is optimized for high-speed, high-dimensional similarity search.

* **What it stores:** **Lightweight representations** of your data—such as summaries, sub-chunks (child chunks), or generated hypothetical questions—converted into numerical embeddings.  
* **Metadata stored:** A unique identifier link (`doc_id` or `parent_id`) attached to each vector.  
* **Its role:** It processes incoming user queries, calculates vector similarity (e.g., cosine distance), and finds the most relevant light payload. It does **not** store the full, heavy source context.

### 2\. Docstore (The Payload Vault)

The **Docstore** (e.g., Redis, MongoDB, `InMemoryByteStore`, local disk) is a fast key-value lookup store.

* **What it stores:** The **full, un-truncated, original documents** (or large parent chunks), keyed by their unique IDs.  
* **Its role:** It acts as a deterministic key-value store. When the retriever gets a matching ID from the Vector Store, it performs a direct lookup (`docstore.mget([id1, id2])`) to fetch the rich, context-heavy text for the LLM.

\- \- \- \- \- \- \- \- \- \-

## Metadata mapping 

```python
id_key = "doc_id"

# Initialize MultiVectorRetriever
retriever = MultiVectorRetriever(
    vectorstore=vectorstore,
    byte_store=store,
    id_key=id_key,
)
```

**Step 1: Vector Search**
&nbsp;&nbsp;└─ Returns matching vector Document:
&nbsp;&nbsp;&nbsp;&nbsp;`Document(page_content="...", metadata={"doc_id": "a8f3b210-..."})`

**Step 2: ID Extraction**
&nbsp;&nbsp;└─ Reads `retriever.id_key` (which was configured as "doc_id")
&nbsp;&nbsp;└─ Extracts value: `doc_id = doc.metadata["doc_id"]`  # "a8f3b210-..."

**Step 3: Docstore Fetch**
&nbsp;&nbsp;└─ Executes key lookup: `docstore.mget(["a8f3b210-..."])`
&nbsp;&nbsp;└─ Returns full raw Document!

# 3.2 Parent-Child Hierarchy

## Parent-Child Hierarchy 

- Parent-Child is a specific implementation pattern of the broader Multi-Vector paradigm. 


| Small Chunks are great for the Vector DB. (They have "sharp" meanings and are easy to find).  Big Chunks are great for the LLM. (They provide the full story so the AI doesn't have to guess).  Level 3 solves this by separating what we search from what we read.   |
| :---- |

### Key Concept

- **Parent Chunks:** Larger segments of text (e.g., 500–2000 tokens, such as sections or chapters) that preserve the overarching theme and context.
- **Child Chunks:** Smaller segments (e.g., 100–500 tokens, such as sentences or paragraphs) derived from a parent, used for highly precise similarity matching.
- **Hierarchical Relationship:** Child chunks are indexed in the vector database with metadata linking them back to their parent chunk via a unique ID (e.g., `parent_id`).

**How the Retrieval Process Works**

1. **Querying:** A user query is compared against the embeddings of the small **child chunks** to find the most relevant specific information.
2. **Lookup:** Once relevant children are identified, the system looks up their associated `parent_id`.
3. **Return:** The full **parent chunk** (or a stitched set of relevant children's parents) is sent to the Large Language Model (LLM) for generation.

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

**Explanation**

`retriever.add_documents(docs)`: This is the magic step. It assigns a unique `parent_id` to every parent block. Every child block created from that parent carries that ID in its metadata.

**The Vector Store**: ChromaDB only "knows" about the 300-character child chunks.

**The Docstore**: The `InMemoryStore` is basically a dictionary (`{parent_id: "full text..."}`).

**The Retrieval**: When you search, LangChain finds the best `child_id`, looks up its `parent_id`, and pulls the 1500-character block from the `InMemoryStore`.

---

## Trades off

| Factor | Flat/Standard Chunking | Parent-Child Chunking |
| :---- | :---- | :---- |
| **Storage Architecture** | Simple (Single vector store) | Dual storage (Vector store for children + key-value doc store for parents) |
| **Retrieval Speed** | Fast (Direct 1-step vector search) | Slightly slower (Vector search + Parent ID lookup step) |
| **Maintenance** | Low | Higher (Updating/deleting data requires syncing both layers) |
| **Best For** | Short articles, FAQs, simple Q&A | Complex, multi-page, interconnected docs |

---

## Usecase

## Other Approach: Multii-Vector

# 4\. Sementic Chunking

## Semantic Chunking

![Semantic chunking：折線圖比較 S1 到 S7 相鄰句子的 similarity，在 S4 驟降處切開，前面是 OAuth 主題、後面是 Rate Limiting 主題](images/semantic-chunking.png)

- uses an AI Embedding model to read the text and only makes a cut when the **meaning** (the topic) actually changes   
    
- splitting 已經用 Embedding Function (早一步, 正常: add\_document ）

- When you run a Semantic Chunker, your chunks will no longer be uniform. Chunk 1 might be 300 characters, Chunk 2 might be 1,500, and Chunk 3 might be 80\. 

## Steps

Instead of counting letters, the Semantic Chunker performs a mathematical analysis on your text:

1. **Sentence Splitting:** First, it breaks your entire PDF into individual sentences.
2. **Vector Translation:** It sends every single sentence to your Embedding Model (e.g., Gemini) to turn it into a vector.
3. **Distance Calculation:** It compares Sentence 1 to Sentence 2, Sentence 2 to Sentence 3, etc., checking the "Cosine Distance" between them.
4. **The Cut:** If the math shows that two sentences are very similar (e.g., both are about 401k matching), it glues them together into the same chunk. If the distance suddenly "spikes" (e.g., the text shifts from 401k matching to disciplinary procedures), the chunker recognizes the topic change and makes a cut.

---

## The "Threshold" Lever 

The most important part of the code above is the `breakpoint_threshold_amount`. This is your steering wheel.

- `breakpoint_threshold_type="percentile"`: This evaluates all the sentence transitions in your document.
- If you set it to `95`: It will only make a cut when the topic change is massive (e.g., jumping from "Health Benefits" to "Server Architecture"). You will get fewer, very large chunks.
- If you set it to `50`: It will make a cut at every minor shift (e.g., shifting from "Dental" to "Vision"). You will get many, very small chunks.

---

## Example Code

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

| Feature | Level 3 (Recursive) | Level 4 (Semantic) |
| :---- | :---- | :---- |
| **Quality of Context** | Good, but might split a salary rule in half. | Perfect. Keeps whole thoughts together. |
| **Ingestion Speed** | Blazing fast (runs locally in milliseconds). | Slower (requires an API call to embed the text before splitting). |
| **Ingestion Cost** | Free. | Costs API credits because you embed during the split, and then embed again for ChromaDB. |
| **Best Used For** | Massive documents, simple FAQs. | Complex legal, financial, or strict HR policies. |

# 5\. Late Chunking

![Traditional 與 Late Chunking 對比：前者先切 chunk 再各自 embed，失去跨 chunk 的 context；後者先 embed 整份文件得到 token embeddings，再切 chunk 並 pooling，保留全文 context](images/late-chunking.png)
