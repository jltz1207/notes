# Handling Context Window Limits

Upstream: 產業的最前端
Midstream: 連接上游與下游的橋樑
Downstream: 產業的最末端

## 1. Upstream Strategy: Chunking & Retrieval

The easiest way to control context window size is to control how much retrieved data enters the prompt.

* **Fixed Token Budgets for Retrieval:** Instead of fetching a fixed number of documents ($k=10$), retrieve based on a **strict token budget** (e.g., allow a maximum of 3,000 tokens for context). Keep pulling relevant chunks until the budget is filled.
* **Optimal Chunk Sizes:** Avoid overly large chunk sizes. Chunks sized between 250–500 tokens generally offer a sweet spot between retaining semantic context and preserving prompt space.
* **Semantic Compression / Summarization:**
  * **Contextual Compression:** Use a smaller, faster model (or utility like LLMLingua) to remove redundant words and irrelevant sentences from retrieved chunks before appending them to the prompt.
  * **Map-Reduce / Refine Patterns:** If you must summarize long documents, aggregate them iteratively or in parallel batches rather than dumping raw content into a single prompt.

## 2. Midstream Strategy: Dynamic Prompt Assembly

Calculate and manage prompt tokens **dynamically** at runtime.

### **Token Allocation Budget**

Divide your total maximum context window into distinct budgets:

| Component | Example Allocation (e.g., 8k window) | Notes |
| :---- | :---- | :---- |
| **System Instruction** | ~500 tokens | Fixed baseline rules |
| **Chat History** | ~1,500 tokens | Variable; needs rolling window truncation |
| **Retrieved Context (RAG)** | ~4,000 tokens | Dynamic ceiling based on history/input |
| **User Query** | ~500 tokens | Input prompt |
| **Output Buffer (Max Tokens)** | ~1,500 tokens | *Crucial*: Reserved space for model generation |

> ⚠️ **Key Rule:** Always reserve enough room for `max_tokens` (the output generation length). If Input Tokens + Output Tokens > Context Limit, the model request will fail or truncate abruptly.

### **Truncation & History Management**

* **Sliding Window Chat History:** Prune older turns in the conversation history, retaining only the most recent $N$ turns or fitting history dynamically into its designated token budget.
* **System Message + Recency Bias:** Retain the original system prompt and the latest user query, compressing or dropping middle conversation turns when context fills up.

## 3. Downstream Strategy: System Architecture

* **Reranking (Cross-Encoders):** Initial vector searches can return low-relevance chunks that waste token space. Pass the top $K$ results (e.g., $k=20$) through a reranker (like Cohere Rerank or BGE-Rerank) and select only the top 3–5 highest-scoring chunks.
* **Parent-Child / Hierarchical Retrieval:** Index small chunks (e.g., 100–200 tokens) for fine-grained vector searching, but store references to parent chunks (or summaries) to feed into the prompt only when high semantic relevance is triggered.
* **Guardrail Token Counting:** Use model-specific tokenizers (e.g., tiktoken for OpenAI, transformers for HuggingFace/Llama) to programmatically check prompt lengths right before API dispatch.

## Code: Token Counter (Budget)

```python
import tiktoken

def build_rag_prompt(system_prompt, query, chat_history, chunks, max_context=8192, max_output=1000):
    encoder = tiktoken.get_encoding("cl100k_base")

    # Calculate available budget for context + history
    sys_tokens = len(encoder.encode(system_prompt))
    query_tokens = len(encoder.encode(query))
    available_budget = max_context - max_output - sys_tokens - query_tokens - 100  # 100 token safety buffer

    selected_chunks = []
    current_tokens = 0

    # Pack chunks until budget is reached
    for chunk in chunks:
        chunk_tokens = len(encoder.encode(chunk))
        if current_tokens + chunk_tokens <= available_budget:
            selected_chunks.append(chunk)
            current_tokens += chunk_tokens
        else:
            break  # Stop adding context

    context_str = "\n\n".join(selected_chunks)
    return f"{system_prompt}\n\nContext:\n{context_str}\n\nQuery: {query}"
```
