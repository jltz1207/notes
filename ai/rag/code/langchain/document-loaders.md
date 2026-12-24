---
title: Document Loader
aliases: [document loader, PyPDFLoader, Document]
tags: [rag, langchain, ingestion]
created: 2026-08-03
related: ["[[chat-and-messages]]"]
---

# Document-loader

---
# concept

| 項目 | path | bytes |
| :---- | :---- | :---- |
| **輸入型別** | str 或 pathlib.Path | bytes 或 io.BytesIO |
| **來源** | 磁碟 / 檔案系統 | RAM / 記憶體 |
| **I/O 成本** | 需要讀磁碟 | 不需要磁碟 I/O |
| **記憶體用量** | 初始 RAM 用量較低（可以 streaming） | 整個檔案內容都載入 RAM |
| **常見來源** | 本機資料夾、網路磁碟、掛載的 volume | 網頁上傳、API 呼叫、cloud bucket（S3、GCS） |

Document 結構範例（metadata）：

```python
doc = Document(
    page_content="This is a sample document.",
    metadata={
        "source": "manual_creation.txt",
        "author": "Paulo",
        "length": 30,
        "tags": ["sample", "test"],
        "created_at": "2024-06-01",
    }
)
```

---
# pdf

---
# PDF

## Code

- 1 個 Document object = 1 頁

```python
from langchain_community.document_loaders import (
    TextLoader,
    WebBaseLoader,
    DirectoryLoader,
    PyPDFLoader,
)
```

```python
def pdf_loader(pdf_path: str):
    loader = PyPDFLoader(pdf_path)
    documents = loader.load()

    print(f"Loaded {len(documents)} document(s) from PDF")
    for i, doc in enumerate(documents):
        print(f"Document {i+1} Content Preview: {doc.page_content[:100]}...")
        print(f"Metadata: {doc.metadata}")
```

---
## Document 的 schema

```python
class Document:
    page_content: str
    metadata: dict
```

```json
[
  {
    "page_content": "The deployment target for HRMIS2 system is devapptunn1...",
    "metadata": {
      "source": "/absolute/or/relative/path/to/your/document.pdf",
      "page": 0
    }
  },
  {
    "page_content": "Section 2: Database migration protocols managed by zyswong...",
    "metadata": {
      "source": "/absolute/or/relative/path/to/your/document.pdf",
      "page": 1
    }
  }
]
```

---
# text

---
# Text

```python
# Load the text file using TextLoader
loader = TextLoader(temp_file_path)
documents = loader.load()

print(f"Loaded {len(documents)} document(s)")
print(f"Content preview: {documents[0].page_content[:100]}...")
print(f"Metadata: {documents[0].metadata}")

# Print the loaded documents
# for doc in documents:
#     print("Document Content:")
#     print(doc)
#     print(doc.page_content)
```

---
## 回傳的 object

```python
# text_loader.load() returns:
[
    Document(
        page_content="...all 10,000 words of your text file are combined here as one...",
        metadata={"source": "./notes.txt"}
    )
]  # len() is exactly 1
```

- `len(documents)` 永遠是 1
- 只會有一個 Document

---
# md

```python
from langchain_community.document_loaders import UnstructuredMarkdownLoader

loader = UnstructuredMarkdownLoader("./project_spec.md")
docs = loader.load()  # Returns a list[Document] containing 1 Document object
```
