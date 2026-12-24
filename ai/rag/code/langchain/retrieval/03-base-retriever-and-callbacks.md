---
title: BaseRetriever 與 callbacks
aliases: [BaseRetriever, CallbackManagerForRetrieverRun, custom retriever]
tags: [rag, langchain, retrieval, callbacks]
created: 2026-08-03
related: ["[[01-retriever-interface]]"]
---

# BaseRetriever

自定義retriever允許你根據需求實現自定義的檢索邏輯，通常需要繼承BaseRetriever類並實現必要的方法

```python
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

class SimpleRetriever(BaseRetriever):
    docs: list[Document]
    k: int = 5

    def _get_relevant_documents(self, query: str) -> list[Document]:
        """Return the first k documents from the list of documents"""
        return self.docs[:self.k]

    async def _aget_relevant_documents(self, query: str) -> list[Document]:
        """(Optional) async native implementation."""
        return self.docs[:self.k]
```

- (`_get_relevant_documents`), it acts as an internal method. When you call `.invoke("your query")` on the retriever from your pipeline, LangChain handles background tracking (using the `run_manager`) and automatically calls this function under the hood. 

---
# CallbackManagerForRetrieverRun

## `CallbackManagerForRetrieverRun` 

- it is LangChain's internal hook for **observability, logging, tracing, and telemetry**   
- view it in LangSmith  
- Log the information

```python
def _get_relevant_documents(
    self, query: str, *, run_manager: CallbackManagerForRetrieverRun
) -> List[Document]:

    # 1. You can log custom text or metrics mid-run
    # These will show up directly inside your LangSmith trace timeline
    run_manager.on_text(f"Currently querying knowledge base: {self.knowledge_base}")

    client = ChromaClient.get_client()
    # ... rest of your database retrieval code ...

    return documents
```

---
## Visualization in LCEL

```text
Your LCEL Pipeline
      |
      ▼  (Automatically spawns)
 'run_manager' → Triggers "on_retriever_start"
      |
      ▼  (Executes your code)
 _get_relevant_documents()
      |
      ▼  (Returns list of Documents)
 'run_manager' → Triggers "on_retriever_end" (Logs your chunks)
```
