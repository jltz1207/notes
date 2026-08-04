# Agentic routing

Using an LLM at runtime to decide which RAG strategy to use is a popular pattern called **Agentic Routing** (or Semantic Router / Intent Classification).

It works well for complex systems, but offloading this decision to an LLM introduces specific tradeoffs that you need to design around.

| Advantage | Disadvantage |
| :---- | :---- |
| **High Flexibility:** Handles ambiguous, natural-language queries that rigid regex/rules miss. | **Added Latency:** Adds an extra LLM call (100ms–500ms+) *before* retrieval even starts. |
| **Context Awareness:** Can consider chat history to judge if retrieval is actually needed. | **Cost & Overhead:** Consumes tokens for every single request, even simple ones. |
| **Adaptability:** Easy to add new routing rules via prompt updates without writing new code. | **Nondeterminism:** Small risk of the model picking the wrong path or returning invalid output formats. |

### **Best Practices to Make It Work**

If you choose this route, follow these design patterns to minimize latency and keep execution reliable:

#### **1\. Use Lightweight, Fast Models**

Do **not** use your primary high-capability model (e.g., GPT-4o, Claude Sonnet) just for routing. Use a smaller, ultra-fast model (e.g., GPT-4o-mini, Claude Haiku, or a small local model like Llama-3-8B / Qwen-2.5-7B) dedicated solely to classification.

#### **2\. Enforce Structured Outputs**

Force the routing LLM to return strict JSON or structured schema (e.g., via Pydantic or Function/Tool Calling). This prevents parsing errors in your code.

```python
from pydantic import BaseModel
from typing import Literal

class RAGStrategyDecision(BaseModel):
    strategy: Literal["DIRECT_LLM", "SPARSE_ONLY", "HYBRID_SEARCH", "FULL_PIPELINE"]
    reasoning: str
```

#### **3\. Keep the Prompt Specialized**

Keep the system prompt tightly focused on classification rules:

> **System Prompt Example:**

> You are a query router. Categorize the user's input into one of these strategies:

> * `DIRECT_LLM`: Greetings, meta-questions, or general knowledge requiring no internal docs.  
> * `SPARSE_ONLY`: Exact IDs, error codes, specific source file names, or precise key-value lookups.  
> * `HYBRID_SEARCH`: General semantic queries asking for explanations or concept searches.  
> * `FULL_PIPELINE`: Complex, multi-part analytical queries where top-tier precision is required.

#### **4\. Hybrid Approach: Guardrail Rules FIRST, LLM Second**

Don't send *every* query to the routing LLM. Put deterministic, zero-latency code checks first:

```
[ User Query ]
      |
  1. Regex / Rule Check (0ms)
      ├── Matches exact ID pattern? ──> [ Sparse Search ]
      └── Empty / < 2 words? ────────────> [ Direct LLM ]
      |
  2. No rule matched?
      ▼
  3. LLM Router Node (~100ms) ────────> [ Evaluates strategy & dispatches ]
```
