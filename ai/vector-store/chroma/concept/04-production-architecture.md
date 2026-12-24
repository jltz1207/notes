# Production Architecture

## Client-Server Mode (The "Standard" for Production)

When you build a professional app, you don't use `PersistentClient` inside your web server. Instead, you run Chroma as a standalone service (often in a Docker container) and connect to it using `HttpClient`.

```python
import chromadb
# Instead of a local path, you use a URL
client = chromadb.HttpClient(host="chroma-server.company.com", port=8000)
```

---
### Why?

**Concurrency**
Multiple users/scripts can talk to the same database at once without "Database is Locked" errors.

**Separation of Concerns (Resource Contention)**
You can give your Chroma server more RAM or a better GPU without needing to restart your main website.

**Scalability**
You can put Chroma behind a load balancer as your traffic grows.

**The "Security Gate"**
When they are separate, you can put the AI server behind a private network.

Your web server is open to the public internet so users can visit your site.

Your AI server is hidden — only your web server is allowed to talk to it. This prevents attackers from trying to steal your vectors or wipe your database directly.

---

## Dockerizing ChromaDB

In production, you want a "contained" environment. The official way to run Chroma is via Docker. This ensures that the versions of Python, SQLite, and HNSW are identical across your development and production servers.

**The Quick Command:**

```bash
docker run -d -p 8000:8000 chromadb/chroma
```

**Production Checklist for Docker:**

- **Persistent Volumes:** Always map a volume (e.g., `-v chroma_data:/chroma/chroma`) so your data isn't deleted when the container restarts.
- **Environment Variables:**
  - `IS_PERSISTENT=TRUE`: Ensures data saves to disk.
  - `ALLOW_RESET=FALSE`: **CRITICAL.** Prevents a malicious user from calling the `.reset()` API and wiping your entire database.

---

## The 2026 Distributed Model

As of 2026, Chroma has matured into a **Distributed Architecture** for massive workloads (millions of records).

| Deployment Tier | Capacity | Technology |
| :--- | :--- | :--- |
| **Local / Embedded** | < 1M records | SQLite (single file) |
| **Single-Node Server** | 1M - 10M records | Docker + SQLite |
| **Distributed (Cloud)** | 10M+ records | S3 / Object Storage + Managed Indexing |

---

## Backup & Disaster Recovery

Since Chroma is built on top of **SQLite** (for local/single-node), your backup strategy is simple but vital:

1. **Snapshots:** Periodically copy the `chroma.sqlite3` file and the `index` folder to a secure backup location.
2. **Point-in-Time Recovery:** In distributed modes, Chroma supports "forking" a dataset, allowing you to roll back to a version of your data from 2 hours ago if something goes wrong.

---

## Moving to Production (Summary)

| If you are... | Use this architecture |
| :--- | :--- |
| **Testing/Prototyping** | `PersistentClient(path="./db")` |
| **Small Production App** | **Docker container** on a single VPS (e.g., DigitalOcean, AWS EC2). |
| **Enterprise Scale** | **Kubernetes** with an S3/object storage backend. |
