# ChromaDB Code — Basic Operations

## Initialization and Collection Management (Local)

![][image36]
![][image37]
![][image38]

![][image39]
![][image40]

---

## Add/Update Data to Collection

- **.upsert():** The "smart" operation. It checks if the ID exists; if it does, it updates. If not, it creates a new entry. Use this for syncing data.
- `collection` is a **collection object**.

![][image41]
![][image42]

---

## Query

![][image19]

**Explanation**
![][image43]
![][image44]

- To include embeddings (not included by default):

![][image45]
**Result**

- Dictionary: `results['documents']`, `results['distances']`, etc.

![][image20]

---

Because it utilizes SQLite under the hood for metadata storage, `PersistentClient` is prone to **database locks** (`Timeout` or `Locked` errors) if **multiple concurrent operations** (especially writes or parallel async tasks) try to mutate the database at the same exact time.

If you plan to run a high-concurrency production system, you should drop `PersistentClient` and switch to Chroma's **Client-Server mode** using `chromadb.HttpClient()`, which connects to a standalone Docker container or server instance capable of robustly handling multi-client traffic.

[image19]: ../images/image19.png
[image20]: ../images/image20.png
[image36]: ../images/image36.png
[image37]: ../images/image37.png
[image38]: ../images/image38.png
[image39]: ../images/image39.png
[image40]: ../images/image40.png
[image41]: ../images/image41.png
[image42]: ../images/image42.png
[image43]: ../images/image43.png
[image44]: ../images/image44.png
[image45]: ../images/image45.png
