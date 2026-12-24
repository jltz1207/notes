---
title: ChromaDB 與 FastAPI 整合
aliases: [ChromaDB FastAPI]
tags: [vector-store, chroma, fastapi]
created: 2026-08-17
related: ["[[01-basic-operations]]", "[[03-pdf-ingestion]]"]
---

# FastAPI Integration

## 流程

1. 加入 ChromaDB dependency 和設定的 key。
2. 在 `services` 底下新增可重用的 Chroma service。
3. 新增 insert 和 search 的 request / response schema。
4. 新增 API endpoint，接到 v1 router。
5. 在 README 加一小節，說明環境變數和呼叫範例。

---
## 新增的 code

| 檔案 | 用途 |
| :---- | :---- |
| `models/chroma.py` | Pydantic model |
| `services/chroma_service.py` | 可重用的 service |
| `api/v1/endpoints/chroma.py` | API |

---
### (A) Pydantic model

```python
from typing import Any

from pydantic import BaseModel, Field, model_validator

class ChromaUpsertRequest(BaseModel):
    ids: list[str] = Field(..., min_length=1)
    documents: list[str] = Field(..., min_length=1)
    metadatas: list[dict[str, Any]] | None = None

    @model_validator(mode="after")
    def validate_lengths(self):
        if len(self.ids) != len(self.documents):
            raise ValueError("ids and documents must have the same length")
        if self.metadatas is not None and len(self.metadatas) != len(self.ids):
            raise ValueError("metadatas length must match ids length")
        return self

class ChromaQueryRequest(BaseModel):
    query_text: str = Field(..., min_length=1)
    n_results: int = Field(default=5, ge=1, le=20)
    where: dict[str, Any] | None = None

class ChromaQueryResponse(BaseModel):
    ids: list[list[str]]
    documents: list[list[str]] | None = None
    metadatas: list[list[dict[str, Any] | None]] | None = None
    distances: list[list[float]] | None = None
```

---
### (B) 可重用的 service

```python
from functools import lru_cache
from typing import Any

import chromadb
from chromadb.utils import embedding_functions

from app.core import settings

class ChromaService:
    def __init__(self) -> None:
        self.client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIRECTORY)
        self.collection = self.client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            embedding_function=self._build_embedding_function(),
        )

    def _build_embedding_function(self):
        if settings.OPENAI_API_KEY:
            return embedding_functions.OpenAIEmbeddingFunction(
                api_key=settings.OPENAI_API_KEY,
                model_name=settings.CHROMA_OPENAI_EMBEDDING_MODEL,
            )
        return None

    def upsert(
        self,
        ids: list[str],
        documents: list[str],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        self.collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

    def query(
        self,
        query_text: str,
        n_results: int = 5,
        where: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where,
        )

@lru_cache
def get_chroma_service() -> ChromaService:
    return ChromaService()
```

---
### (C) API

```python
from fastapi import APIRouter, Depends, HTTPException

from app.models import ChromaQueryRequest, ChromaQueryResponse, ChromaUpsertRequest, UserResponse
from app.services import getCurrentUser
from app.services.chroma_service import get_chroma_service

router = APIRouter(tags=["AI"])

@router.get("/health")
async def chroma_health(currUser: UserResponse = Depends(getCurrentUser)):
    _ = currUser
    return {"status": "ok", "message": "Chroma route is available"}

@router.post("/upsert")
async def upsert_documents(
    payload: ChromaUpsertRequest,
    currUser: UserResponse = Depends(getCurrentUser),
):
    _ = currUser
    try:
        service = get_chroma_service()
        service.upsert(ids=payload.ids, documents=payload.documents, metadatas=payload.metadatas)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chroma upsert failed: {exc}") from exc

    return {"message": "Documents upserted", "count": len(payload.ids)}

@router.post("/query", response_model=ChromaQueryResponse)
async def query_documents(
    payload: ChromaQueryRequest,
    currUser: UserResponse = Depends(getCurrentUser),
):
    _ = currUser
    try:
        service = get_chroma_service()
        result = service.query(
            query_text=payload.query_text,
            n_results=payload.n_results,
            where=payload.where,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chroma query failed: {exc}") from exc

    return ChromaQueryResponse(
        ids=result.get("ids", []),
        documents=result.get("documents"),
        metadatas=result.get("metadatas"),
        distances=result.get("distances"),
    )
```

---
## 沒有 OpenAI key 時

- **有 OpenAI key**：embedding function 在 OpenAI 那邊執行。
- **沒有 OpenAI key**：embedding function 在本機執行，用 Chroma 預設的 embedding。
