---
title: Prompt Layer
aliases: [prompt layer]
tags: [rag, langchain, architecture, prompt]
created: 2026-08-03
related: ["[[01-project-overview]]", "[[05-retriever-layer]]"]
---

# Prompt Layer

## Prompt Layer

**RAG 部分節錄**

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
## 說明

### condense_question_prompt

- 作用是改寫輸入
- 查 vector db 之前，先把口語化的對話整理乾淨

**輸入範例：**

- chat_history："User: I am working on the HRMIS2 project."
- question："How do I deploy it?"
- Prompt 輸出（standalone question）："What are the deployment steps for the HRMIS2 system?"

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
### qa_prompt

- 標準的 knowledge-grounded generation prompt
- 定義一般對話的核心 persona、語氣和嚴格的界線
- 提供搜尋到的來源
- 避免 LLM 改用自己的訓練資料（自行編造）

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

---

citation_prompt

- 不能盲目相信一段摘要：要知道每個說法出自哪份文件、哪一節，人才能去核對。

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
