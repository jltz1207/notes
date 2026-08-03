# Prompt Layer

## Prompt Layer

**RAG Extracts**

```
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
├── embeddings/
│   ├── embedding_factory.py
│   └── providers/
│       ├── openai_embeddings.py
│       └── local_embeddings.py
└── output_parsers/
    ├── citation_parser.py
    └── structured_parser.py
```

## Explanation

### condense\_questoin\_prompt

- acts as an input re-writer  
- clean up human conversational speech before hitting the vector db

**Example Input:**

- chat\_history: "User: I am working on the HRMIS2 project."  
- question: "How do I deploy it?"  
* Prompt Output (Standalone Question):   
  "What are the deployment steps for the HRMIS2 system?"

```python
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

CONDENSE_QUESTION_SYSTEM = """Given a chat history and the latest user question \
which might reference context in the chat history, formulate a standalone question \
which can be understood without the chat history. Do NOT answer the question, \
just reformulate it if needed and otherwise return it as is."""

condense_prompt = ChatPromptTemplate.from_messages([
    ("system", CONDENSE_QUESTION_SYSTEM),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{question}"),
])
```

---

### qa\_prompt

- standard Knowledge-Grounded Generation promp  
- defines the core persona, tone, and strict boundaries for standard conversation  
- provide searched query src  
- prevent llm use their training src instead (make things up)

```python
from langchain_core.prompts import ChatPromptTemplate

QA_SYSTEM = """You are an expert AI assistant tasked with answering questions using the provided context. \
If you do not know the answer based on the context, say that you do not know. Do not make things up.

Context:
{context}"""

qa_prompt = ChatPromptTemplate.from_messages([
    ("system", QA_SYSTEM),
    ("human", "{question}"),
])
```

### ---

citation\_prompt

- can't just trust a summary blindly—you need to know exactly which document and which section a claim came from so a human can verify it.

```python
from langchain_core.prompts import ChatPromptTemplate

CITATION_SYSTEM = """You are an accurate assistant who answers questions strictly based on the provided documents. \
For every claim you make, you MUST provide the precise source filename or index chunk ID from the context. \
Structure your answer into concrete points with a 'citation' field attached to each item."""

citation_prompt = ChatPromptTemplate.from_messages([
    ("system", CITATION_SYSTEM),
    ("human", "Context:\n{context}\n\nQuestion: {question}"),
])
```
