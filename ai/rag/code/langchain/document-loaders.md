# Document-loader

---
# concept

| Feature | path | bytes |
| :---- | :---- | :---- |
| **Input Type** | str or pathlib.Path | bytes or io.BytesIO |
| **Source** | Disk / File System | RAM / Memory |
| **I/O Overhead** | Requires disk read operations | No disk I/O needed |
| **Memory Usage** | Lower initial RAM footprint (allows streaming) | Loads the entire file payload into RAM |
| **Common Origin** | Local folders, network drives, mounted volumes | Web uploads, API calls, Cloud buckets (S3, GCS) |

Example Document strucuture (metadata)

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

- 1 Document object **:** 1 Page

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

## Schema of Document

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

## Returned object

```python
# text_loader.load() returns:
[
    Document(
        page_content="...all 10,000 words of your text file are combined here as one...",
        metadata={"source": "./notes.txt"}
    )
]  # len() is exactly 1
```

- the len(documents) is always  1  
- only one Document exist

---
# md

```python
from langchain_community.document_loaders import UnstructuredMarkdownLoader

loader = UnstructuredMarkdownLoader("./project_spec.md")
docs = loader.load()  # Returns a list[Document] containing 1 Document object
```
