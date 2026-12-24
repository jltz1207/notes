---
title: Chains Layer
aliases: [chains layer, RAG chain]
tags: [rag, langchain, architecture]
created: 2026-08-03
related: ["[[04-embeddings-layer]]"]
---

# Chains Layer

```text
rag/                                    # LangChain LCEL pipeline
├── pipeline.py                         # composed LCEL chain (the "|" pipeline)
├── retriever.py                        # wraps ChromaDB as a LangChain retriever
├── prompts/
│   ├── system_prompt.py
│   ├── condense_question_prompt.py
│   ├── qa_prompt.py
│   └── citation_prompt.py
├── chains/                             # <-- this layer
│   ├── condense_chain.py               # rewrites follow-up Qs using history
│   ├── retrieval_chain.py
│   ├── citation_chain.py               # attaches source citations
│   └── summarization_chain.py
├── loaders/
│   ├── pdf_loader.py
│   ├── docx_loader.py
│   ├── html_loader.py
│   ├── csv_loader.py
│   └── url_loader.py
├── splitters/
│   ├── recursive_splitter.py
│   └── semantic_splitter.py
├── embeddings/
│   ├── embedding_factory.py
│   └── providers/
│       ├── openai_embeddings.py
│       └── local_embeddings.py
└── output_parsers/
    ├── citation_parser.py
    └── structured_parser.py
```

---

rag/chains/condense\_chain.py

```python
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableSerializable
from rag.prompts.condense_question_prompt import CONDENSE_QUESTION_PROMPT

def create_condense_chain(llm) -> RunnableSerializable:
    # Uses the defined condense prompt
    return CONDENSE_QUESTION_PROMPT | llm | StrOutputParser()
```

rag/chains/retrieval\_chain.py

```python
from langchain_core.runnables import RunnableSerializable
from rag.retriever import ChromaKnowledgeBaseRetriever

def format_docs(docs) -> str:
    formatted = []
    for doc in docs:
        chunk_id = doc.metadata.get("chunk_id", "Unknown")
        formatted.append(f"[ID: {chunk_id}]\nContent: {doc.page_content}")
    return "\n\n".join(formatted)

def create_retrieval_chain(knowledge_base_id: str) -> RunnableSerializable:
    retriever = ChromaKnowledgeBaseRetriever(knowledge_base_id=knowledge_base_id)
    return {
        "context_str": retriever | format_docs,
        "raw_docs": retriever
    }
```

rag/chains/citation\_chain.py

```python
from langchain_core.runnables import RunnableSerializable
from rag.prompts.citation_prompt import CITATION_PROMPT
from rag.output_parsers.citation_parser import CitationParser

def create_citation_chain(llm) -> RunnableSerializable:
    parser = CitationParser()

    # Partial out formatting properties into the defined prompt contract
    bound_prompt = CITATION_PROMPT.partial(
        format_instructions=parser.get_format_instructions()
    )

    return bound_prompt | llm | parser
```
