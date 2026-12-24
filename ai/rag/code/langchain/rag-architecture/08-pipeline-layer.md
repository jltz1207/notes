---
title: Pipeline Layer
aliases: [pipeline layer, RAG pipeline]
tags: [rag, langchain, architecture]
created: 2026-08-03
related: ["[[02-loader-layer]]", "[[01-project-overview]]"]
---

# Pipeline Layer

```python
def create_rag_pipeline(knowledge_base_id: str, model_name: str = "gpt-4o") -> RunnableSerializable:
    """
    Assembles the multi-step Conversational RAG pipeline via LCEL piping,
    coupling prompts, component sub-chains, and vector retrievers together.
    """
    # 1. Base inference backend engine configuration
    llm = ChatOpenAI(model=model_name, temperature=0)

    # 2. Dynamic generation of encapsulated sub-chains
    condense_chain = create_condense_chain(llm)
    retrieval_chain = create_retrieval_chain(knowledge_base_id)
    citation_chain = create_citation_chain(llm)

    # 3. Operational assembly composition
    # Signature: {"question": str, "chat_history": List}
    pipeline = (
        RunnablePassthrough.assign(
            # Phase 1: Rephrase prompt via History context
            standalone_question=condense_chain
        )
        .assign(
            # Phase 2: Intercept search string and issue vector search
            retrieval_results=lambda x: retrieval_chain.invoke(x["standalone_question"])
        )
        .assign(
            # Unpack payload structures from internal retrieval dict mapper
            context_str=lambda x: x["retrieval_results"]["context_str"],
            raw_docs=lambda x: x["retrieval_results"]["raw_docs"]
        )
        | {
            # Phase 3: Build response with citation parser & preserve raw sources
            "response": citation_chain,
            "source_documents": lambda x: x["raw_docs"]
        }
    )

    return pipeline
```
