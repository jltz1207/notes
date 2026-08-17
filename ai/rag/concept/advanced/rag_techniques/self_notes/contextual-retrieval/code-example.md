# Code

```python
import os
import asyncio
from typing import List

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_anthropic import ChatAnthropic
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_community.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever

# 1. Setup Models & Environment
os.environ["ANTHROPIC_API_KEY"] = "your-anthropic-api-key-here"

# Fast LLM for ingestion-time context generation
llm = ChatAnthropic(model="claude-3-haiku-20240307", temperature=0)

# Dense Embeddings
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# Context Injection Prompt
context_prompt = ChatPromptTemplate.from_template(
    """<document>
{document_text}
</document>

Here is a chunk from the document:
<chunk>
{chunk_text}
</chunk>

Provide a short 1-2 sentence context to situate this chunk within the overall document for search indexing. Respond ONLY with the context."""
)

# 2. Contextual Ingestion Pipeline
async def generate_contextual_documents(full_doc_text: str, raw_chunks: List[str]) -> List[Document]:
    """Generates context for each chunk in parallel and creates LangChain Document objects."""

    # Create batch inputs for parallel LLM invocation
    batch_inputs = [
        {"document_text": full_doc_text, "chunk_text": chunk}
        for chunk in raw_chunks
    ]

    # Use LangChain LCEL chain
    chain = context_prompt | llm

    print("--- Generating Contexts concurrently via LangChain ---")
    responses = await chain.abatch(batch_inputs)

    langchain_docs = []
    for chunk, response in zip(raw_chunks, responses):
        context_str = response.content.strip()

        # Combine Context + Chunk as the main page_content
        contextualized_content = f"[Context: {context_str}]\n{chunk}"

        # Preserve original chunk in metadata if needed
        doc = Document(
            page_content=contextualized_content,
            metadata={"raw_chunk": chunk}
        )
        langchain_docs.append(doc)

    return langchain_docs

# 3. Main Pipeline Run
async def main():
    sample_doc = """
    ACME Corp FY2025 Financial Performance Report.
    The Cloud Infrastructure division recorded stellar performance this year.
    Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.
    The primary driver behind this growth was the enterprise adoption of the Kubernetes AutoScaler tool.
    """

    raw_chunks = [
        "Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.",
        "The primary driver behind this growth was the enterprise adoption of the Kubernetes AutoScaler tool."
    ]

    # Step A: Transform Chunks -> Contextual Documents
    docs = await generate_contextual_documents(sample_doc, raw_chunks)

    # Step B: Create Dense Vector Retriever (Chroma)
    vectorstore = Chroma.from_documents(docs, embedding=embeddings)
    dense_retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

    # Step C: Create Sparse Lexical Retriever (BM25)
    bm25_retriever = BM25Retriever.from_documents(docs)
    bm25_retriever.k = 2

    # Step D: Combine into a Hybrid Ensemble Retriever (Reciprocal Rank Fusion)
    hybrid_retriever = EnsembleRetriever(
        retrievers=[dense_retriever, bm25_retriever],
        weights=[0.5, 0.5]  # Balanced weight between Vector and BM25
    )

    # Step E: Query
    query = "What are the operating margins for ACME Corp Cloud Infrastructure?"
    results = hybrid_retriever.invoke(query)

    print(f"\n=== HYBRID RETRIEVAL RESULTS FOR: '{query}' ===")
    for idx, result in enumerate(results, 1):
        print(f"\n[Result {idx}]:")
        print(result.page_content)

if __name__ == "__main__":
    asyncio.run(main())
```

---

## Why store `raw_chunk` in Metadata?

Storing `raw_chunk` in the metadata serves as a **pass-through payload**. It gives you total control over what is fed to the final LLM during generation:

### **Option A: Standard Generation (Pass Full Contextualized Text)**

If you return `doc.page_content` to the LLM, the LLM reads:

*"Here is context: [Context: ACME Corp FY2025...] Operating margins for this segment improved..."*

### **Option B: Clean Generation (Pass Un-prepended Text)**

If you want to keep your final prompt extremely clean or save token budget during generation, your retriever queries using the dense vector (calculated from the contextualized string), but extracts `doc.metadata["raw_chunk"]` to feed into the final LLM prompt:

```python
# Query vector DB using contextualized vector search
results = vectorstore.similarity_search("ACME operating margins")

# Extract only the raw chunk to build the prompt for generation
prompt_context = "\n---\n".join([doc.metadata["raw_chunk"] for doc in results])
```
