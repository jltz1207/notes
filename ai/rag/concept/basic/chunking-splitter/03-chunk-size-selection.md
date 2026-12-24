---
title: Chunk size 怎麼選
aliases: [chunk size, chunk_size, chunk_overlap]
tags: [rag, chunking]
created: 2026-08-03
related: ["[[04-vectors-in-rag]]", "[[04-basic-syntax]]", "[[01-chunking-classification]]"]
---

# Chunking (Splitter)

![Chunking 決策流程：快速 prototype 或結構簡單的文件用 Recursive；品質關鍵或主題常轉換的文件用 Semantic；右側表格列出 content type 對應的 strategy 與 chunk size（一般文件為 Recursive、500-1000）](images/chunking-decision-framework.png)

---
# 怎麼決定最好的 chunk size

## 取捨

| Chunk size | 優點 | 缺點 | 適合 |
| :---- | :---- | :---- | :---- |
| 小：128 – 256 tokens（~500 – 1,000 字元） | • embedding 很精準<br>• vector 檢索快<br>• 雜訊最少 | • 可能切斷必要的 context<br>• 需要較大的 k（取更多 chunk） | • 找特定事實<br>• 客服 Q&A<br>• 細粒度搜尋 |
| 中：512 – 1,024 tokens（~2,000 – 4,000 字元） | • 多數 RAG 應用的最佳點<br>• 保留完整的想法 / 段落 | • 關鍵事實旁可能有少量雜訊 | • 文件摘要<br>• 文章、報告、blog<br>• 一般知識庫 |
| 大：1,500 – 2,048+ tokens（~6,000+ 字元） | • 保留深層的上下文<br>• 較不會漏掉相依內容 | • 稀釋 embedding 的語意焦點<br>• 每次呼叫的 token 成本較高 | • 複雜的 codebase<br>• 法律合約 / 學術論文<br>• 綜合與深度分析的 query |

---
## 依資料類型的經驗法則

不要用猜的，讓 chunk size 配合來源資料的自然結構：

* **短 Q&A / FAQ**：`128 - 256 tokens`（一個問題 + 直接答案剛好放得下）。
* **文章和文件**：`512 tokens`，overlap `100 token overlap`（標準的起始基準）。
* **技術書籍和法律合約**：`1,024 tokens`（句子和條文很依賴前後文）。
* **Source code**：用懂語言的 splitter（例如 `RecursiveCharacterTextSplitter.from_language(...)`），目標 `512 - 1,024 tokens`，才會依 function / class 的邊界切。

---
## 選擇的步驟

### Step 1：分析 query（使用者意圖）

先問：*使用者期待什麼樣的答案？*

* **問事實的 query**（*"What is the port for DB connection?"*）→ **較小的 chunk**，embedding 才會直接指向符合的內容。
* **抽象 / 摘要的 query**（*"Summarize our Q3 strategy"*、*"How does the auth flow work?"*）→ **較大的 chunk**，避免取回 20 個零碎片段。

---
### Step 2：確認 embedding model 的最佳容量

Embedding model 對準確度有硬性或軟性的上限：

* 一般的 embedding model（例如 OpenAI `text-embedding-3-small`、HuggingFace `all-MiniLM-L6-v2`），輸入長度接近硬上限時，語意品質的提升會遞減。
* **最佳做法**：chunk size 保持在 embedding model 最大 context 長度的 **25% – 50%** 左右。

---
### Step 3：用進階架構避開取捨

小 chunk 搜尋效果很好，但 LLM 仍缺 context 寫不出好答案時，用 **Parent-Document Retrieval（Small-to-Big Retrieval）**：

```text
[ Embed & Search Small Chunks (128 tokens) ]
                  ↓
[ Identify Matches in Vector DB ]
                  ↓
[ Pass the Parent/Larger Chunk (512+ tokens) to the LLM Prompt ]
```

**為什麼有效**：既有小 chunk 的精準搜尋，又保留 LLM 綜合回答需要的豐富 context。

---
## 怎麼用實驗測出 chunk size

要找出適合你 production pipeline 的數值：

1. **建立評估集**：依真實的使用者問題，準備 20–30 組有代表性的問答。
2. **測試不同設定**：用 3 種設定跑資料集（例如 256、512、1024 tokens），overlap 維持在 chunk size 的 ~10–20%。
3. **量測指標**：
   * **Hit Rate / Recall@K**：取回的前幾個 chunk 有沒有包含正確答案的資訊？
   * **Faithfulness / 答案品質**：LLM 用這些 chunk 有沒有生成正確的回答？（**Ragas** 或 **TruLens** 可以自動化這項測試。）
