# Graphs Layer

![][image100]

---

![][image101]

## base.py

- This abstract base class ensures that every specialized graph variant implements a standardized compilation pattern.  
    
- interface

![][image102]

---

## adaptive\_rag.py

- Dynamic Query Routing (Router)

- decides whether to route a user's question directly to a specific Knowledge Base collection, a wider web-search fallback tool, or an immediate response node.

![][image103]

---

## corrective\_rag.py 

Corrective RAG (CRAG) evaluates retrieved documents for relevance. 

- if queried document is irrelevant, rewrite query, and retrieve again

![][image104]

---

## self\_rag.py

Self-RAG adds post-generation grading. It parses the generated answer against both the source documents (to flag hallucinations) and the original user prompt (to ensure the question was fully resolved). 

![][image105]

| \[Strategy\] \]adaptive, corrective, self\_rag Your `adaptive`, `corrective`, and `self_rag` modes are architectural design patterns that control the external environment and data flow. How it works: You are building an Agentic Loop *around* a standard LLM (like GPT-4o). Instead of the model doing hidden thinking, your application code physically moves data through pipelines—fetching document chunks, running them through Pydantic validators, rewriting query strings, or spinning up a web search tool. vs deepseek reasoning ![][image106]  |
| :---- |

---

[image100]: ../images/image100.png
[image101]: ../images/image101.png
[image102]: ../images/image102.png
[image103]: ../images/image103.png
[image104]: ../images/image104.png
[image105]: ../images/image105.png
[image106]: ../images/image106.png
