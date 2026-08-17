# ChromaDB Code — Basic Operations

## Initialization and Collection Management (Local)

What `PersistentClient(path="./chroma")` actually does:

- **Creates a local directory:** ChromaDB checks if the directory `./chroma` exists. If it does not, it creates it.
- **Initializes the database files:** Inside that directory, Chroma initializes its storage engine. It creates a local **SQLite** database to handle metadata (collections, documents, IDs, and structure) and sets up the storage files for the vector index (using `hnswlib` for Approximate Nearest Neighbor search).
- **Loads existing data:** If the directory already contains a previously saved Chroma database, it boots up and restores your collections and embeddings seamlessly from where you left off.

**Does it set up a connection pool?**

No, it does not set up a connection pool. Because `PersistentClient` is an **embedded** database (running in-process within your application, much like SQLite or DuckDB), there is no separate database server to manage network connections with.

Instead of a connection pool, it behaves like this:

- **Single process control:** The client opens direct file handles to the local SQLite database and vector index files.
- **Threading, not pooling:** ChromaDB is thread-safe. If multiple threads in your application use the same `PersistentClient` instance, they share the underlying file connections. Python's SQLite driver handles internal locking to ensure data safety.

| Mode | Command | Best For |
| :--- | :--- | :--- |
| **Ephemeral (in-memory)** | `client = chromadb.Client()` | Quick tests. Data is **wiped** when the script stops. |
| **Persistent (local disk)** | `client = chromadb.PersistentClient(path="./db")` | Building your app. Data is **saved** to a folder on your laptop. |

```python
import chromadb

# 1. Initialize the local database folder
# Chroma will create the "./chroma_data" folder if it doesn't exist
client = chromadb.PersistentClient(path="./chroma_data")

# 2. Create or Get a Collection
# 'get_or_create_collection' is the safest production method
collection = client.get_or_create_collection(
    name="product_knowledge_base",
    metadata={"hnsw:space": "cosine"}  # Define the math at creation
)

# 3. Utility: List all collections
print(client.list_collections())
```

---

## Add/Update Data to Collection

- **.upsert():** The "smart" operation. It checks if the ID exists; if it does, it updates. If not, it creates a new entry. Use this for syncing data.
- `collection` is a **collection object**.

```python
collection.upsert(
    ids=["id_001"],
    documents=["iPhone 15 Pro uses Aerospace-grade titanium."],
    metadatas=[{"category": "mobile", "verified": True}]
)
```

```python
# Define text documents
documents = [
    {"id": "doc1", "text": "Hello, world!"},
    {"id": "doc2", "text": "How are you today?"},
    {"id": "doc3", "text": "Goodbye, see you later!"},
]

for doc in documents:
    collection.upsert(ids=doc["id"], documents=[doc["text"]])
```

---

## Query

```python
results = collection.query(
    query_texts=["How do rockets work?"],
    n_results=5,
    where={"source": "nasa_handbook"}  # Only search within this source
)
```

**Explanation**

For `collection.query(...)`, you must provide either:

- `query_texts=[...]` or
- `query_embeddings=[...]`

Without one of those, it isn't a real query.

Everything else is optional, such as:

- `n_results` (defaults if omitted)
- `where`
- `where_document`
- `include`

`query_texts` or `query_embeddings`

- What you are searching for.
- If you pass `query_texts`, Chroma uses your `embedding_function` to convert text to vectors.

`n_results`

- How many nearest matches to return.

`where`

- Metadata filter (for example only documents with `{"topic": "aws"}`).

`where_document`

- Filter by document text content.

`include`

- Which fields to return (`documents`, `metadatas`, `distances`, etc.).

- To include embeddings (not included by default):

```python
results = chroma_service.collection.query(
    query_texts=["good"],
    n_results=3,
    include=["documents", "metadatas", "distances", "embeddings"]
)
```

**Result**

- Dictionary: `results['documents']`, `results['distances']`, etc.

```python
{
    'ids': [['id_99', 'id_201']],
    'distances': [[0.098, 0.115]],
    'metadatas': [[
        {'year': 2022, 'status': 'published', 'author': 'Dr. Aris'},
        {'year': 2020, 'status': 'published', 'author': 'NASA Team'}
    ]],
    'documents': [[
        "Recent 2022 developments in ion propulsion suggest...",
        "The 2020 Artemis mission guidelines state that..."
    ]],
    # ... other fields ...
}
```

---

Because it utilizes SQLite under the hood for metadata storage, `PersistentClient` is prone to **database locks** (`Timeout` or `Locked` errors) if **multiple concurrent operations** (especially writes or parallel async tasks) try to mutate the database at the same exact time.

If you plan to run a high-concurrency production system, you should drop `PersistentClient` and switch to Chroma's **Client-Server mode** using `chromadb.HttpClient()`, which connects to a standalone Docker container or server instance capable of robustly handling multi-client traffic.
