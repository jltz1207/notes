# chromadb vs. langchain-chroma

## Which Should I Use?

If your project revolves around LangChain's ecosystem, use `langchain_chroma`. If you are building your own LLM orchestration logic or want total control over the database, stick to native `chromadb`.

---

## Should I Use Both?

For 90% of use cases (especially local development), you just pass the database settings directly into LangChain, and it manages the connection perfectly.

```python
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

vector_store = Chroma(
    collection_name="my_collection",
    embedding_function=OpenAIEmbeddings(),
    persist_directory="./chroma_db_folder"  # LangChain handles the connection to this file
)
```

---
### The Under-10% Use Case (chromadb for the Connection Separately)

- Use native `chromadb` to create a client first.
- Then pass that client into LangChain.
- This gives you advanced connection management that LangChain's wrapper doesn't expose.

---

## Difference

- ChromaDB is the actual database, while `langchain.chroma` (now officially `langchain_chroma`) is just a bridge or "wrapper" that allows LangChain to talk to that database.

| Feature | Native ChromaDB | LangChain Chroma Wrapper |
| :--- | :--- | :--- |
| **Philosophy** | "I am a database." | "I am a component in an AI pipeline." |
| **Ease of Use** | Lower (requires manual ID/embedding management). | Higher (one-click integration with loaders). |
| **Performance** | Maximum control over settings. | Slight overhead due to abstraction layers. |
| **Flexibility** | Limited to Chroma-specific features. | High (works with all LangChain retrievers). |
| **Level 3 Compatibility** | You'd have to code the Parent/Child logic manually. | Works natively with `ParentDocumentRetriever`. |

---
### chromadb

- Database structure (**Tenant → Database → Collection**).

When you talk about "ChromaDB" on its own, you are referring to the **Vector Database software**.

- **Role:** It is the "vault" where the data actually lives. It manages the storage of vectors on your hard drive, the HNSW indexing (the math that makes search fast), and the metadata.
- **API:** It has its own native Python client (`import chromadb`). If you use this, you have to manually handle things like IDs, embeddings, and querying.
- **Control:** It gives you the "raw power" to manage collections and system settings directly.

---
### langchain-chroma (The LangChain Wrapper)

```python
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

vector_store = Chroma(
    collection_name="my_isolated_collection",
    embedding_function=OpenAIEmbeddings(),
    persist_directory="./my_local_vector_db",
    tenant="acme_corp_tenant",       # <-- Explicit Tenant
    database="production_database"   # <-- Explicit Database
)
```

When you use Chroma inside LangChain, you are using a **high-level wrapper** (an abstraction layer).

- **Role:** It is the "translator" that makes Chroma work with the rest of the LangChain ecosystem.
- **Convenience:** It automates the boring stuff. For example, if you give LangChain a list of PDF pages, it handles the ID generation and the embedding calls automatically behind the scenes.
- **Interoperability:** Because it uses the LangChain standard interface, you can swap Chroma for another database (like Pinecone or FAISS) by changing just one line of code.

---

## When to Use Each

### Use chromadb

**You aren't using LangChain:** If you are building an LLM app using raw OpenAI/Anthropic API calls, or tools like LlamaIndex or DSPy, you don't need LangChain's wrapper.

**Advanced database management:** If you need to manage the database itself — like checking cluster heartbeats, resetting the database, or managing tenant/database namespaces.

**Granular performance control:** If you want total control over your embedding functions, distance metrics, and raw metadata filtering without LangChain altering the schema.

**Lightweight applications:** If you want to keep your application's dependencies minimal. Installing LangChain brings along a massive ecosystem of packages; `chromadb` is much lighter.

---
### Use langchain_chroma

**You are building a RAG pipeline with LangChain:** If you are using LangChain's `Document` loaders, text splitters, and chains, using their Chroma wrapper is a no-brainer. It seamlessly accepts LangChain `Document` objects.

**Swappable vector databases:** LangChain uses a standardized `VectorStore` interface. If you use `langchain_chroma` today, you can switch your entire codebase to Pinecone, Weaviate, or FAISS tomorrow by changing just *one line of code*.

**Using LangChain retrievers:** If you want to use advanced retrieval techniques out of the box (like Self-Querying, Multi-Query Retrievers, or Contextual Compression), LangChain expects a LangChain `VectorStore` object.
