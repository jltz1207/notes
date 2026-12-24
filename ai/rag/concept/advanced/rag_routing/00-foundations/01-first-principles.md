---
title: Part 1：第一性原理
aliases: [first principles, RAG 隱含假設, 五種崩潰形態]
tags: [rag, routing]
created: 2026-08-04
related: ["[[00-mental-model]]", "[[00-classification-dimensions]]"]
---

# Part 1 — 第一性原理

## 1.1 標準 RAG 的隱含假設

寫下最基本的 RAG：

```python
chunks = retriever.get_relevant_documents(query, k=5)
answer = llm.invoke(prompt.format(context=chunks, question=query))
```

這五行程式碼隱含了四個假設：

1. **答案存在於語料中**
2. **答案集中在少數幾個 chunk 內**
3. **語意相似度能找到這些 chunk**
4. **一次檢索就足夠**

標準 RAG 的所有失敗，都可以歸因到其中某個假設被違反。

---
## 1.2 假設Crash的五種形態

### Crash ①：答案不在語料中
> 「今天天氣如何」

系統仍然會撈 5 個不相關的 chunk 並嘗試作答 → **幻覺**。
正確行為是拒答，但標準 RAG 沒有「拒答」這個選項。

---
### Crash ②：答案不集中（全域性問題）
> 「總結這個 notebook」「這些文件的共同主題是什麼」

答案需要涵蓋整份或整組文件。top-5 撈到的是 5 個「與『總結』語意相近」的片段，本質上就是錯的。
**這是使用者最容易察覺、也最傷信任的失敗**——他以為系統讀完了全文。

---
### Crash ③：答案不在文件內容裡（結構化問題）
> 「我上週上傳了哪些檔案」「這個知識庫有幾份文件」

答案在資料庫的 metadata 表，不在任何 chunk 裡。對文件內容做語意檢索，永遠答不對。

---
### Crash ④：語意相似度失效
> 「型號 XR-2200 的規格」

BM25 能精準命中，dense embedding 對型號、代碼、專有名詞的區辨力很差。
→ 這個Crash的解法是 hybrid search（參數層級），**不需要 router**。但若你的語料同時包含「大量代碼查詢」與「大量概念查詢」，讓兩者走不同檢索配置就是 routing。

---
### Crash ⑤：一次檢索不夠
> 「A 文件的結論和 B 文件的數據有沒有矛盾」

必須先撈到 A、看到 A 說了什麼，才知道該用什麼 query 去撈 B。
單次檢索在原理上做不到。

---
## 1.3 推導出 Routing

把上面五種Crash排在一起：

| Crash | 被違反的假設 | 需要的路徑 |
|---|---|---|
| ① | 答案存在 | 拒答 |
| ② | 答案集中 | 全域摘要 / map-reduce |
| ③ | 答案在內容中 | SQL / metadata query |
| ④ | 語意可檢索 | Hybrid（多為參數層） |
| ⑤ | 單次足夠 | 迭代檢索 / decomposition |

**每一條「需要的路徑」都是一個獨立的子系統。** 而要把 query 派到正確的子系統，就必須先判斷它屬於哪一類——這就是 routing。

Routing 不是某個人發明的技巧，它是「承認問題有種類」之後的必然結果。

---
## 1.4 Routing 與其他rag techniques的關係

**常見誤解：routing 是 rerank / hybrid 的替代品或升級版。**

不是。它們在不同的層級：

```text
Routing        決定走哪條路徑          ← 系統層
   ↓
Query Rewrite  改善這條路徑的輸入      ← 路徑內
Hybrid/Fusion  改善這條路徑的召回      ← 路徑內
Rerank         改善這條路徑的精度      ← 路徑內
```

`LOOKUP` 路徑內部一樣要用 hybrid + rerank。Routing 沒有取代任何東西，它只是在它們之前多了一次分流。

---

⬅ [心智模型](00-mental-model.md) ｜ [回索引](../README.md) ｜ 下一篇 → [分類學](../01-taxonomy/00-classification-dimensions.md)
