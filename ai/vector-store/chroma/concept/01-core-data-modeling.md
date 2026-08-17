# Core Data Modeling

## File Folder System

- The hierarchy: Tenant → Database → Collection.

![][image1]
![][image2]
![][image3]

| Tenant. By default, when you write `chromadb.PersistentClient(path="./my_local_vector_db")`, Chroma silently assigns everything to a tenant named `"default_tenant"`. Use default_tenant ![][image4] use defined tenant ![][image5] |
| :---- |

---

## Vector Store

- Think of a **Vector Store** instance as a **pointer or dedicated client interface to a specific Collection**.

| The Relationship: Vector DB vs. Vector Store ![][image6] |
| :---- |

---

## Document Object

- A collection stores a list of documents.
  ![][image7]

- Each document => a raw text chunk (paragraph of text).
  ![][image8]
  ![][image9]

---

## ID

### Hash-Based IDs

![][image10]

### Relational / Unified IDs

![][image11]

![][image12]

---

## Collections (Tables)

![][image13]

### 1b) The hnsw:space Configuration

![][image14]

---

![][image15]

[image1]: ../images/image1.png
[image2]: ../images/image2.png
[image3]: ../images/image3.png
[image4]: ../images/image4.png
[image5]: ../images/image5.png
[image6]: ../images/image6.png
[image7]: ../images/image7.png
[image8]: ../images/image8.png
[image9]: ../images/image9.png
[image10]: ../images/image10.png
[image11]: ../images/image11.png
[image12]: ../images/image12.png
[image13]: ../images/image13.png
[image14]: ../images/image14.png
[image15]: ../images/image15.png
