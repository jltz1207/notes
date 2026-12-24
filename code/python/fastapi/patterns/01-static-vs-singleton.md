---
title: Static class 與 singleton
aliases: [static class, singleton]
tags: [python, fastapi, singleton]
created: 2026-08-03
related: ["[[03-singleton-race-conditions]]", "[[02-when-to-use-singleton]]"]
---

# static class vs singleton

**1. Static class（工具箱）**

Static class 是一組不需要「記住」任何東西的 function：接收輸入、計算、回傳輸出。

- **什麼時候用**：stateless 的 helper、數學計算、字串格式化。
- **AI assistant 的例子**：`chunker.py`。
  - `RecursiveCharacterTextSplitter` 的邏輯不需要一直存在，也不用維持連線。給它文字，它就回傳 chunk。

```python
class ChunkerUtils:
    @staticmethod
    def clean_text(text: str) -> str:
        # Simple transformation, no state held
        return text.strip().lower()
```

**2. Singleton（一直存在的 service）**

Singleton 是整個應用程式共用的單一 instance，只建立一次，之後一直留在記憶體。

- **什麼時候用**：資源開啟的成本高、要維持連線，或保存 state（例如 cache）。
- **AI assistant 的例子**：`VectorStoreService` 或 `LLMManager`。
  - 連到 **ChromaDB** 或初始化 **Gemini** 都要時間和資源。用一個 manager 處理所有 request，才不會因為開 100 個連線而壓垮 database 或碰到 rate limit。

| 項目 | Static class | Singleton |
| --- | --- | --- |
| **State** | **Stateless**，不記得之前的呼叫 | **Stateful**，維持連線或資料 |
| **記憶體** | Function 存在 namespace | Object 存在 heap 記憶體 |
| **初始化** | 不需要，直接呼叫 `Class.method()` | 第一次呼叫時建立（lazy loading） |
| **測試** | 較難 mock | 容易換成 mock service |
| **Polymorphism** | 不容易實作 interface | 可以繼承其他 class（例如 `BaseService`） |
