---
title: RunnableSequence
aliases: [RunnableSequence, In/Out alignment]
tags: [rag, langchain, runnable]
created: 2026-08-31
related: ["[[03-lcel-basics]]", "[[05-runnable-parallel]]", "[[11-runnable-branch]]", "[[06-runnable-each]]"]
---

# RunnableSequence

> `a | b | c` 產生的型別。LCEL 語法本身見 [03-lcel-basics.md](03-lcel-basics.md)，這裡談型別契約與陷阱。

| 建構語法 | IN → OUT | 執行方式 |
|---|---|---|
| `a \| b \| c`、`a.pipe(b, c)` | `In(a)` → `Out(c)` | 序列 |

```python
# Runnable[dict, str]
chain = ChatPromptTemplate.from_template("翻譯成英文：{text}") | llm | StrOutputParser()

chain.invoke({"text": "你好"})        # 'Hello'
```

---
## 串接時 In/Out 如何對齊

```text
prompt              llm                   parser
Runnable[dict, PromptValue] | Runnable[PromptValue, AIMessage] | Runnable[AIMessage, str]
         ↑IN         OUT↑  ═══════════╪  ↑IN          OUT↑ ════╪ ↑IN        OUT↑
                          必須相容                 必須相容

結果：Runnable[dict, str]
```

整條 sequence 的型別 = 第一個的 IN 配最後一個的 OUT。中間每一步的 OUT 必須能餵進下一步的 IN，否則執行時才炸。

---
### ⚠️ 靜態型別會退化

`a | b | c` 的靜態型別實際會退化成 `Runnable[Any, Any]`，mypy **檢查不到**中間步驟是否對齊。

型別參數的價值主要在**函式簽名的自我文件化**，不是真正的靜態保護 —— 所以 `def create_chain(...) -> Runnable[dict, GradeSource]` 是寫給人看的合約，不是編譯期保證。

---
## 常見的型別不對齊

最典型的一個：retriever 回 `list[Document]`，但 prompt 只吃字串。

```python
# ❌ context 拿到 list[Document]，會被硬轉成含 metadata 雜訊的字串
{"context": retriever, "question": RunnablePassthrough()} | prompt

# ✅ 中間插一個 format 步驟
{"context": retriever | format_docs, "question": RunnablePassthrough()} | prompt
```

細節見 [05-runnable-parallel.md](05-runnable-parallel.md)。

---
## 相關

- 分支不是序列 → [11-runnable-branch.md](11-runnable-branch.md)
- 一條 sequence 跑一整個 list → [06-runnable-each.md](06-runnable-each.md)
