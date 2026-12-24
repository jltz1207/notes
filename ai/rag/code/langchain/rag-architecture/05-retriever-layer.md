---
title: Retriever Layer
aliases: [retriever layer]
tags: [rag, langchain, architecture, retrieval]
created: 2026-08-03
related: ["[[06-prompt-layer]]", "[[03-splitter-layer]]"]
---

# Retriever Layer

## Retriever Layer

```text
rag/                                    # LangChain LCEL pipeline
├── pipeline.py                         # composed LCEL chain (the "|" pipeline)
├── retriever.py                        # <-- wraps ChromaDB as a LangChain retriever
├── prompts/
│   ├── system_prompt.py
│   ├── condense_question_prompt.py
│   ├── qa_prompt.py
│   └── citation_prompt.py
├── chains/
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

- a custom-defined retriever runnable  
- inherit from BaseRetriever

---

```python
class ChromaKnowledgeBaseRetriever(BaseRetriever):
    """
    A custom LangChain retriever that dynamically queries a ChromaDB collection
    associated with a specific knowledge_base_id.
    """
    knowledge_base_id: str
    search_kwargs: Dict[str, Any] = {"k": 4}

    # Exclude these from Pydantic initialization if they are handled internally
    class Config:
        arbitrary_types_allowed = True

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:
        # 1. Get the unified client and specific collection for this knowledge base
        client = ChromaClient.get_client()
        collection_manager = CollectionManager(client)
        collection = collection_manager.get_collection(self.knowledge_base_id)

        # 2. Generate the embedding for the incoming query
        # (Leverages the EmbeddingFactory we built earlier)
        embedding_provider = EmbeddingFactory.get_embedding_provider("openai")
        query_embedding = embedding_provider.embed_query(query)

        # 3. Query ChromaDB directly via its collection interface
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=self.search_kwargs.get("k", 4),
            include=["documents", "metadatas"]
        )

        # 4. Convert the raw ChromaDB output into LangChain Document objects
        documents = []
        if not results or not results.get("documents"):
            return documents

        # Chroma returns lists of lists; grab the first batch
        batch_docs = results["documents"][0]
        batch_metadatas = results["metadatas"][0]

        for text, metadata in zip(batch_docs, batch_metadatas):
            # Optional: Validate metadata contract using your schema.py
            # validated_meta = VectorMetadataSchema(**metadata)

            documents.append(
                Document(
                    page_content=text,
                    metadata=metadata
                )
            )

        return documents
```
