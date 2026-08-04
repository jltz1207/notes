# Code

## Code

import os  
import asyncio  
from typing import List

from langchain\_core.documents import Document  
from langchain\_core.prompts import ChatPromptTemplate  
from langchain\_anthropic import ChatAnthropic  
from langchain\_huggingface import HuggingFaceEmbeddings  
from langchain\_chroma import Chroma  
from langchain\_community.retrievers import BM25Retriever  
from langchain.retrievers import EnsembleRetriever

\# 1\. Setup Models & Environment  
os.environ\["ANTHROPIC\_API\_KEY"\] \= "your-anthropic-api-key-here"

\# Fast LLM for ingestion-time context generation  
llm \= ChatAnthropic(model\="claude-3-haiku-20240307", temperature\=0)

\# Dense Embeddings  
embeddings \= HuggingFaceEmbeddings(model\_name\="all-MiniLM-L6-v2")

\# Context Injection Prompt  
context\_prompt \= ChatPromptTemplate.from\_template(  
    """\<document\>  
{document\_text}  
\</document\>

Here is a chunk from the document:  
\<chunk\>  
{chunk\_text}  
\</chunk\>

Provide a short 1-2 sentence context to situate this chunk within the overall document for search indexing. Respond ONLY with the context."""  
)

\# 2\. Contextual Ingestion Pipeline  
async def generate\_contextual\_documents(full\_doc\_text: str, raw\_chunks: List\[str\]) \-\> List\[Document\]:  
    """Generates context for each chunk in parallel and creates LangChain Document objects."""  
     
    \# Create batch inputs for parallel LLM invocation  
    batch\_inputs \= \[  
        {"document\_text": full\_doc\_text, "chunk\_text": chunk}  
        for chunk in raw\_chunks  
    \]  
     
    \# Use LangChain LCEL chain  
    chain \= context\_prompt | llm  
     
    print("--- Generating Contexts concurrently via LangChain \---")  
    responses \= await chain.abatch(batch\_inputs)  
     
    langchain\_docs \= \[\]  
    for chunk, response in zip(raw\_chunks, responses):  
        context\_str \= response.content.strip()  
         
        \# Combine Context \+ Chunk as the main page\_content  
        contextualized\_content \= f"\[Context: {context\_str}\]\\n{chunk}"  
         
        \# Preserve original chunk in metadata if needed  
        doc \= Document(  
            page\_content\=contextualized\_content,  
            metadata\={"raw\_chunk": chunk}  
        )  
        langchain\_docs.append(doc)  
         
    return langchain\_docs

\# 3\. Main Pipeline Run  
async def main():  
    sample\_doc \= """  
    ACME Corp FY2025 Financial Performance Report.  
    The Cloud Infrastructure division recorded stellar performance this year.  
    Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.  
    The primary driver behind this growth was the enterprise adoption of the Kubernetes AutoScaler tool.  
    """

    raw\_chunks \= \[  
        "Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.",  
        "The primary driver behind this growth was the enterprise adoption of the Kubernetes AutoScaler tool."  
    \]

    \# Step A: Transform Chunks \-\> Contextual Documents  
    docs \= await generate\_contextual\_documents(sample\_doc, raw\_chunks)  
     
    \# Step B: Create Dense Vector Retriever (Chroma)  
    vectorstore \= Chroma.from\_documents(docs, embedding\=embeddings)  
    dense\_retriever \= vectorstore.as\_retriever(search\_kwargs\={"k": 2})

    \# Step C: Create Sparse Lexical Retriever (BM25)  
    bm25\_retriever \= BM25Retriever.from\_documents(docs)  
    bm25\_retriever.k \= 2

    \# Step D: Combine into a Hybrid Ensemble Retriever (Reciprocal Rank Fusion)  
    hybrid\_retriever \= EnsembleRetriever(  
        retrievers\=\[dense\_retriever, bm25\_retriever\],  
        weights\=\[0.5, 0.5\]  \# Balanced weight between Vector and BM25  
    )

    \# Step E: Query  
    query \= "What are the operating margins for ACME Corp Cloud Infrastructure?"  
    results \= hybrid\_retriever.invoke(query)

    print(f"\\n\=== HYBRID RETRIEVAL RESULTS FOR: '{query}' \===")  
    for idx, result in enumerate(results, 1):  
        print(f"\\n\[Result {idx}\]:")  
        print(result.page\_content)

if \_\_name\_\_ \== "\_\_main\_\_":  
    asyncio.run(main())

\- \- \- \- \- \- \- \- \- \- \-

## Why store raw\_chunk in Metadata?

Storing `raw_chunk` in the metadata serves as a **pass-through payload**. It gives you total control over what is fed to the final LLM during generation: 

### **Option A: Standard Generation (Pass Full Contextualized Text)**

If you return `doc.page_content` to the LLM, the LLM reads:

*"Here is context: \[Context: ACME Corp FY2025...\] Operating margins for this segment improved..."*

### **Option B: Clean Generation (Pass Un-prepended Text)**

If you want to keep your final prompt extremely clean or save token budget during generation, your retriever queries using the dense vector (calculated from the contextualized string), but extracts `doc.metadata["raw_chunk"]` to feed into the final LLM prompt:

```python
# Query vector DB using contextualized vector search
results = vectorstore.similarity_search("ACME operating margins")

# Extract only the raw chunk to build the prompt for generation
prompt_context = "\n---\n".join([doc.metadata["raw_chunk"] for doc in results])
```
