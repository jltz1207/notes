# ChromaDB — Topics

Roadmap for the topics covered in this note set, in the order that builds ChromaDB knowledge progressively.

---
## 1. Core Data Modeling

Before writing more code, you need to understand how Chroma organizes data beyond simple strings.

- **Collections & Databases:** Learn the hierarchy. Chroma supports multiple databases within a single instance, and multiple collections within each database.
- **Documents vs. Embeddings:** Understand the distinction between storing the raw text (which is returned to the LLM) and the vector representation (used for the search).
- **The "ID" Strategy:** Learn how to manage unique IDs. In production, these are often linked to your primary SQL database IDs or file hashes to prevent duplicate entries.

---
## 2. Advanced Querying & Filtering

Simple similarity search is rarely enough for complex apps.

- **Metadata Filtering:** Learn the `where` and `where_document` syntax. You can filter by exact values (`$eq`), ranges (`$gt`, `$lt`), or even logical operators (`$and`, `$or`).
- **Distance Metrics:** Chroma supports different ways to calculate "closeness."
  - **L2 (Euclidean):** Good for broad similarity.
  - **Cosine Similarity:** The industry standard for text (focuses on orientation, not magnitude).
  - **Inner Product:** Common for certain specialized embedding models.

---
## 3. Embedding Pipeline Management

Chroma is "batteries-included," but you eventually need to swap the batteries.

- **Custom Embedding Functions:** Practice swapping the default model for **OpenAI**, **Cohere**, or local models from **HuggingFace**.
- **Multimodal Retrieval:** Explore how to store and query images or audio alongside text using models like CLIP.
- **Dimensionality Awareness:** Learn how to debug "dimension mismatch" errors (e.g., trying to store a 1536-dim OpenAI vector in a collection set up for 384-dim HuggingFace vectors).

---
## 4. Production Architecture

Transitioning from a local script to a real service requires specific knowledge:

- **Persistent vs. Ephemeral Clients:** Knowing when to save to disk (`PersistentClient`) vs. using a temporary in-memory database (`EphemeralClient`) for testing.
- **Client-Server Mode:** Learn how to run Chroma as a standalone Docker container (`chromadb/chroma`) and connect to it via `HttpClient`. This is essential for scaling.
- **Chunking Strategies:** This is more about "Data Engineering" for Chroma. Learn how different chunk sizes (e.g., 500 tokens vs. 2000 tokens) and overlaps (e.g., 10%) affect search accuracy.

---
## 5. Maintenance & Optimization

- **Upserting:** Use `.upsert()` instead of `.add()` to avoid errors when updating existing documents.
- **Reset & Heartbeat:** Learn the administrative commands to check system health and clear data during development.
- **Evaluation:** Look into "Retrieval Quality" metrics like **Precision@K** — essentially measuring if the top K results Chroma returns are actually relevant to the user.

> Topics 1-4 are written up in [01-core-data-modeling.md](01-core-data-modeling.md) through [04-production-architecture.md](04-production-architecture.md). Topic 5 (Maintenance & Optimization) is listed here as a roadmap item only — there is no corresponding note yet, so upserting, reset/heartbeat, and retrieval evaluation metrics aren't covered anywhere in this set.
