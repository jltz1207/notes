---
title: RunnableGenerator
aliases: [RunnableGenerator, stream transform]
tags: [rag, langchain, runnable, streaming]
created: 2026-08-31
related: ["[[07-runnable-lambda-and-tools]]", "[[03-lcel-basics]]", "[[06-runnable-each]]"]
---

# RunnableGenerator

> 在串流途中做 transform，而且**不打斷串流**。這是 `RunnableLambda` 做不到的事。

| 類別 | 建構語法 | streaming |
|---|---|---|
| `RunnableLambda` | `RunnableLambda(fn)` | ❌ 阻斷（等上游全部產出才動作） |
| `RunnableGenerator` | `RunnableGenerator(gen_fn)` | ✅ 真串流 |

`gen_fn` 的簽名是 `Iterator[In] -> Iterator[Out]`：吃一個 chunk 的 iterator，`yield` 出處理後的 chunk。

```python
from typing import Iterator
from langchain_core.runnables import RunnableGenerator

def to_upper(chunks: Iterator[str]) -> Iterator[str]:
    for c in chunks:
        yield c.upper()

streaming_chain = llm | StrOutputParser() | RunnableGenerator(to_upper)

for chunk in streaming_chain.stream("寫首詩"):
    print(chunk, end="")     # 逐 chunk 流出，不會卡住
```

換成 `RunnableLambda(lambda s: s.upper())` 就會等 LLM 全部輸出完才動作 —— Chat UI 上的打字機效果直接消失。

---
## 為什麼 `RunnableLambda` 會阻斷

`RunnableLambda` 的函式簽名是「吃一個完整的值，回一個完整的值」。LangChain 要餵它一個完整的 `str`，就必須先把上游所有 chunk 收齊、拼起來。`RunnableGenerator` 拿到的是 iterator，所以能一邊收一邊吐。

> 例外：如果 `RunnableLambda` 包的函式**本身回傳一個 Runnable**，LangChain 會串流那個回傳的 Runnable。但一般的純函數不適用。

---
## 常見用途

- 串流過程中做過濾／遮罩（敏感詞、PII）
- 邊串流邊累積計數（token 數、字數）再 `yield` 原 chunk
- 把 LLM 吐出的 partial JSON 逐段解析

---
## 相關

- 非串流的一般函式包裝 → [07-runnable-lambda-and-tools.md](07-runnable-lambda-and-tools.md)
