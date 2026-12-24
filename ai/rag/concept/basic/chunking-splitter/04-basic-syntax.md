---
title: Text splitter 基本語法
aliases: [text splitter syntax, split_documents]
tags: [rag, chunking, langchain]
created: 2026-08-03
related: ["[[03-chunk-size-selection]]"]
---

# Basic Syntax

---
# returning object

## Append chunks to vector store

- Example: Recursive

```python
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader

# 1. Connect to the EXISTING store
embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")
vector_store = Chroma(
    persist_directory="./chroma_db",
    embedding_function=embeddings,
    collection_name="salary_knowledge_base"  # Must match your original name
)

# 2. Prepare the NEW data
loader = PyPDFLoader("new_bonus_update_2026.pdf")
new_raw_docs = loader.load()

text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
new_chunks = text_splitter.split_documents(new_raw_docs)

# 3. THE KEY OPERATION: add_documents
# This appends to the existing collection without deleting old data.
vector_store.add_documents(documents=new_chunks)

print(f"Successfully added {len(new_chunks)} new chunks to the vault.")
```

---
## Splitter returned object (Document)

- **Input: List of Document object**  
- **Output: List of Document** object (split in chunks)

```python
[
    Document(
        page_content="...specific text from the PDF...",
        metadata={"source": "policy.pdf", "page": 1}
    ),
    Document(
        page_content="...the next section of text...",
        metadata={"source": "policy.pdf", "page": 1}
    )
]
```

---
# chunk\_size

---
### chunk\_size: 

- exact character size  
- len(doc.page\_content)





