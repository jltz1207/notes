# static class vs singleton

**1. The Static Class (The "Utility Toolbox")**

A static class is a collection of functions that don't need to "remember" anything. They take an input, perform a calculation, and return an output.

- **When to use it:** For stateless helpers, math, or string formatting.
- **AI Assistant Example:** Your `chunker.py`.
  - The `RecursiveCharacterTextSplitter` logic doesn't need to stay "alive" or hold a connection. You just pass it text, and it gives you chunks back.

```python
class ChunkerUtils:
    @staticmethod
    def clean_text(text: str) -> str:
        # Simple transformation, no state held
        return text.strip().lower()
```

**2. The Singleton (The "Living Service")**

A Singleton is a single instance of a class that is shared across your entire application. It is created once and stays "alive" in memory.

- **When to use it:** When you have a resource that is expensive to open, needs to maintain a connection, or holds a "state" (like a cache).
- **AI Assistant Example:** Your `VectorStoreService` or `LLMManager`.
  - Opening a connection to **ChromaDB** or initializing **Gemini** takes time and resources. You want one "Manager" to handle all requests so you don't overwhelm the database or hit rate limits by opening 100 connections.

| Feature | Static Class | Singleton |
| --- | --- | --- |
| **State** | **Stateless.** It doesn't remember previous calls. | **Stateful.** It maintains connections or data. |
| **Memory** | Functions live in the namespace. | The object lives in the "Heap" memory. |
| **Initialization** | Not required. Just call `Class.method()`. | Created on the first call (Lazy loading). |
| **Testing** | Harder to "Mock" in tests. | Easy to replace with a "Mock" service. |
| **Polymorphism** | Cannot implement interfaces easily. | Can inherit from other classes (e.g., `BaseService`). |
