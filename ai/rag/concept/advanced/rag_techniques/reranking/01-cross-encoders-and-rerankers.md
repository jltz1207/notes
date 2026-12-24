---
title: Retrieve-Then-Rerank — cross-encoder 與 reranker
aliases: [reranking, cross-encoder, bi-encoder, retrieve-then-rerank]
tags: [rag, retrieval, reranking, cross-encoder, good-practice]
created: 2026-08-17
related:
  - "[[02-retrieve-then-rerank-code]]"
  - "[[01-dense-vs-sparse-bm25]]"
  - "[[03-when-to-use]]"
---
# Retrieve-Then-Rerank `[Good Practice]`

> [!summary] TL;DR
> - **Reranker** 是 pipeline 裡的一個「功能步驟」：把第一階段撈回的候選（約 30–50 筆）重新打分、排序，留下 top 3–5。**Cross-encoder** 是一種「模型架構」：query 和 document 一起進 transformer。現代 reranker 多半是 cross-encoder，但也可以用 LLM、ColBERT 或規則。
> - Bi-encoder（vector search）分開編碼 query 和文件，可以預先算好、毫秒級搜尋，但兩者從頭到尾沒有互相 attend；cross-encoder 每一對都要在查詢時跑一次完整 transformer，慢但準。
> - Cross-encoder 輸出的是**每一對各自的 logit**，常見做法是對每個 logit 做 **sigmoid** 得到 0–1 分數；各分數**不會加總為 1**（實測 3 筆總和 2.67）。原筆記寫「softmax」不正確。
> - 實測 medication 範例：三個 FlashRank 模型裡，**兩個把「副作用類似藥物 Y」（C）排在真正列出副作用的 B 之前**。reranker 也會錯，小模型尤其要先在自己的資料上驗證。
> - 實測細節：同一對的分數會隨同批候選小幅浮動（0.910–0.946），不要當成跨 request 的絕對門檻；`Ranker.rerank()` 會就地重排傳入的 list。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、FlashRank 0.2.10（onnxruntime 1.31.0）。
> - <u>Section 3</u> 的 rerank 分數來自實測；原筆記的分數（B 0.94、A 0.31、C 0.28）是示意數字，已替換。
> - sigmoid 對照 `flashrank/Ranker.py` 原始碼：`scores = 1 / (1 + np.exp(-logits.flatten()))`。其他廠商（Cohere 等）的正規化方式**未查證**。

---
## 1. Cross-encoder vs reranker

### 1.1 兩個詞在講不同層次

- **Cross-encoder 是架構（怎麼運作）**：兩個輸入（query + document）一起送進 transformer，每個 token 都能透過 full self-attention 互相作用。
- **Reranker 是功能（做什麼）**：搜尋 pipeline 裡的一步，接收既有清單，依相關度重新排序。

---
### 1.2 關係：多數 reranker 是 cross-encoder，但不是全部

Cohere Rerank、bge-reranker-v2、mxbai-rerank 這些模型底層都是 cross-encoder（原筆記說「95% 的情況」，是經驗說法）。其他做法：

- **LLM-as-a-reranker**：把 query 和候選交給 decoder-only LLM，請它排序或挑出最好的 chunk。
- **Late-interaction 模型（ColBERT）**：用 multi-vector 表示，在 rerank 階段做輕量的 token 級比對，介於 bi-encoder 和 cross-encoder 之間。
- **規則 / 啟發式 reranker**：用 metadata、時間新舊、BM25 keyword 分數去調整初步 vector search 的分數。

| 名詞 | 指的是 | 比喻 |
| :-- | :-- | :-- |
| Retrieve-Then-Rerank | **完整兩步架構**：1. 撈 top ~30（retrieval）2. 重排到 top 3（reranking） | 整個招聘流程（HR 篩履歷 + 技術面試） |
| Reranking | **只有第 2 步**：把 30 個候選用 cross-encoder 重新打分 | 只有技術面試那一關 |

---
## 2. Bi-encoder vs Cross-encoder

### 2.1 圖解

用 <u>Section 3</u> 的 query 和文件 B 對照兩種架構：

```mermaid
flowchart LR
    subgraph BI["Bi-encoder（vector search）"]
        Q1["Query<br>What are the core side effects<br>of medication X?"] --> E1["Encoder"] --> V1["query 向量<br>查詢時才算"]
        D1["Doc B<br>Patients taking medication X frequently<br>report nausea, dizziness, and headaches."] --> E2["Encoder"] --> V2["Doc B 向量<br>ingestion 時算好、存進 vector DB"]
        V1 --> COS["cosine(query, Doc B)<br>兩邊從頭到尾沒有互相看到"]
        V2 --> COS
    end
    subgraph CE["Cross-encoder（reranker）"]
        P["[CLS] What are the core side effects of medication X?<br>[SEP] Patients taking medication X frequently report … [SEP]"] --> T["Transformer<br>side effects 可以直接 attend 到 nausea, dizziness"] --> L["logit → sigmoid<br>MiniLM-L-12 給 Doc B：0.9959"]
    end
```

- 左邊 Doc B 的向量可以事先算好，所以快；右邊每來一個 query 就要把「query + Doc B」整組重跑一次。
- 0.9959 是 <u>Section 3.3</u> 的實測分數。

---
### 2.2 Bi-encoder

- **怎麼比**：query 和 document 分開送進 encoder，算兩個向量的距離（cosine similarity）。
- **優點**：可以事先把數百萬份文件轉成向量存進 vector DB，搜尋只要毫秒。
- **缺點**：編碼時 query 和 document 互相「看不到」，會漏掉細微關係、複雜邏輯、精確的 token 對齊。

---
### 2.3 Cross-encoder

- **怎麼比**：query 和 document 當作**一對**同時送進 transformer，不產生可以存進資料庫的獨立向量。
- **優點**：query 的每個字都能直接 attend 到 document 的每個字，能抓到上下文細節、否定語氣、精確 keyword、條件關係。
- **缺點**：運算昂貴，無法預先計算，每一對 query-document 都要在查詢當下算一次。

| 特性 | Bi-encoder（vector search） | Cross-encoder（reranker） |
| :-- | :-- | :-- |
| 輸入 | query、document 分開編碼 | query、document 一起編碼 |
| 輸出 | dense vector（embedding） | 每一對一個相關度分數（logit，常經 sigmoid 轉成 0–1） |
| 預先計算 | 可以（embedding 存在 vector DB） | 不行（查詢時才算） |
| 速度 | 極快（數百萬筆中毫秒級查詢） | 較慢（每對都要完整 transformer forward） |
| 精準度 | 中 / 高 | 很高 |
| 用在 | 從數百萬筆篩到 ~30–50 | 把 ~30–50 筆排到 top 3–5 |

---
## 3. 實測：Retrieve-then-rerank 走一遍

### 3.1 Step 1：初步 dense retrieval

- **輸入**：query「What are the core side effects of medication X?」，vector DB 有 10,000 個 chunk。
- **處理**：用 bi-encoder 產生 query embedding，和所有文件算 cosine similarity，取 top 3。
- **輸出**（示意，非實測）：
  - A：「Medication X was approved in 2021 for treating severe hypertension.」
  - B：「Patients taking medication X frequently report nausea, dizziness, and headaches.」
  - C：「Medication X shows side effects similar to medication Y, which causes mild fatigue.」

---
### 3.2 Step 2：cross-encoder 成對處理

模型把「query + 一份文件」當成**同一段文字**讀完，再給這一對打一個分數。

**1. 串成一段**：3 個候選就組出 3 段輸入，各自打分。

```text
[CLS] What are the core side effects of medication X? [SEP] Medication X was approved in 2021 ... [SEP]
[CLS] What are the core side effects of medication X? [SEP] Patients taking medication X frequently report nausea ... [SEP]
[CLS] What are the core side effects of medication X? [SEP] Medication X shows side effects similar to ... [SEP]
```

- `[SEP]`：分隔 token，標示 query 和文件的結尾。
- `[CLS]`：開頭的特殊 token，BERT 類模型通常用它最後的向量來算分數。

**2. 每一層都做 full self-attention**：query 和文件的 token 可以互相 attend。

- query 的 `side effects` 可以直接 attend 到 B 的 `nausea`、`dizziness`，即使 B 沒有出現「side effects」這個詞。
- 代價：30 個候選就要算 30 對，query 一換就要全部重算。

**3. 輸出 logit**：每一對一個**未正規化**的原始分數，可以是任何實數，越大越相關。

| 文件 | logit（由 sigmoid 分數反推，近似值，算法見下方） | sigmoid 後（MiniLM-L-12 實測，見 <u>Section 3.3</u>） |
| :-- | :-- | :-- |
| B | 5.49 | 0.9959 |
| C | 5.36 | 0.9953 |
| A | -0.21 | 0.4482 |

- 「未正規化」指還沒做 sigmoid。sigmoid 只把數字壓到 0–1，**不會改變排序**。

<br/>

> **logit 怎麼從分數反推**：FlashRank 只回傳 sigmoid 後的分數 `p`，所以把 sigmoid 反過來算。
>
> - sigmoid：`p = 1 / (1 + e^(-logit))`
> - 反過來：`logit = ln(p / (1 - p))`
>
> 代入三筆實測分數：
>
> - B：`ln(0.9959 / (1 - 0.9959)) = ln(0.9959 / 0.0041) = ln(242.9024) = 5.49`
> - C：`ln(0.9953 / (1 - 0.9953)) = ln(0.9953 / 0.0047) = ln(211.7660) = 5.36`
> - A：`ln(0.4482 / (1 - 0.4482)) = ln(0.4482 / 0.5518) = ln(0.8123) = -0.21`
>
> - **正負號**：`p` 大於 0.5 時 logit 是正的，小於 0.5 時是負的，所以只有 A 是負數。
> - **為什麼是近似值**：分數只印到小數第 4 位。B 的 0.9959 實際在 0.99585–0.99595 之間，對應的 logit 是 5.48–5.51。
> - 這三個 logit 是算出來的，不是直接從模型讀出來的。

<br/>

> **為什麼是 self-attention，不是 cross-attention？**
>
> - **Self-attention**：同一個序列內的 token 互相看。query 和文件已經串成一個序列，所以 cross-encoder 用的是這種。
> - **Cross-attention**：一個序列去看**另一個**序列，例如 encoder-decoder 裡 decoder 看 encoder 的輸出。
>
> Cross-encoder 的「cross」指 query 和文件一起編碼，不是指 cross-attention。

---
### 3.3 Step 3：正規化與重排（實測）

```python
from flashrank import Ranker, RerankRequest

q = "What are the core side effects of medication X?"
P = {
    "A": "Medication X was approved in 2021 for treating severe hypertension.",
    "B": "Patients taking medication X frequently report nausea, dizziness, and headaches.",
    "C": "Medication X shows side effects similar to medication Y, which causes mild fatigue."}
for m in ["ms-marco-TinyBERT-L-2-v2", "ms-marco-MultiBERT-L-12", "ms-marco-MiniLM-L-12-v2"]:
    passages = [{"id": k, "text": t} for k, t in P.items()]   # 每次重建：rerank() 會就地重排 list
    res = Ranker(model_name=m, log_level="ERROR").rerank(RerankRequest(query=q, passages=passages))
    print(f"{m:26}", [(r["id"], round(float(r["score"]), 4)) for r in res])
```

```text
ms-marco-TinyBERT-L-2-v2   [('C', 0.9981), ('B', 0.9101), ('A', 0.7612)]
ms-marco-MultiBERT-L-12    [('C', 0.9989), ('B', 0.9827), ('A', 0.0063)]
ms-marco-MiniLM-L-12-v2    [('B', 0.9959), ('C', 0.9953), ('A', 0.4482)]
```

- 三個模型都把 A（核准日期，沒講副作用）排最後。
- **只有 MiniLM-L-12 把 B 排第一**，而且和 C 只差 0.0006。C 字面上有「side effects」，模型容易被字面重疊吸引；但 C 講的是藥物 Y 的副作用。
- 分數加總不是 1（TinyBERT：0.9981 + 0.9101 + 0.7612 = 2.67）。每一對各自做 sigmoid，不是對整份清單做 softmax。

再用 TinyBERT 換不同的候選組合送同一個 B（**實測**）：

```text
['A', 'B', 'C'] → B 0.9101
['A', 'B']      → B 0.9458, A 0.7343
['B']           → B 0.916
['C', 'B']      → B 0.9366
```

- 只有一筆時分數 0.916 也不是 1，再次確認不是 softmax。
- 但**同一對的分數會隨同批的其他候選小幅浮動**（0.910–0.946）。原因**未查證**（推測和 batch padding 有關）；實務上不要把 reranker 分數當成跨 request 可比較的絕對門檻。
- 另一個實測發現：`Ranker.rerank()` 會**就地重排**傳進去的 `passages` list（呼叫前 `['A','B','C']`，呼叫後變成 `['C','B','A']`）。之後若再用索引切這個 list，拿到的已經不是原本的順序。

> [!note] 和原筆記的差異
> - 原筆記寫「用 softmax 把 logits 正規化成 0–1 再排序」。softmax 會讓分數加總為 1，和原筆記自己的數字（0.94 + 0.31 + 0.28 = 1.53）也不符。FlashRank 原始碼對單一 logit 輸出做 sigmoid。
> - 原筆記假設 reranker 一定會把 B 排第一。實測三個模型中只有一個做到，而且差距極小。

---
### 3.4 Step 4：取 top-N 給 LLM

- 依重排後的清單和預設的 N（例如 N=1）截斷，只把最高分的 chunk 放進 LLM 的 context window。

```mermaid
flowchart LR
    S1["Step 1 dense top 3<br>A 核准日期<br>B 副作用清單（正解）<br>C 和藥物 Y 類似"] --> M1["TinyBERT-L-2<br>C 0.9981 · B 0.9101 · A 0.7612"]
    S1 --> M2["MultiBERT-L-12<br>C 0.9989 · B 0.9827 · A 0.0063"]
    S1 --> M3["MiniLM-L-12<br>B 0.9959 · C 0.9953 · A 0.4482"]
    M1 -->|"N=1"| W1["送進 LLM：C ❌"]
    M2 -->|"N=1"| W2["送進 LLM：C ❌"]
    M3 -->|"N=1"| W3["送進 LLM：B ✅"]
```

- 以這個例子，若用 TinyBERT 或 MultiBERT，N=1 會把**錯的** chunk（C）送進去；N=2 才保險。**推論**：rerank 後的 top-N 不要設得太緊，或至少在自己的資料上量過再決定。

---
## Self-Test

1. Cross-encoder 和 reranker 分別是什麼層次的概念？
2. 為什麼 bi-encoder 可以預先計算，cross-encoder 不行？
3. Cross-encoder 的分數通常怎麼正規化？怎麼從實測輸出判斷不是 softmax？
4. 實測裡為什麼有模型把 C 排在 B 前面？這對 top-N 的設定有什麼啟示？
5. 除了 cross-encoder，還有哪三種 reranker 做法？

<details>
<summary>答案</summary>

1. Cross-encoder 是模型架構（query + document 一起進 transformer）；reranker 是 pipeline 的功能步驟（重新排序候選）。
2. Bi-encoder 的文件向量和 query 無關，可以事先算好存起來；cross-encoder 的分數取決於「這個 query + 這份文件」的組合，只能在查詢時算。
3. 對每一對的 logit 做 sigmoid。實測三筆分數總和 2.67 ≠ 1，只送一筆時分數是 0.916 而不是 1。
4. C 字面上有「side effects」，和 query 字面重疊高，模型被吸引；但它講的是藥物 Y。top-N 設太小（如 1）可能把錯的 chunk 送進 LLM，要在自己的資料上驗證。
5. LLM-as-a-reranker、late-interaction（ColBERT）、規則 / 啟發式（metadata、時間、BM25 分數）。

</details>
