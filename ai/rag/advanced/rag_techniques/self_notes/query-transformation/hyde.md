# callback & try-catch

# HyDE (Hypothetical Document Embeddings)

**HyDE (Hypothetical Document Embeddings)** shifts the problem from **Question-to-Answer matching** to **Answer-to-Answer matching**.

Instead of embedding the user's raw question, it runs the query through an LLM first to **hallucinate/generate a hypothetical ideal answer chunk**, embeds that generated text, and then uses *that vector* to query the database.

- used to find chunks (retrievel)

## ---

## Flow

1. **Query Generation Prompt:** The user inputs a query (e.g., *"Why does PostgreSQL throw duplicate key errors on insert?"*).
2. **LLM Drafts a "Fake" Chunk:** An LLM (like GPT-4o-mini or Claude 3.5 Haiku) is prompted to write a hypothetical response:

   *"PostgreSQL raises a duplicate key value violates unique constraint error when an INSERT statement attempts to insert a record into a column with a UNIQUE constraint or PRIMARY KEY that already holds that value..."*

3. **Embed the Fake Chunk:** The vector embedding model generates an embedding for this **generated text block**, rather than the raw original question.
4. **Vector Database Retrieval:** The vector DB performs a cosine similarity search. Since the hypothetical document looks, sounds, and reads like actual technical documentation, its embedding sits much closer to real database chunks than a short query ever could.

---

## Code

from langchain\_core.prompts import PromptTemplate  
from langchain\_openai import ChatOpenAI, OpenAIEmbeddings

\# 1\. Define prompt to generate hypothetical document  
hyde\_prompt \= PromptTemplate.from\_template(  
    "Write a detailed passage or documentation page that answers this question:\\nQuestion: {query}"  
)

llm \= ChatOpenAI(model\="gpt-4o-mini")  
embeddings \= OpenAIEmbeddings()

def execute\_hyde\_retrieval(user\_query: str, vector\_store):  
    \# Step A: Generate hypothetical answer  
    hypothetical\_doc \= (hyde\_prompt | llm).invoke({"query": user\_query}).content  
     
    \# Step B: Embed the hypothetical answer and search vector DB  
    matching\_chunks \= vector\_store.similarity\_search(  
        query\=hypothetical\_doc,  \# Search using the hallucinated answer text  
        k\=5  
    )  
    return matching\_chunks

## ---

## When to use

| Criteria | Use HyDE | Skip HyDE |
| :---- | :---- | :---- |
| **Query Type** | Short, vague, or multi-step questions where user intent is missing context. | Exact keyword searches, product SKUs, or error codes (e.g., ERR\_404\_AUTH). |
| **Domain** | Complex domain context (legal, financial, deep engineering). | Simple FAQ lookups or exact matches. |
| **Latency Budget** | Async or batch operations where an extra 300–800ms LLM call is fine. | Real-time auto-complete or sub-second search requirements. |
| **Risk** | LLM hallucinating *related concepts* is helpful to expand terms. | LLM hallucinating incorrect facts causes the vector search to drift completely off-topic. |

## Limitation

If a query requires hyper-specific private domain knowledge (like an internal corporate API schema, a proprietary financial model, or confidential notes) that the base LLM was never trained on, asking the model to write a "hypothetical answer" forces a **blind hallucination**. The LLM invents fake details, and embedding those fake details can steer your vector search completely off-course. 
