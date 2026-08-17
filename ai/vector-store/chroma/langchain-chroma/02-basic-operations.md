# Basic Operations in Code

## Initialization & Persistent Loading

### (A) Use langchain_chroma Only

![][image51]

### (B) Use Same Client From chromadb

- chromadb works as a master vector database.
- It ensures that your app only has one "handshake" with the database files, which prevents the "Database is Locked" errors discussed earlier.

![][image52]

---

## Adding New Documents

- You can add data in two ways: as raw text or as formal **Document** objects (which include metadata).

![][image53]

---

## Deleting Documents

![][image54]

---

## Advanced Searching

![][image55]

With **metadata** filtering:
![][image56]

### Returning Object: results_with_score

`List[Tuple[Document, float]]`

![][image57]

### Nearest Neighbours (k=2)

- Neighbours (documents)

![][image58]
![][image59]

---

- **Distance:** close to 0 => similar.
- **Similarity score:** close to 0 => not similar; `similarity = 1 / (1 + distance)`.

[image51]: ../images/image51.png
[image52]: ../images/image52.png
[image53]: ../images/image53.png
[image54]: ../images/image54.png
[image55]: ../images/image55.png
[image56]: ../images/image56.png
[image57]: ../images/image57.png
[image58]: ../images/image58.png
[image59]: ../images/image59.png
