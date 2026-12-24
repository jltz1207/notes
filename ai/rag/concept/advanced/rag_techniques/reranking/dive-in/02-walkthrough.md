---
title: Cross-encoder reranking 逐步拆解
aliases: [cross-encoder walkthrough, reranking walkthrough]
tags: [rag, reranking, cross-encoder]
created: 2026-10-17
related: ["[[01-cross-encoders-and-rerankers]]", "[[01-cls-sep]]", "[[02-retrieve-then-rerank-code]]"]
---

> [!summary] 一句話
> Cross-encoder 把「問題」和「一段文件」**塞進同一個模型一起讀**，讀完只吐出**一個數字**：這段文件有多回答這個問題。數字越大越相關，reranking 就是照這個數字重新排序。

> [!info] 本篇的例子與數字來源
> - 全篇沿用 [01-cross-encoders-and-rerankers.md](../01-cross-encoders-and-rerankers.md) <u>Section 3</u> 的 medication X 例子。
> - 分數 B 0.9959、C 0.9953、A 0.4482 是該篇用 FlashRank `ms-marco-MiniLM-L-12-v2` 的**實測**結果。
> - logit 欄位是用 sigmoid 公式從實測分數**反推**的（**推論**），不是直接印出來的。

---
## 0. 先用一個比喻

想像你要判斷一份答案有沒有答對題目：

| 做法 | 比喻 | 對應的模型 |
| :-- | :-- | :-- |
| 先把題目寫成摘要，再把答案寫成摘要，最後只比兩份摘要像不像 | 兩個人各看一邊，最後對一下筆記 | **Bi-encoder**（vector search） |
| 把題目和答案**並排放在同一張紙上**，一邊讀題目一邊對照答案 | 同一個人同時看兩邊 | **Cross-encoder**（reranker） |

第二種比較準，因為讀到答案裡的「nausea, dizziness」時，你腦中還記得題目問的是「side effects」。缺點是慢：每一份答案都要和題目重新並排讀一次。

本篇的例子：

- **Query**：`What are the core side effects of medication X?`
- **A**：`Medication X was approved in 2021 for treating severe hypertension.`（講核准日期，沒答到）
- **B**：`Patients taking medication X frequently report nausea, dizziness, and headaches.`（正解）
- **C**：`Medication X shows side effects similar to medication Y, which causes mild fatigue.`（講的是藥物 Y 的副作用）

---
## 1. 整體流程一張圖

```mermaid
flowchart TD
    S1["① 拼成一條<br>[CLS] What are the core side effects of medication X?<br>[SEP] Patients taking medication X frequently report nausea… [SEP]"]
    S1 --> S2["② 一起讀（多層 Transformer）<br>side effects 直接對照 nausea, dizziness"]
    S2 --> S3["③ 取 [CLS] 位置的結果<br>一串 384 個數字（MiniLM 的 hidden size）"]
    S3 --> S4["④ 壓成一個數字（logit）<br>B 約 5.5（反推）"]
    S4 --> S5["⑤ sigmoid 換成 0 到 1<br>B 0.9959（實測）"]
    S5 --> S6["⑥ A、C 也各跑一次 ①–⑤<br>再照分數排序"]
```

- 每個候選都要**單獨**走完 ①–⑤，三個候選就是三次。
- 真正讓它「準」的是 ②；③–⑤ 只是把讀完的結果變成一個能拿來排序的數字。

---
## 2. 步驟 ①：把 query 和文件拼成一條

### 2.1 長什麼樣

```text
[CLS] what are the core side effects of medication x ? [SEP] patients taking medication x frequently report nausea , dizziness , and headaches . [SEP]
```

- `[CLS]`：放在最前面的「總結位置」，最後的分數就從這裡拿（見 <u>Section 4</u>）。
- `[SEP]`：分隔線，隔開 query 和文件，也標記結尾。
- 模型另外會收到一串 0/1 標記（token type），告訴它哪些字屬於 query（0）、哪些屬於文件（1）。

這些符號 tokenizer 會自動加，不用自己拼。細節見 [01-cls-sep.md](01-cls-sep.md)。

---
### 2.2 和 bi-encoder 差在哪

- **Bi-encoder**：query 跑一次模型、文件跑一次模型，兩邊各得到一個向量，再算相似度。兩邊從頭到尾沒見過對方。
- **Cross-encoder**：query 和文件在**同一次**運算裡一起處理。

---
## 3. 步驟 ②：一起讀，互相對照

模型有很多層。每一層裡，**每個字都可以去看其他所有字**（這叫 self-attention）。因為 query 和文件已經拼在同一條裡，所以：

- query 的 `side effects` 可以直接看到文件 B 的 `nausea`、`dizziness`、`headaches`，模型就能判斷「這是在列副作用」。
- 讀到文件 C 時，模型也看得到 `similar to medication Y`，**理論上**能分辨副作用是藥物 Y 的，不是 X 的。

這種「字對字」的對照，是 cross-encoder 比 bi-encoder 準的主要原因。

> [!warning] 看得到不等於一定判斷對
> 實測中 MiniLM 給 C 0.9953，只比 B 少 0.0006；另外兩個 FlashRank 模型甚至把 C 排在 B 前面（見 [01](../01-cross-encoders-and-rerankers.md) <u>Section 3.3</u>）。C 字面上就有 `side effects`，模型容易被這種字面重疊騙到。

---
## 4. 步驟 ③④：從「讀完的結果」變成一個數字

### 4.1 為什麼取 `[CLS]`

讀完之後，序列裡**每個字**都有一串數字（向量）。我們只要一個總結，所以固定取最前面 `[CLS]` 那個位置的向量。

`[CLS]` 本身不是原文裡的字。但模型在訓練時，分數一直都是從這個位置算出來的，所以它學會把「這一對相關不相關」的資訊集中到這裡。

---
### 4.2 怎麼壓成一個數字

`[CLS]` 的向量在 MiniLM 裡是 384 個數字。模型最後接一層很小的 **linear head**，做的事情只有：

> 384 個數字，**每個乘上一個學來的權重，全部加起來，再加一個常數**。

寫成公式是 `logit = w·h + b`（`h` 是那 384 個數字，`w` 是 384 個權重，`b` 是常數）。

算出來的這個數字叫 **logit**：

- 可正可負，沒有上下限。
- 越大代表模型越覺得相關；0 大約是「一半一半」。

---
## 5. 步驟 ⑤：sigmoid 把 logit 換成 0 到 1

### 5.1 sigmoid 在做什麼

logit 不好讀（5.5 到底算高還是低？），所以通常會套一個 **sigmoid** 函數：`score = 1 / (1 + e^(-logit))`，把任何數字壓到 0 到 1 之間。

| logit | sigmoid 後 | 讀法 |
| --: | --: | :-- |
| −5 | 0.007 | 幾乎確定不相關 |
| 0 | 0.5 | 一半一半 |
| 2 | 0.88 | 偏相關 |
| 5 | 0.993 | 幾乎確定相關 |

（以上是公式算出的對照值，不是模型輸出。）

---
### 5.2 套回例子

| 文件 | 分數（實測） | logit（由分數反推） | 排名 |
| :-- | --: | --: | :-- |
| B 副作用清單 | 0.9959 | 約 5.5 | 1 |
| C 和藥物 Y 類似 | 0.9953 | 約 5.4 | 2 |
| A 核准日期 | 0.4482 | 約 −0.2 | 3 |

- **B 和 C 的分數只差 0.0006，logit 卻差約 0.1**：sigmoid 在接近 1 的地方會把差距壓得很小。看 0.99 開頭的分數時，小數點後第四位的差距其實不算小。
- **三個分數加起來是 2.44，不是 1**：每一對**各自**做 sigmoid，不是三個一起分配 100%（那是 softmax）。所以分數代表「這一對有多相關」，不是「在這批裡占多少比例」。
- **只排序的話，sigmoid 可有可無**：sigmoid 不會改變大小順序，logit 大的分數一定也大。用 logit 排或用分數排，結果一樣。

---
## 6. 這個打分能力是怎麼學來的

整個模型（包括最後那層 linear head）會在標註好的資料上訓練，例如 MS MARCO：一堆「問題 + 相關段落」和「問題 + 不相關段落」的配對。

| 訓練方式 | 白話 | 常用的 loss |
| :-- | :-- | :-- |
| **Pointwise** | 一次看一對，答「相關 / 不相關」，當成是非題 | BCE（binary cross-entropy） |
| **Pairwise / listwise** | 同一個問題給好幾段，要求相關的那段分數比不相關的高 | margin loss、softmax cross-entropy |

訓練完，相關的配對會拿到高 logit，不相關的拿到低 logit。

所以分數沒有固定的「物理意義」。它只是模型學到的「這一對看起來有多像相關的那種」。

---
## 7. 在 reranking 裡怎麼用

### 7.1 程式長什麼樣（未實測）

```python
from sentence_transformers import CrossEncoder

model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
pairs = [(query, doc) for doc in candidates]   # candidates：retriever 撈回的 top-k
scores = model.predict(pairs)                   # 每一對跑一次模型，各得一個分數
reranked = [d for _, d in sorted(zip(scores, candidates), reverse=True)]
```

- `predict` 回傳的是 raw logit 還是已經 sigmoid 過的 0–1 分數，取決於模型設定（**未實測**）。只拿來排序的話兩者結果一樣（見 <u>Section 5.2</u>）。
- 實際跑過、有輸出的版本見 [02-retrieve-then-rerank-code.md](../02-retrieve-then-rerank-code.md)（FlashRank）。

---
### 7.2 使用時要注意

- **分數只適合比較同一個 query 底下的候選**。不同 query 的分數不能直接比；設固定門檻（例如「分數大於 0.9 才採用」）也不可靠。實測中，同一對 query + B 換一批候選一起送，分數就會在 0.910–0.946 之間浮動（[01](../01-cross-encoders-and-rerankers.md) <u>Section 3.3</u>，TinyBERT）。
- **成本跟候選數成正比**：k 個候選就要跑 k 次模型，而且不能像 bi-encoder 那樣把文件向量事先算好存起來。所以通常先用 retriever 撈 top 50–100，再交給 cross-encoder 精排。

---
## 8. 另一種做法：用 LLM 當 reranker

有些 reranker（例如部分 bge-reranker-v2、Qwen reranker）不是接一層 linear head，而是讓語言模型回答「這段文件和問題相關嗎？」，再看它回答 `yes` 的傾向有多強：取 `yes` token 的 logit，或 `yes` 相對於 `no` 的機率，當作分數。（引自模型說明，未實測。）

做法不同，但本質一樣：**整對輸入 → 一個數字 → 照數字排序**。
