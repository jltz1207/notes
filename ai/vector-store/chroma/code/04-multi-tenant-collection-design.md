# Multi-Tenant Collection Design (Case Study)

## NotebookLM

**謬誤 (misconception)**

- Each user's notebook has to create a new vector store (collection).

If Google created a brand-new Collection inside a vector database every time a user clicked "New Notebook," the database server would quickly run out of file descriptors, metadata memory, and indexing overhead once millions of notebooks were created.

---
### Solution — The Metadata Partition Strategy (Most Common)

The system runs **one massive Collection** (or a few giant ones sharded by region) called something generic like `notebook_documents`. Every time you upload a document to a specific notebook, the system assigns a unique ID to that notebook.

```json
{
  "vector": [0.12, -0.43, "...", 0.89],
  "text": "The deployment target for HRM1S2 is devapptunn1...",
  "metadata": {
    "user_id": "user_jason_99",
    "notebook_id": "notebook_rag_learning_001",
    "source_doc": "lecture_notes.pdf",
    "page": 4
  }
}
```

---

## Structure Example

```
ingestion_service                    retriever (LCEL pipeline)
  writes chunks                        reads chunks
        |                                   |
        `------------------.  .------------'
                            v  v
                    ChromaIndexer (indexer.py)
                     upsert - delete - search
                            |
              .-------------'-------------.
              v                             v
    CollectionManager                  schema.py
    maps user_id -> collection         ChunkMetadata, VectorRecord,
              |                        build_chunk_id, SearchResult
              v
          client.py
      get_chroma_client() singleton
              |
              v
        ChromaDB instance
      (HTTP server or local disk)
```

```
ChromaDB instance (single-node)
|
|-- collection: org_acme123                     <- one org, one collection
|     |-- chunks where knowledge_base_id = kb_001  "Product docs"   (~842 chunks)
|     |-- chunks where knowledge_base_id = kb_002  "Meeting notes"  (~311 chunks)
|     |-- chunks where knowledge_base_id = kb_003  "Contracts"      (~1,204 chunks)
|     |-- chunks where knowledge_base_id = kb_004  ...
|     `-- chunks where knowledge_base_id = kb_005  ...
|
`-- collection: org_other456                     <- a different org, fully isolated
      `-- chunks where knowledge_base_id = kb_xyz  ...
```

```
vectorstore/
├── schema.py
├── collection_manager.py
├── indexer.py
└── __init__.py
```

---
### schema.py

```python
""" Schema.py
Metadata contract for vectors stored in ChromaDB.

ChromaDB metadata values must be primitive types (str, int, float, bool) and
cannot be None or nested. Everything written to a Chroma `metadata` dict goes
through `ChunkMetadata.to_chroma_metadata()` to enforce that.

user_id and knowledge_base_id are both mandatory: user_id picks the
collection (one collection per user account) and knowledge_base_id is the
filter that keeps that user's knowledge bases isolated from each other
within it. Neither field is optional -- a missing one means an unscoped
record.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field, field_validator

class ChunkMetadata(BaseModel):
    """Metadata attached to every chunk embedding stored in Chroma.

    This is the single contract that both the ingestion pipeline (writer)
    and the retriever (reader) must agree on. Renaming a field here is a
    breaking change for every vector already indexed.
    """

    user_id: str
    knowledge_base_id: str
    document_id: str
    chunk_id: str
    chunk_index: int = Field(ge=0)
    source_filename: str
    content_type: str = "text"  # text | table | image_caption | code
    page_number: int | None = None
    section_title: str | None = None
    char_start: int | None = None
    char_end: int | None = None
    content_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("user_id", "knowledge_base_id", "document_id", "chunk_id")
    @classmethod
    def _must_be_non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("id fields cannot be empty")
        return v

    def to_chroma_metadata(self) -> dict[str, str | int | float | bool]:
        """Flatten to a Chroma-safe metadata dict (no None, no nested types)."""
        data = self.model_dump(exclude_none=True)
        data["created_at"] = self.created_at.isoformat()
        return data

    @classmethod
    def from_chroma_metadata(cls, raw: dict[str, Any]) -> "ChunkMetadata":
        payload = dict(raw)
        if isinstance(payload.get("created_at"), str):
            payload["created_at"] = datetime.fromisoformat(payload["created_at"])
        return cls(**payload)

class VectorRecord(BaseModel):
    """A single unit of work for the indexer: one chunk, ready to upsert."""

    id: str  # must be unique within the whole shared collection -- see build_chunk_id
    embedding: list[float]
    document_text: str
    metadata: ChunkMetadata

def build_chunk_id(knowledge_base_id: str, document_id: str, chunk_index: int) -> str:
    """Chroma id for a chunk.

    Namespaced by knowledge_base_id (not just document_id) because many
    knowledge bases share one collection -- two KBs could otherwise collide
    on the same id.
    """
    return f"{knowledge_base_id}:{document_id}:{chunk_index}"

def compute_content_hash(text: str) -> str:
    """Deterministic hash used to detect duplicate/unchanged chunks on re-ingestion."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
```

---
### collection_manager.py

```python
""" collection manager
Shared-collection vectorstore partitioning: one ChromaDB collection per user
account. Knowledge bases inside that account share the collection and are
isolated from each other by a mandatory `knowledge_base_id` metadata filter,
applied in indexer.py on every read and write.

This is the B2C version of the design: there's no multi-user organization
layer, so the tenant boundary is just the user account itself. Collection
count grows with total user count rather than (users x knowledge bases),
which is a real reduction (5 KBs per user used to mean 5 collections; now
it's 1), even though -- unlike a true multi-tenant org model -- it doesn't
give you a ceiling independent of user growth. If you eventually need that
ceiling, the next step is sharding multiple users into a fixed number of
collections by hashing user_id, with user_id added as a filter alongside
knowledge_base_id rather than as the collection boundary.
"""

from __future__ import annotations

import re
from enum import Enum

import chromadb

from app.core.config import settings
from app.core.exceptions import UserCollectionNotFoundError
from app.core.logging import get_logger
from app.vectorstore.client import get_chroma_client

logger = get_logger(__name__)

_NAME_SAFE_PATTERN = re.compile(r"[^a-zA-Z0-9_-]")
_GLOBAL_COLLECTION_NAME = "global_shared"

# Collections are larger now (a whole user's worth of KBs, not one KB), so
# search_ef is bumped slightly vs. the per-KB defaults to preserve recall.
_DEFAULT_HNSW_CONFIG = {
    "hnsw:space": "cosine",
    "hnsw:construction_ef": 128,
    "hnsw:search_ef": 96,
}

class PartitionStrategy(str, Enum):
    """Where the account boundary lives.

    PER_USER: one collection per user_id. Recommended default for a B2C
        app -- keeps a real collection-level isolation boundary between
        accounts while keeping total collection count proportional to
        user count rather than user count x knowledge bases.
    GLOBAL: a single collection for the entire deployment; isolation is
        enforced entirely by the mandatory user_id metadata filter. Only
        reach for this if even one-collection-per-user is too many (e.g.
        hundreds of thousands of users on a single-node deployment) --
        sharding into a fixed number of buckets is usually the better
        middle ground before going fully global.
    """

    PER_USER = "per_user"
    GLOBAL = "global"

class CollectionManager:
    """Creates, fetches, and deletes the shared collection for a user account."""

    def __init__(self, client: chromadb.ClientAPI | None = None) -> None:
        self._client = client or get_chroma_client()
        self._strategy = PartitionStrategy(settings.VECTORSTORE_PARTITION_STRATEGY)

    def collection_name(self, user_id: str) -> str:
        if self._strategy is PartitionStrategy.GLOBAL:
            return _GLOBAL_COLLECTION_NAME
        safe_id = _NAME_SAFE_PATTERN.sub("_", user_id)
        return f"user_{safe_id}"

    def get_or_create(self, user_id: str) -> chromadb.Collection:
        name = self.collection_name(user_id)
        return self._client.get_or_create_collection(
            name=name,
            metadata={**_DEFAULT_HNSW_CONFIG, "partition_strategy": self._strategy.value},
            # No embedding_function attached: embeddings are always computed
            # upstream by rag/embeddings and passed in explicitly.
        )

    def get(self, user_id: str) -> chromadb.Collection:
        name = self.collection_name(user_id)
        try:
            return self._client.get_collection(name=name)
        except Exception as exc:
            # chromadb's "not found" exception class differs across versions --
            # pin your chromadb version and narrow this except clause.
            raise UserCollectionNotFoundError(
                f"No vector collection for user '{user_id}'"
            ) from exc

    def delete_user(self, user_id: str) -> None:
        """Hard-delete every vector belonging to a user (e.g. account deletion).

        Under PER_USER this drops the whole collection -- instant and cheap.
        Under GLOBAL, dropping the collection would wipe every user, so it
        falls back to a filtered delete instead.
        """
        if self._strategy is PartitionStrategy.GLOBAL:
            collection = self.get(user_id)
            collection.delete(where={"user_id": user_id})
            return
        name = self.collection_name(user_id)
        logger.warning("deleting_user_collection", collection=name)
        self._client.delete_collection(name=name)

    def exists(self, user_id: str) -> bool:
        try:
            self.get(user_id)
            return True
        except UserCollectionNotFoundError:
            return False

    def stats(self, user_id: str) -> dict[str, int]:
        collection = self.get(user_id)
        if self._strategy is PartitionStrategy.GLOBAL:
            # count() is collection-wide under GLOBAL; filter for the per-user figure.
            result = collection.get(where={"user_id": user_id}, include=[])
            return {"chunk_count": len(result["ids"])}
        return {"chunk_count": collection.count()}
```

---
### indexer.py

```python
"""
Upsert, delete, and search chunk embeddings in the shared per-user ChromaDB
collection.

Every operation here is scoped first by `user_id` (which collection) and
then by `knowledge_base_id` (a mandatory metadata filter within that
collection). Knowledge bases belonging to the same user share one
collection; isolation between them is enforced by the where-filter built in
`_scope_filter`, not by separate collections -- so every read and write in
this file must go through it.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.logging import get_logger
from app.vectorstore.collection_manager import CollectionManager
from app.vectorstore.schema import ChunkMetadata, VectorRecord

logger = get_logger(__name__)

_UPSERT_BATCH_SIZE = 256

@dataclass
class SearchResult:
    chunk_id: str
    document_text: str
    metadata: ChunkMetadata
    distance: float

def _scope_filter(
    user_id: str,
    knowledge_base_id: str | list[str],
    extra: dict | None = None,
) -> dict:
    """Build the mandatory user + knowledge-base where-clause.

    user_id is included even though the collection is already user-scoped
    under PER_USER -- it's a cheap second layer of defense, and it's the
    only thing protecting users from each other if the partition strategy
    is ever switched to GLOBAL or sharded. Each condition is a single-key
    dict wrapped in $and, which avoids any ambiguity in Chroma's filter
    syntax around combining multiple top-level keys.
    """
    conditions: list[dict] = [{"user_id": user_id}]

    if isinstance(knowledge_base_id, list):
        conditions.append({"knowledge_base_id": {"$in": knowledge_base_id}})
    else:
        conditions.append({"knowledge_base_id": knowledge_base_id})

    if extra:
        for key, value in extra.items():
            conditions.append({key: value})

    return conditions[0] if len(conditions) == 1 else {"$and": conditions}

class ChromaIndexer:
    """Write and query path for a shared, user-scoped vector collection."""

    def __init__(self, collection_manager: CollectionManager | None = None) -> None:
        self._collections = collection_manager or CollectionManager()

    def upsert_chunks(
        self,
        user_id: str,
        knowledge_base_id: str,
        records: list[VectorRecord],
    ) -> int:
        """Upsert chunks in batches. Returns the number of chunks written.

        Every record's metadata.user_id / knowledge_base_id must match the
        arguments passed here. This is checked defensively because a
        mismatch here would silently leak one user's or one knowledge
        base's content into another's search results -- the kind of bug a
        unit test might miss but a user will find immediately.
        """
        if not records:
            return 0

        for r in records:
            if r.metadata.user_id != user_id:
                raise ValueError(
                    f"record {r.id} metadata.user_id "
                    f"({r.metadata.user_id}) does not match "
                    f"user_id argument ({user_id})"
                )
            if r.metadata.knowledge_base_id != knowledge_base_id:
                raise ValueError(
                    f"record {r.id} metadata.knowledge_base_id "
                    f"({r.metadata.knowledge_base_id}) does not match "
                    f"knowledge_base_id argument ({knowledge_base_id})"
                )

        collection = self._collections.get_or_create(user_id)
        total = 0

        for i in range(0, len(records), _UPSERT_BATCH_SIZE):
            batch = records[i : i + _UPSERT_BATCH_SIZE]
            collection.upsert(
                ids=[r.id for r in batch],
                embeddings=[r.embedding for r in batch],
                documents=[r.document_text for r in batch],
                metadatas=[r.metadata.to_chroma_metadata() for r in batch],
            )
            total += len(batch)

        logger.info(
            "chunks_upserted",
            user_id=user_id,
            knowledge_base_id=knowledge_base_id,
            count=total,
        )
        return total

    def delete_document(self, user_id: str, knowledge_base_id: str, document_id: str) -> None:
        collection = self._collections.get(user_id)
        collection.delete(
            where=_scope_filter(user_id, knowledge_base_id, {"document_id": document_id})
        )
        logger.info(
            "document_chunks_deleted",
            user_id=user_id,
            knowledge_base_id=knowledge_base_id,
            document_id=document_id,
        )

    def delete_knowledge_base(self, user_id: str, knowledge_base_id: str) -> None:
        """Filtered delete of every chunk in one knowledge base.

        Replaces the instant `delete_collection` call from the per-KB design
        -- the collection is shared across a user's knowledge bases now, so
        removing one KB means deleting every vector whose metadata matches
        it, not dropping the collection.
        """
        collection = self._collections.get(user_id)
        collection.delete(where=_scope_filter(user_id, knowledge_base_id))
        logger.info(
            "knowledge_base_chunks_deleted",
            user_id=user_id,
            knowledge_base_id=knowledge_base_id,
        )

    def delete_chunks(self, user_id: str, chunk_ids: list[str]) -> None:
        if not chunk_ids:
            return
        collection = self._collections.get(user_id)
        collection.delete(ids=chunk_ids)

    def similarity_search(
        self,
        user_id: str,
        knowledge_base_id: str | list[str],
        query_embedding: list[float],
        top_k: int = 6,
        document_id: str | None = None,
        metadata_filter: dict | None = None,
    ) -> list[SearchResult]:
        """Vector similarity search scoped to one user and one (or several) KBs.

        Passing a list for knowledge_base_id supports cross-knowledge-base
        search for that user (e.g. a NotebookLM-style "search across all my
        notebooks" feature).
        """
        collection = self._collections.get(user_id)

        extra = dict(metadata_filter or {})
        if document_id:
            extra["document_id"] = document_id

        where = _scope_filter(user_id, knowledge_base_id, extra or None)

        raw = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        ids = raw["ids"][0]
        documents = raw["documents"][0]
        metadatas = raw["metadatas"][0]
        distances = raw["distances"][0]

        return [
            SearchResult(
                chunk_id=chunk_id,
                document_text=doc,
                metadata=ChunkMetadata.from_chroma_metadata(meta),
                distance=distance,
            )
            for chunk_id, doc, meta, distance in zip(ids, documents, metadatas, distances)
        ]
```
