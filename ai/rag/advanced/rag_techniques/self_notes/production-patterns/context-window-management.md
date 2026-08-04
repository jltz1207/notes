# Handle exceed of context window

Upstream: 產業的最前端   
midstream 連接上游與下游的橋樑   
downstream: 產業的最末端 

## Upstream Strategy: Chunking & Retrieval

## **1\. Upstream Strategy: Chunking & Retrieval**

The easiest way to control context window size is to control how much retrieved data enters the prompt.

* **Fixed Token Budgets for Retrieval:** Instead of fetching a fixed number of documents ($k=10$), retrieve based on a **strict token budget** (e.g., allow a maximum of 3,000 tokens for context). Keep pulling relevant chunks until the budget is filled.  
* **Optimal Chunk Sizes:** Avoid overly large chunk sizes. Chunks sized between 250–500 tokens generally offer a sweet spot between retaining semantic context and preserving prompt space.  
* **Semantic Compression / Summarization:**  
  * **Contextual Compression:** Use a smaller, faster model (or utility like LLMLingua) to remove redundant words and irrelevant sentences from retrieved chunks before appending them to the prompt.  
  * **Map-Reduce / Refine Patterns:** If you must summarize long documents, aggregate them iteratively or in parallel batches rather than dumping raw content into a single prompt.

## **2\. Midstream Strategy: Dynamic Prompt Assembly**

Calculate and manage prompt tokens **dynamically** at runtime.

### **Token Allocation Budget**

Divide your total maximum context window into distinct budgets:

| Component | Example Allocation (e.g., 8k window) | Notes |
| :---- | :---- | :---- |
| **System Instruction** | \~500 tokens | Fixed baseline rules |
| **Chat History** | \~1,500 tokens | Variable; needs rolling window truncation |
| **Retrieved Context (RAG)** | \~4,000 tokens | Dynamic ceiling based on history/input |
| **User Query** | \~500 tokens | Input prompt |
| **Output Buffer (Max Tokens)** | \~1,500 tokens | *Crucial*: Reserved space for model generation |

> ⚠️ **Key Rule:** Always reserve enough room for max\_tokens (the output generation length). If Input Tokens \+ Output Tokens \> Context Limit, the model request will fail or truncate abruptly.

### **Truncation & History Management**

* **Sliding Window Chat History:** Prune older turns in the conversation history, retaining only the most recent $N$ turns or fitting history dynamically into its designated token budget.  
* **System Message \+ Recency Bias:** Retain the original system prompt and the latest user query, compressing or dropping middle conversation turns when context fills up.

## **3\. Downstream Strategy: System Architecture**

* **Reranking (Cross-Encoders):** Initial vector searches can return low-relevance chunks that waste token space. Pass the top $K$ results (e.g., $k=20$) through a reranker (like Cohere Rerank or BGE-Rerank) and select only the top 3–5 highest-scoring chunks.  
* **Parent-Child / Hierarchical Retrieval:** Index small chunks (e.g., 100–200 tokens) for fine-grained vector searching, but store references to parent chunks (or summaries) to feed into the prompt only when high semantic relevance is triggered.  
* **Guardrail Token Counting:** Use model-specific tokenizers (e.g., tiktoken for OpenAI, transformers for HuggingFace/Llama) to programmatically check prompt lengths right before API dispatch.

## Code: Token\_Counter (budget)import tiktoken

## 

## def build\_rag\_prompt(system\_prompt, query, chat\_history, chunks, max\_context\=8192, max\_output\=1000):

##     encoder \= tiktoken.get\_encoding("cl100k\_base")

##    

##     \# Calculate available budget for context \+ history

##     sys\_tokens \= len(encoder.encode(system\_prompt))

##     query\_tokens \= len(encoder.encode(query))

##     available\_budget \= max\_context \- max\_output \- sys\_tokens \- query\_tokens \- 100 \# 100 token safety buffer

##    

##     selected\_chunks \= \[\]

##     current\_tokens \= 0

##    

##     \# Pack chunks until budget is reached

##     for chunk in chunks:

##         chunk\_tokens \= len(encoder.encode(chunk))

##         if current\_tokens \+ chunk\_tokens \<= available\_budget:

##             selected\_chunks.append(chunk)

##             current\_tokens \+= chunk\_tokens

##         else:

##             break  \# Stop adding context

##            

##     context\_str \= "\\n\\n".join(selected\_chunks)

##     return f"{system\_prompt}\\n\\nContext:\\n{context\_str}\\n\\nQuery: {query}"

## 
