# Core Data Modeling

## File Folder System

The hierarchy: Tenant → Database → Collection.

![Chroma 的階層：一個 Tenant 底下有多個 Database，每個 Database 有多個 Collection，每個 Collection 有多個 Doc](images/chroma-tenancy-hierarchy.png)

```
[Tenant: North_America_Region]
  |-- [Database: Retail_Banking]
  |     |-- [Collection: Customer_FAQs]   --> (Vectors for front-line tellers)
  |     `-- [Collection: Loan_Guidelines] --> (Vectors for mortgage officers)
  `-- [Database: Wealth_Management]
        `-- [Collection: Compliance_Rules] --> (Vectors for high-net-worth portfolios)

[Tenant: Europe_Region]
  |-- [Database: Retail_Banking]
  |     |-- [Collection: Customer_FAQs]     --> (Localized in French/German/etc.)
  |     `-- [Collection: GDPR_Regulations]  --> (Vectors for strict EU privacy rules)
  `-- [Database: Investment_Banking]
        `-- [Collection: Market_Research]
```

**1. The Tenant (The "Building")**

The **Tenant** is the top-level container. In a software-as-a-service (SaaS) application, you would typically assign one Tenant to each of your corporate customers.

- **Isolation:** Data in "Company A" is physically and logically invisible to "Company B."
- **Default:** If you don't specify one, Chroma puts everything in `default_tenant`.

**2. The Database (The "Floor")**

Inside a Tenant, you can have multiple **Databases**. This is a way to group related data for specific applications or departments within that company.

- **Logical Grouping:** You might have one database for `HR_Documents` and another for `Product_Support`.
- **Default:** If you don't create one, it uses `default_database`.

**3. The Collection (The "Filing Cabinet")**

The **Collection** is where the real work happens. This is equivalent to a Table in SQL or a Folder full of documents.

- **The "Rows":** This is where you actually store your text, your metadata, and those mathematical "vectors."
- **Search Boundary:** When you perform a search, you search *within* a specific collection. You don't usually search across multiple collections at once.

By default, when you write `chromadb.PersistentClient(path="./my_local_vector_db")`, Chroma silently assigns everything to a tenant named `"default_tenant"`.

Use `default_tenant`:

```python
# Initialize the Persistent Client
# This creates a folder named 'my_local_vector_db' on your machine
client = chromadb.PersistentClient(path="./my_local_vector_db")

# Any collection you create here will be saved inside that folder automatically
collection = client.get_or_create_collection("langchain_notes")

collection.add(
    documents=["Persistent client ensures data survives restarts."],
    ids=["id_001"]
)
```

Use a defined tenant:

```python
# Set your custom tenant here
client = chromadb.PersistentClient(
    path="./my_local_vector_db",
    tenant="acme_corp_tenant"  # <-- Define your tenant name here
)

# This collection is now cleanly isolated under the 'acme_corp_tenant' space
collection = client.get_or_create_collection("langchain_notes")

collection.add(
    documents=["Persistent client ensures data survives restarts."],
    ids=["id_001"]
)
```

---

## Vector Store

Think of a **Vector Store** instance as a **pointer or dedicated client interface to a specific Collection**.

**Vector Database (The Engine):** This is the entire software system (like ChromaDB, Pinecone, or Weaviate). It handles the hard drive storage, the HNSW indexing math, and the security.

**Vector Store (The Component):** This is the LangChain-specific abstraction. It is the "plug-in" that allows LangChain to talk to the database. When you code `vector_store = Chroma(...)`, you are creating a **Vector Store object that points to a specific collection inside the Vector Database**.

---

## Document Object

- A collection stores a list of documents.

![ChromaDB 架構：System 下有 Tenant A、B；Tenant A 有 Prod、Dev 兩個 Database；Prod 裡的 knowledge_base collection 存放大量 doc，每個 doc 包含 text chunk、vector embedding 和 metadata](images/chroma-collection-documents.png)

- Each document => a raw text chunk (paragraph of text).

| Component | Required? | What it is |
| :--- | :--- | :--- |
| **ID** | Yes | A unique string (e.g., `"doc_001"`). Chroma uses this to prevent duplicates. |
| **Document** | Optional* | The actual raw text (e.g., "The cat sat on the mat"). |
| **Embedding** | Optional* | The vector (a list of numbers). If you don't provide it, Chroma makes one from the Document. |
| **Metadata** | Optional | A dictionary of extra info (e.g., `{"author": "John", "page": 12}`). |

```
Collection: [ langchain_documentation ]
  Embedding Model Matrix: [ text-embedding-3-small ]
    [ Entry 01 ]
      ID: "lc_chunk_001"
      Document: "LangChain is a framework for developing applications powered by
                 large language models (LLMs). It simplifies..."
      Metadata: {"source": "intro.md", "chunk_index": 0, "category": "overview"}

    [ Entry 02 ]
      ID: "lc_chunk_002"
      Document: "The core building blocks of LangChain include Components
                 (modular abstractions for LLMs) and Chains (configur..."
      Metadata: {"source": "architecture.md", "chunk_index": 1, "category": "core"}

    [ Entry 03 ]
      ID: "lc_chunk_003"
      Document: "LangGraph is an extension of LangChain designed to build stateful,
                 multi-actor applications with LLMs by model..."
      Metadata: {"source": "langgraph_intro.md", "chunk_index": 0, "category": "advanced"}
```

---

## ID

### Hash-Based IDs

This is the gold standard when your data comes from files (PDFs, text files, Markdown). Instead of naming a chunk `id_1`, you run the text of that chunk through a hashing algorithm like **SHA-256**.

**Why it's better:**

- **Automatic de-duplication:** If you upload the exact same document twice, the hash will be identical. Chroma will see the ID already exists and simply "upsert" (overwrite) it rather than creating a second, identical entry.
- **Consistency:** If you change even one comma in the text, the hash changes, signaling to your system that this is a new or updated version.

```python
import hashlib

def generate_id(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

text_chunk = "ChromaDB is an AI-native vector database."
unique_id = generate_id(text_chunk)
# Result: '7a8b9c...' (a long unique string)
collection.add(ids=[unique_id], documents=[text_chunk])
```

---
### Relational / Unified IDs

If you are building an AI feature on top of an existing app (like a CRM or a Blog), your data already has a "Source of Truth" — your SQL database (PostgreSQL, MySQL, etc.).

**Why it's better:**

- **Easy lookups:** If a user deletes a comment in your app (ID: `comment_882`), you can instantly call `collection.delete(ids=["comment_882"])` without having to "search" for it.
- **Metadata syncing:** You don't need to store *everything* in Chroma. You can store just the vector and the ID in Chroma, then use that ID to fetch the full user profile or price list from your SQL database.

> **Pro-tip:** If you are chunking a long document from a SQL table, use a composite ID: `{SQL_ID}_{CHUNK_INDEX}` (e.g., `user_post_45_chunk_1`).

**Summary: which one should you use?**

| Use Case | Recommended ID Strategy |
| :--- | :--- |
| Static files (PDFs/webpages) | **SHA-256 hash** of the content. |
| App data (users/comments/products) | **Existing SQL primary key**. |
| Streaming data / chat logs | **UUID4** or **timestamp-based IDs**. |

---

## Collections (Tables)

**1. Metadata Flexibility: The "Schema-less" Part**

In a traditional database like MySQL, if you want to add a "Price" column, you have to modify the entire table structure. In Chroma, **Metadata** is just a dictionary of key-value pairs that can be different for every single document.

- **Document A** could have: `{"author": "Alice", "year": 2024}`
- **Document B** could have: `{"category": "Science", "tags": ["physics", "quantum"]}`
- **Document C** could have: `{}` (no metadata at all)

Chroma doesn't care. It stores whatever you give it. This is incredibly useful for RAG because different data sources (e.g., a Slack message vs. a PDF chapter) often have different attributes you want to keep track of.

---
### 1b) The hnsw:space Configuration

When you create a collection, you are defining the **geometry** of the search space.

```python
collection = client.create_collection(
    name="research_papers",
    metadata={"hnsw:space": "cosine"}
)
```

By adding `{"hnsw:space": "cosine"}` to the collection metadata, you are telling Chroma: "When I ask a question, calculate the 'closeness' of the vectors using the angle between them, not the straight-line distance."

**The `modify()` method**

If you realize you misspelled your collection name or want to change its purpose, you use `.modify()`.

- **What you CAN change:** The name of the collection and the metadata associated with the collection itself.
- **What you CANNOT change:** You cannot change the `hnsw:space` (distance metric) or the embedding function once documents have been added. If you need to change those, you must create a new collection and re-index your data.

---

**2. Embedding Strictness: The "Schema-strict" Part**

This is where the math kicks in. An **Embedding** is just a long list of numbers (a vector). The "dimensionality" is simply the length of that list.

- **OpenAI (`text-embedding-3-small`):** Produces a list of **1,536** numbers.
- **HuggingFace (`all-MiniLM-L6-v2`):** Produces a list of **384** numbers.

**Why you can't mix them:**

Imagine trying to calculate the distance between a 2D point (x, y) and a 3D point (x, y, z). The math breaks because there is no "z" for the 2D point.

Once you add the first document to a collection using a specific model, Chroma "locks" that collection to that model's dimensionality. If you try to add a vector of a different length later, Chroma will throw a `ValidationError`.
