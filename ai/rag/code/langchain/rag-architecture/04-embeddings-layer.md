---
title: Embeddings Layer
aliases: [embeddings layer, embedding factory]
tags: [rag, langchain, architecture, embedding]
created: 2026-08-03
related: ["[[07-chains-layer]]", "[[02-loader-layer]]"]
---

# Embeddings Layer

## Embeddings Layer

```text
rag/                                    # LangChain LCEL pipeline
├── pipeline.py                         # composed LCEL chain (the "|" pipeline)
├── retriever.py                        # wraps ChromaDB as a LangChain retriever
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
├── embeddings/                         # <-- this layer
│   ├── embedding_factory.py
│   └── providers/
│       ├── openai_embeddings.py
│       └── local_embeddings.py
└── output_parsers/
    ├── citation_parser.py
    └── structured_parser.py
```

- embedding factory \=\> class with static method  
- providers could be bypass, langchain has do these already (unless local embeddings)

```python
class EmbeddingFactory:
    @staticmethod
    def get_embedding_provider(provider_type: str, config: Dict[str, Any] = None) -> BaseEmbeddings:
        """
        Factory method to return an instantiated embedding provider.

        :param provider_type: 'openai' or 'local'
        :param config: Dictionary of keyword arguments to pass to the provider constructor
        """
        config = config or {}
        provider_type = provider_type.lower()

        if provider_type == "openai":
            return OpenAIEmbeddings(**config)
        elif provider_type == "local":
            return LocalEmbeddings(**config)
        else:
            raise ValueError(f"Unknown embedding provider type: '{provider_type}'. Supported: 'openai', 'local'")
```
