# factory pattern vs singleton pattern

Both the **Factory Pattern** and the **Singleton Pattern** are creational design patterns—meaning they both deal with how objects are created—but they solve completely different problems and have opposite goals. 

---
## Factory vs Singleton

| Feature | Factory Pattern | Singleton Pattern (central point of access) |
| :---- | :---- | :---- |
| **Primary Purpose** | To create and return objects without exposing instantiation logic to the client. | To guarantee that a class has only one instance and provide a global point of access to it. |
| **Number of Instances** | **Multiple.** Usually creates a brand-new instance every time it is called. | **Strictly One.** Reuses the exact same instance every time it is called. |
| **Flexibility / Polymorphism** | High. Can return different subclass types depending on inputs/config. | Low. Returns the exact same concrete instance every time. |
| **State Management** | Objects created are typically independent and hold their own local state. | Holds shared/global state across the entire application. |
| **Testing Impact** | Very test-friendly. Easy to mock out created classes or swap factories. | Difficult to unit test. Introduces hidden global state and tight coupling. |

---
## Main Difference

- Factory: can have multiple instances, each returns different subclass types (can change)  
- Singleton: only can have one instance

---

## Code

### Factory

- many/different instances

```python
class LoggerFactory:
    @staticmethod
    def get_logger(target: str):
        if target == "file":
            return FileLogger()    # New FileLogger instance
        elif target == "console":
            return ConsoleLogger() # New ConsoleLogger instance

# Usage: Returns two different, distinct objects
log1 = LoggerFactory.get_logger("file")
log2 = LoggerFactory.get_logger("console")
print(log1 is log2)  # False (Different instances)
```

---
### Singleton Pattern

```python
class DatabaseConnection:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            # Initialize heavy connection pool here...
        return cls._instance

# Usage: Always gets the exact same instance
db1 = DatabaseConnection()
db2 = DatabaseConnection()
print(db1 is db2)  # True (Identical instance in memory)
```

---
# Usecases
## Factory Pattern Use Cases
### 1. LLM Provider / Model Routing

* **Scenario:** Switching seamlessly between OpenAI (GPT-4o), Anthropic (Claude 3.5), and local models (Ollama, vLLM).
* **Why Factory:** Instead of hardcoding `OpenAI()` clients throughout your codebase, a `ModelFactory` dynamically instantiates the correct LLM provider class based on user tier, dynamic load, cost budget, or config flags.

---
### 2. Multi-Modal Document Loaders & Chunkers

* **Scenario:** Parsing unstructured data (PDFs, Audio, Images, CSVs, Markdown) into standard document nodes for RAG.
* **Why Factory:** A `DocumentLoaderFactory` takes a file path or MIME type (`application/pdf`, `audio/mp3`) and returns the appropriate parser class (e.g., `PyPDFLoader`, `WhisperAudioLoader`, or `UnstructuredLoader`) conforming to a unified `BaseLoader` interface.

---
### 3. Agent Tool & Action Dispatcher

* **Scenario:** Dynamically loading tools (Web Search, Code Interpreter, SQL Executor, Vector Search) for AI agents (LangChain / LangGraph).
* **Why Factory:** An agent executor receives a tool name from an LLM call (`"call_sql_db"`). The `ToolFactory` instantiates the corresponding tool object along with its required sandboxed credentials and schema validations.

---
### 4. Hybrid Retriever Creation

* **Scenario:** Switching between Vector Search, Keyword (BM25) Search, or Hybrid Re-ranking retrievers based on query intent.
* **Why Factory:** Depending on whether a user query requires dense semantic matching or exact entity/code search, a `RetrieverFactory` constructs the appropriate search strategy without exposing index configurations to the caller.

---
### 5. Vector Store Provider Abstraction

* **Scenario:** Migrating or supporting multiple vector databases (e.g., Qdrant, Pinecone, ChromaDB, PGVector).
* **Why Factory:** A `VectorStoreFactory` reads environment configurations and returns an instance of `BaseVectorStore`, ensuring that switching vector databases requires zero code changes in your core RAG pipelines.
Why Factory: A VectorStoreFactory reads environment configurations and returns an instance of BaseVectorStore, ensuring that switching vector databases requires zero code changes in your core RAG pipelines.

---
## Singleton Pattern Use Cases
### 1. Shared Vector Database Connection Pool

* **Scenario:** Maintaining database connection pools for high-throughput RAG search requests.
* **Why Singleton:** Opening and closing vector DB network connections (e.g., Pinecone/Qdrant connection clients) on every user request causes huge latency overheads. A Singleton maintains a single, reusable connection pool across all API worker threads.

---
### 2. Local Embedding & Cross-Encoder Reranker Models

* **Scenario:** Running local embedding models (e.g., `bge-m3`, `all-MiniLM-L6-v2`) or Re-rankers on CPU/GPU.
* **Why Singleton:** Loading a BERT/Transformer weight file into GPU/RAM memory takes several seconds and gigabytes of memory. A Singleton ensures the model weights are loaded into memory **once** on application startup and reused concurrently across incoming API calls.

---
### 3. Centralized Rate Limiters & Token Buckets

* **Scenario:** Enforcing global rate limits (e.g., max 10,000 Tokens Per Minute on OpenAI) across concurrent async requests.
* **Why Singleton:** If multiple agent workflows run in parallel, a single shared `TokenBucketRateLimiter` tracks remaining quota across all concurrent workers to prevent API `429 Too Many Requests` errors.

---
### 4. Global Configuration & Feature Flag Manager

* **Scenario:** Managing system prompts, prompt template versions, guardrail rules, and API keys.
* **Why Singleton:** A central `SystemConfig` class loads system prompts and environmental parameters into memory once. When prompt templates are updated or dynamic feature flags flip, the entire application reflects the update consistently.

---
### 5. Distributed Guardrails & Memory Caching (e.g., Semantic Cache)

* **Scenario:** Checking prompt safety (NeMo Guardrails / Llama Guard) or serving cached LLM responses for duplicate queries.
* **Why Singleton:** Guardrails and semantic caches need a single point of truth to manage cached vector embeddings and maintain request telemetry across the entire runtime environment.