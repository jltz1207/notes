---
title: Chunking 分類
aliases: [chunking classification, 切分策略]
tags: [rag, chunking]
created: 2026-08-03
related: ["[[03-chunk-size-selection]]", "[[02-token-vs-character-splitting]]"]
---

# Chunking 分類 (Tutorial)

## Lookup

- [Level 1: The Basics (Structural Mechanics)](#level-1-the-basics-structural-mechanics)
- [Level 2: Content-Aware Chunking (Syntax)](#level-2-content-aware-chunking-syntax)
- [Level 3: Advanced Retrieval Strategies (Hierarchy)](#level-3-advanced-retrieval-strategies-hierarchy)
- [Level 4: Semantic Chunking (The Pro Level)](#level-4-semantic-chunking-the-pro-level)
- [為什麼 Chunking 重要？](#為什麼-chunking-重要)
- [五種主流文檔切分策略](#五種主流文檔切分策略)
  - [1. 固定長度切分 (Fixed-length Split)](#1-固定長度切分-fixed-length-split)
  - [2. 語義切分 (Semantic Split)](#2-語義切分-semantic-split)
  - [3. 遞歸切分 (Recursive Split)](#3-遞歸切分-recursive-split)
  - [4. 滑動視窗切分 (Sliding Window Split)](#4-滑動視窗切分-sliding-window-split)
  - [5. 混合策略 (Hybrid Strategy)](#5-混合策略-hybrid-strategy)

---
### **Level 1: The Basics (Structural Mechanics)**

This is about the "how" of cutting text. You need to understand the physical constraints of the AI.

* **Fixed-Size Chunking:** Splitting by a hard character or word count (e.g., every 500 characters).  
* **The Overlap Strategy:** Why we keep a "window" of text from the previous chunk to maintain context across boundaries.  
* **Tokenization vs. Characters:** Understanding that models have **Token Limits**, not character limits, and how to chunk based on what the LLM actually "sees."

---
### **Level 2: Content-Aware Chunking (Syntax)**

This is about respecting the structure of the document so you don't break the meaning.

* **Recursive Character Splitting:** Using a hierarchy of separators (e.g., first try to split by Paragraph `\n\n`, then Sentence `.`, then Space ) to keep related ideas together.  
* **Markdown/HTML Splitting:** Using the document's own code (Headers like `#` or `<h2>`) to define the boundaries of a chunk.  
* **Table Handling:** Learning how to prevent a chunker from "shredding" a table row, which makes the data unreadable for the AI.

---
### **Level 3: Advanced Retrieval Strategies (Hierarchy)**

In big systems, we often separate the "searchable text" from the "text sent to the AI."

* **Parent-Child Retrieval:** Creating tiny "Child" chunks for fast searching and linking them to larger "Parent" chunks for full context.  
* **Summary Chunking:** Storing a summary of a whole page as the "Vector," but retrieving the full page text when a match is found.  
* **Contextual Retrieval:** Injecting the "Global context" (e.g., the Document Title) into every individual chunk so the AI doesn't lose track of the main topic.

---
### **Level 4: Semantic Chunking (The Pro Level)**

This is the "AI-driven" way to chunk, where the model decides where to cut based on the "vibe."

* **Embedding-Based Splitting:** Using an embedding model to look for "Semantic Drifts." When the meaning of the sentences changes significantly, the chunker creates a new cut.  
* **Agentic Chunking:** Using an LLM to read a document and decide: "Where does this specific idea end?"  
* **Evaluation (Ragas/TruLens):** Learning how to measure if your chunking is actually working by testing how well the AI can answer questions based on those chunks.

---
## **為什麼 Chunking 重要？**

1. ## **檢索精度**：Chunk 太大 → 可能檢索到一堆無關資訊；Chunk 太小 → 語意斷裂，LLM 難以理解。

2. ## **系統效能**：Chunk 越多，向量庫越大 → 檢索速度、儲存成本增加。

3. ## **使用者體驗**：Chunking 直接決定 LLM 回答時的上下文品質，影響最終答案的可讀性與可信度。

---
## **五種主流文檔切分策略**

### **1\. 固定長度切分 (Fixed-length Split)**

* **原理**：按字數/Token 數切分，如每 500 Token 一段。  
* **優點**：實作簡單，速度快，適合簡單文件。  
* **缺點**：可能破壞語義邊界，例如把一個句子切一半。  
* **適用場景**：短文檔、FAQ、產品說明。

---
### **2\. 語義切分 (Semantic Split)**

* **原理**：利用 NLP 模型 (如句子分割、語法樹分析) 在語義邊界斷開。  
* **優點**：保證語意完整性，避免「半句話」的問題。  
* **缺點**：計算成本較高；遇到複雜格式（表格/程式碼）不一定好切。  
* **適用場景**：法律文本、技術手冊、研究論文。

---
### **3\. 遞歸切分 (Recursive Split)**

* **原理**：先用結構化規則切大段（如章節、段落），若超過 Token 限制，再進一步細分。  
* **優點**：兼顧結構與靈活性。  
* **缺點**：實作稍微複雜，需要定義多層規則。  
* **適用場景**：長篇技術文檔、混合格式（文字 \+ 表格 \+ 程式碼）的文件。

---
### **4\. 滑動視窗切分 (Sliding Window Split)**

* **原理**：在相鄰 Chunk 之間保留重疊區域，例如每段 300 Token，重疊 50 Token。  
* **優點**：避免重要語境被切掉。  
* **缺點**：Chunk 數量會增加，向量庫變大。  
* **適用場景**：對上下文依賴高的場景（醫療紀錄、對話紀錄）。

---
### **5\. 混合策略 (Hybrid Strategy)**

* **原理**：將固定長度 \+ 語義切分 \+ 滑動視窗組合使用。  
* **優點**：可針對不同檔案靈活調整。  
* **缺點**：需要更多工程規劃與調參。  
* **適用場景**：企業級 RAG，跨多種文件類型（合約、客服 FAQ、技術手冊）。

