# Production Architecture

## Client-Server Mode (The "Standard" for Production)

When you build a professional app, you don't use `PersistentClient` inside your web server. Instead, you run Chroma as a standalone service (often in a Docker container) and connect to it using `HttpClient`.

![][image31]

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

![][image32]

---

## The 2026 Distributed Model

![][image33]

---

## Backup & Disaster Recovery

![][image34]

---

## Moving to Production (Summary)

![][image35]

[image31]: ../images/image31.png
[image32]: ../images/image32.png
[image33]: ../images/image33.png
[image34]: ../images/image34.png
[image35]: ../images/image35.png
