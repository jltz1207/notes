---
title: Factory pattern 與 singleton pattern
aliases: [factory pattern, singleton pattern]
tags: [python, design-pattern]
created: 2026-08-03
related: ["[[02-when-to-use-singleton]]", "[[01-static-vs-singleton]]"]
---

# factory pattern vs singleton pattern

**Factory pattern** 和 **singleton pattern** 都是 creational design pattern，也就是都在處理物件怎麼建立。但它們解決的問題完全不同，目標也相反。

---
## Factory vs Singleton

| 項目 | Factory pattern | Singleton pattern（集中的存取點） |
| :---- | :---- | :---- |
| **主要目的** | 建立並回傳物件，不讓呼叫端看到建立的邏輯 | 保證一個 class 只有一個 instance，並提供全域的存取點 |
| **Instance 數量** | **多個**。通常每次呼叫都建立新的 instance | **只有一個**。每次呼叫都重用同一個 instance |
| **彈性 / polymorphism** | 高。可以依輸入 / 設定回傳不同的 subclass | 低。每次都回傳同一個 instance |
| **State 管理** | 建立的物件通常各自獨立，有自己的 state | 整個應用程式共用的全域 state |
| **對測試的影響** | 很好測試。容易 mock 建立的 class 或更換 factory | 不容易做 unit test。會引入隱藏的全域 state 和緊密耦合 |

---
## 主要差別

- Factory：可以有多個 instance，每個可以是不同的 subclass（可以改變）
- Singleton：只能有一個 instance

---
## Code

### Factory

- 多個 / 不同的 instance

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
# 使用情境

## Factory pattern 的使用情境

### 1. LLM provider / model routing

* **情境**：在 OpenAI（GPT-4o）、Anthropic（Claude 3.5）和本機 model（Ollama、vLLM）之間切換。
* **為什麼用 factory**：不用在整個 codebase 寫死 `OpenAI()` client。`ModelFactory` 會依使用者等級、目前負載、成本預算或設定，動態建立正確的 LLM provider class。

---
### 2. 多種格式的 document loader 與 chunker

* **情境**：把非結構化資料（PDF、音訊、圖片、CSV、Markdown）解析成標準的 document node，給 RAG 用。
* **為什麼用 factory**：`DocumentLoaderFactory` 接收檔案路徑或 MIME type（`application/pdf`、`audio/mp3`），回傳對應的 parser class（例如 `PyPDFLoader`、`WhisperAudioLoader`、`UnstructuredLoader`），全部符合統一的 `BaseLoader` interface。

---
### 3. Agent tool 與 action 的分派

* **情境**：替 AI agent（LangChain / LangGraph）動態載入 tool（Web Search、Code Interpreter、SQL Executor、Vector Search）。
* **為什麼用 factory**：agent executor 從 LLM 的呼叫收到 tool 名稱（`"call_sql_db"`）。`ToolFactory` 建立對應的 tool object，連同它需要的 sandbox credentials 和 schema 驗證。

---
### 4. 建立 hybrid retriever

* **情境**：依 query 的意圖，在 vector search、keyword（BM25）search 或 hybrid re-ranking retriever 之間切換。
* **為什麼用 factory**：query 需要 dense 語意比對，還是精確的 entity / code 搜尋，由 `RetrieverFactory` 建立適合的搜尋策略，呼叫端不用知道 index 的設定。

---
### 5. 抽象化 vector store provider

* **情境**：遷移或支援多種 vector database（例如 Qdrant、Pinecone、ChromaDB、PGVector）。
* **為什麼用 factory**：`VectorStoreFactory` 讀取環境設定，回傳 `BaseVectorStore` 的 instance。更換 vector database 時，核心 RAG pipeline 的 code 完全不用改。

---
## Singleton pattern 的使用情境

### 1. 共用的 vector database connection pool

* **情境**：替高流量的 RAG 搜尋維持 database connection pool。
* **為什麼用 singleton**：每個使用者 request 都開關 vector DB 的網路連線（例如 Pinecone / Qdrant 的 client），latency 會很高。Singleton 維持一個可重用的 connection pool，讓所有 API worker thread 共用。

---
### 2. 本機的 embedding 與 cross-encoder reranker model

* **情境**：在 CPU / GPU 上執行本機的 embedding model（例如 `bge-m3`、`all-MiniLM-L6-v2`）或 re-ranker。
* **為什麼用 singleton**：把 BERT / Transformer 的權重檔載入 GPU / RAM，需要好幾秒和好幾 GB 的記憶體。Singleton 確保啟動時只載入**一次**，之後所有 API 呼叫共用。

---
### 3. 集中的 rate limiter 與 token bucket

* **情境**：對並行的 async request 套用全域的 rate limit（例如 OpenAI 每分鐘最多 10,000 tokens）。
* **為什麼用 singleton**：多個 agent workflow 平行執行時，由一個共用的 `TokenBucketRateLimiter` 追蹤所有 worker 的剩餘額度，避免 API 回傳 `429 Too Many Requests`。

---
### 4. 全域設定與 feature flag 管理

* **情境**：管理 system prompt、prompt template 版本、guardrail 規則和 API key。
* **為什麼用 singleton**：集中的 `SystemConfig` class 把 system prompt 和環境參數載入記憶體一次。更新 prompt template 或切換 feature flag 時，整個應用程式一致反映。

---
### 5. Guardrail 與 memory cache（例如 semantic cache）

* **情境**：檢查 prompt 是否安全（NeMo Guardrails / Llama Guard），或對重複的 query 回傳 cache 裡的 LLM 回應。
* **為什麼用 singleton**：Guardrail 和 semantic cache 需要單一的 source of truth，才能管理 cache 的 embedding，並維持整個 runtime 的 request telemetry。
