# Basic Operations in Code

## Initialization & Persistent Loading

### (A) Use langchain_chroma Only

```python
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

# Initialize the embedding model
embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")

# Load (or create) the persistent database
vector_store = Chroma(
    collection_name="salary_knowledge_base",
    embedding_function=embeddings,
    persist_directory="./chroma_db"  # Files are saved here
)
```

---
### (B) Use Same Client From chromadb

- chromadb works as a master vector database.
- It ensures that your app only has one "handshake" with the database files, which prevents the "Database is Locked" errors discussed earlier.

```python
import chromadb
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

# 1. Initialize the Native Engine (The "Heart" of the DB)
# This opens the connection to the files on your disk.
native_client = chromadb.PersistentClient(path="./chroma_db")

# 2. Initialize the Embedding Model
embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")

# 3. Connect LangChain to the EXISTING Client
# Notice we pass 'client' instead of 'persist_directory'
vector_store = Chroma(
    client=native_client,
    collection_name="salary_knowledge_base",
    embedding_function=embeddings
)

# --- Why this is better ---
# You can now use the native client for admin tasks:
print(f"Items in collection: {native_client.get_collection('salary_knowledge_base').count()}")

# And use LangChain for the AI logic:
results = vector_store.similarity_search("How are bonuses calculated?")
```

---

## Adding New Documents

- You can add data in two ways: as raw text or as formal **Document** objects (which include metadata).

```python
from langchain_core.documents import Document

# Method A: Adding formal Document objects (Recommended for RAG)
new_docs = [
    Document(
        page_content="Senior DevOps bonus is 15% for 2026.",
        metadata={"source": "hr_update_v2.pdf", "section": "bonuses"}
    )
]
vector_store.add_documents(documents=new_docs)

# Method B: Adding simple strings (Quick & Dirty)
vector_store.add_texts(texts=["Junior devs get a free monitor."])
```

---

## Deleting Documents

```python
# Delete by ID
# Note: You must provide the IDs you used when adding the docs
# If you didn't provide IDs, LangChain generates UUIDs you can find via vector_store.get()
vector_store.delete(ids=["some_unique_id_123"])
```

---

## Advanced Searching

```python
query = "How much is the DevOps bonus?"

# A. Simple Similarity Search
results = vector_store.similarity_search(query, k=2)

# B. Similarity Search with Scores (Distance)
# Lower score = closer match (more relevant)
results_with_score = vector_store.similarity_search_with_score(query, k=2)

for doc, score in results_with_score:
    print(f"Match found (Score: {score:.4f}): {doc.page_content}")
    print(f"Source: {doc.metadata.get('source')}\n")
```

With **metadata** filtering:

```python
# A. Search with a Metadata Filter
# "Only look inside the 'hr_update_v2.pdf' file"
filtered_results = vector_store.similarity_search(
    query,
    k=2,
    filter={"source": "hr_update_v2.pdf"}
)
```

---
### Returning Object: results_with_score

`List[Tuple[Document, float]]`

```python
[
    # Tuple 1: The Best Match
    (
        Document(
            page_content="DevOps engineers receive a 15% annual bonus.",
            metadata={"source": "salary_2026.pdf", "page": 12}
        ),
        0.1245  # The Score (Distance)
    ),

    # Tuple 2: The Second Best Match
    (
        Document(
            page_content="Senior Backend roles have a 10% bonus structure.",
            metadata={"source": "salary_2026.pdf", "page": 14}
        ),
        0.4582  # The Score (Higher distance = less similar)
    )
]
```

---
### Nearest Neighbours (k=2)

- Neighbours (documents)

**1. How it works visually**

Imagine your database is a 3D map where every chunk of text is a star. Your question is also a star.

- **The Search:** The system looks at the location of your question's star.
- **k=2:** It grabs the **2 closest stars** and ignores the thousands of others.

```python
# Returns ONLY the top 2 matches
results = vector_store.similarity_search("DevOps bonus", k=2)

# Result 1: "DevOps get 15% bonus." (Score: 0.1)
# Result 2: "Senior roles get 10% bonus." (Score: 0.3)
# (Result 3 was ignored because k=2)
```

---

- **Distance:** close to 0 => similar.
- **Similarity score:** close to 0 => not similar; `similarity = 1 / (1 + distance)`.
