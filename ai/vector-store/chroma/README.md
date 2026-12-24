# ChromaDB Notes — Index

> Split from a single `vector store (Chroma).md` export into per-topic files. Most of the original screenshots were transcribed into text/code — the two that are genuine diagrams (Tenant → Database → Collection hierarchy, and the Document-object architecture diagram) are kept as image files in [concept/images/](concept/images/) and shown in [concept/01-core-data-modeling.md](concept/01-core-data-modeling.md).

---
## Concept

- [concept/00-overview.md](concept/00-overview.md) — Topic roadmap (core data modeling, querying & filtering, embedding pipelines, production architecture, maintenance & optimization)
- [concept/01-core-data-modeling.md](concept/01-core-data-modeling.md) — Tenant → Database → Collection hierarchy, Vector Store vs. Collection, Document object, ID strategies, `hnsw:space`
- [concept/02-querying-and-filtering.md](concept/02-querying-and-filtering.md) — `where` metadata filtering, operators, permission-filter patterns, `where_document`, distance metrics, querying by vector
- [concept/03-embedding-pipeline.md](concept/03-embedding-pipeline.md) — Embedding functions, swapping OpenAI/local models, dimensionality lock, multimodal (CLIP) pipelines
- [concept/04-production-architecture.md](concept/04-production-architecture.md) — Client-server mode, Dockerizing, distributed model, backup & disaster recovery

---
## Code (native chromadb)

- [code/01-basic-operations.md](code/01-basic-operations.md) — Initialization, collection management, add/update/query, SQLite lock caveat
- [code/02-fastapi-integration.md](code/02-fastapi-integration.md) — Wiring ChromaDB into a FastAPI app: Pydantic models, service layer, API endpoints
- [code/03-pdf-ingestion.md](code/03-pdf-ingestion.md) — Low-level PDF ingestion pipeline: chunking and upsert
- [code/04-multi-tenant-collection-design.md](code/04-multi-tenant-collection-design.md) — NotebookLM-style partition-strategy case study, plus a full `schema.py` / `collection_manager.py` / `indexer.py` implementation

---
## langchain-chroma

- [langchain-chroma/01-overview.md](langchain-chroma/01-overview.md) — Why pair chromadb with LangChain, basic code pattern, vector DB vs. vector store relationship
- [langchain-chroma/02-basic-operations.md](langchain-chroma/02-basic-operations.md) — Init, add, delete, advanced search (with score, k-NN), distance vs. similarity
- [langchain-chroma/03-get-documents.md](langchain-chroma/03-get-documents.md) — Getting all documents: why `VectorStore` has no `get_all()`, and how to reach the underlying client

---
## Comparison

- [chromadb-vs-langchain-chroma.md](chromadb-vs-langchain-chroma.md) — Which to use, whether to use both, and the practical differences between the two
