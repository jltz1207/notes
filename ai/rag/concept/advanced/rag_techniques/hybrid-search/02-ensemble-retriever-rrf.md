---
title: EnsembleRetriever 與 Reciprocal Rank Fusion（RRF）
aliases: [EnsembleRetriever, RRF, reciprocal rank fusion, weighted RRF]
tags: [rag, retrieval, hybrid-search, langchain, rrf]
created: 2026-08-17
related:
  - "[[01-dense-vs-sparse-bm25]]"
  - "[[03-hybrid-code-example]]"
---
# EnsembleRetriever 與 RRF

> [!summary] TL;DR
> - `EnsembleRetriever`（LangChain）把多個 retriever 的結果用 **weighted Reciprocal Rank Fusion** 合併：`score(d) = Σ weight_r / (rank_r(d) + c)`，`c = 60`，rank 從 1 開始（**實測**原始碼 `langchain_classic/retrievers/ensemble.py`）。
> - RRF 只看**名次**、不看原始分數，所以 BM25 分數和 cosine similarity 尺度不同也能直接合併。兩邊都排前面的文件分數會加總，自然浮到最上面。
> - 它會去重、排序，但**不截斷**：兩邊各 4 筆 → 回傳 4–8 筆（實測 6 筆）。要固定筆數就在後面接 `RunnableLambda(lambda docs: docs[:top_k])`。
> - LangChain 1.x 要從 `langchain_classic.retrievers` import。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、langchain-core 1.6.11、langchain-classic 1.0.8。
> - <u>Section 2</u> 的範例用兩個回傳固定清單的假 retriever 實際跑過 `EnsembleRetriever`，順序與分數和手算一致。

---
## 1. 運作方式

### 1.1 為什麼用名次而不用分數

BM25 分數沒有上限（實測可以是 3.5），cosine similarity 落在 −1 到 1。直接把兩種分數加權相加，等於讓尺度大的那邊主導。RRF 改用**名次**，不同 retriever 的結果自然在同一個尺度上。

---
### 1.2 流程

用 <u>Section 2</u> 實測的例子（兩邊各 4 筆、權重 0.5 / 0.5）：

```mermaid
flowchart LR
    B["BM25 清單<br>1 A · 2 B · 3 C · 4 D"] --> RRF["weighted_reciprocal_rank()<br>每份文件加總 0.5 / (rank + 60)<br>A = 0.5/61 + 0.5/62"]
    D["Dense 清單<br>1 C · 2 A · 3 E · 4 F"] --> RRF
    RRF --> U["去重 + 依分數排序（不截斷）<br>A 0.01626 · C 0.01613 · B 0.00806<br>E 0.00794 · D 0.00781 · F 0.00781"]
    U -->|"接 [:4]"| T["A · C · B · E"]
```

- A、C 兩邊都有，分數加總後排前兩名；只出現在一邊的 B、E、D、F 分數約只有一半。
- `EnsembleRetriever` 本身回傳全部 6 筆，`[:4]` 是另外接的一步（<u>Section 2.3</u>）。

1. **平行執行**：query 送給 ensemble 裡的每個 retriever。
2. **RRF 計分**：看每份文件在各清單的名次，套公式：
   ```text
   RRF_score(d) = Σ_{r ∈ R} w_r / (rank_r(d) + c)
   ```
   - `rank_r(d)`：文件 d 在 retriever r 的名次（從 1 開始）。
   - `w_r`：retriever r 的權重。
   - `c = 60`：平滑常數，讓排名後段的文件不會被懲罰得太重，也讓第 1 名和第 2 名的差距不會太懸殊。
3. **統一排名**：在多個 retriever 都表現好（或在高權重 retriever 排很前面）的文件，最後排在最上面。

原始碼關鍵行（實測版本）：

```python
c: int = 60
...
for rank, doc in enumerate(doc_list, start=1):
    rrf_score[...] += weight / (rank + self.c)
```

---
## 2. 實測：`ensemble_retriever | RunnableLambda(lambda docs: docs[:top_k])`

### 2.1 範例設定

假設同一個 query，兩邊各回傳 4 筆（依 rank 1→4）：

- BM25：`[A, B, C, D]`
- Dense：`[C, A, E, F]`

---
### 2.2 Step 1：`ensemble_retriever.invoke(query)` 裡做了什麼

逐一算（`weight = 0.5`）：

| doc | 出現在哪些清單 | 算式 | score |
| :-- | :-- | :-- | :-- |
| A | BM25 rank 1、Dense rank 2 | 0.5/61 + 0.5/62 | 0.01626 |
| C | BM25 rank 3、Dense rank 1 | 0.5/63 + 0.5/61 | 0.01613 |
| B | 只在 BM25 rank 2 | 0.5/62 | 0.00806 |
| E | 只在 Dense rank 3 | 0.5/63 | 0.00794 |
| D | 只在 BM25 rank 4 | 0.5/64 | 0.00781 |
| F | 只在 Dense rank 4 | 0.5/64 | 0.00781 |

`weighted_reciprocal_rank()` 把兩份清單去重（同一份文件在兩邊都出現時分數**加總**，所以 A、C 最高，這正是 hybrid 想要的：兩種方法都認同的文件排前面），依分數由高到低排序，**但不截斷**，6 筆 unique 文件全部回傳。

D 和 F 同分時，D 在前：去重時保留的是「先出現」的順序（BM25 清單在前），再做穩定排序（**推論**自原始碼的 `unique_by_key` + `sorted`，和實測結果一致）。

---
### 2.3 Step 2：`RunnableLambda(lambda docs: docs[:top_k])`

LCEL 的 `|` 把上一步的輸出整包當作下一步的輸入，所以 `RunnableLambda` 收到的 `docs` 就是上面那 6 筆排好序的清單：

```text
docs[:4] → [A, C, B, E]     ← 只留 RRF 分數最高的 4 筆，D、F 被丟掉
```

---
### 2.4 驗證 code 與輸出

```python
from typing import List
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.runnables import RunnableLambda
from langchain_classic.retrievers import EnsembleRetriever

class Fixed(BaseRetriever):
    """回傳固定清單的假 retriever，用來驗證 RRF。"""
    ids: List[str]
    def _get_relevant_documents(self, query, *, run_manager=None):
        return [Document(page_content=i) for i in self.ids]

bm25 = Fixed(ids=["A", "B", "C", "D"])
dense = Fixed(ids=["C", "A", "E", "F"])
ens = EnsembleRetriever(retrievers=[bm25, dense], weights=[0.5, 0.5])
print("ensemble:", [d.page_content for d in ens.invoke("q")])

top_k = 4
chain = ens | RunnableLambda(lambda docs: docs[:top_k])
print("top_k:", [d.page_content for d in chain.invoke("q")])
```

```text
ensemble: ['A', 'C', 'B', 'E', 'D', 'F']
top_k: ['A', 'C', 'B', 'E']
```

---
## 3. 為什麼要接 `[:top_k]`，而且很便宜

### 3.1 理由

- `docs[:top_k]` 是純記憶體切片，不會多打一次向量庫或重算 BM25：`ensemble_retriever` 已經把檢索做完，這一步只是決定留幾筆。
- `weighted_reciprocal_rank()` 回傳前已經照 RRF 分數排好，所以 `[:top_k]` 拿到的一定是分數最高的前 `top_k` 筆，不是隨便截斷。
- 沒有這一步，呼叫端拿到的筆數會隨 query 浮動：兩邊重疊多就接近 `top_k`，重疊少就接近 `2 × top_k`。

---
### 3.2 在專案中的用法（原筆記的情境）

原筆記來自某個專案的 `get_retriever(self, user_id, knowledge_base_id, top_k=4)`：

- `top_k` 由這個方法的參數 closure 進 lambda。每次呼叫 `get_retriever()` 都是獨立的區域變數，不會有 lambda 在迴圈裡常見的 late binding 問題。
- 專案裡另一個 `BasicRetriever` 實作保證回傳 ≤ `top_k` 筆；加上 `[:top_k]` 後，兩個 `RetrieverFactory` 實作對同一個參數的契約才一致。

---
## Self-Test

1. RRF 為什麼比「把 BM25 分數和 cosine similarity 加權相加」更適合 hybrid search？
2. `c = 60` 的作用是什麼？
3. 兩個 retriever 各回傳 4 筆時，`EnsembleRetriever` 會回傳幾筆？
4. A 在 BM25 第 1、Dense 第 2；C 在 BM25 第 3、Dense 第 1。誰的 RRF 分數高？
5. `[:top_k]` 會不會讓結果變成「隨機截斷」？

<details>
<summary>答案</summary>

1. 兩種分數尺度不同（BM25 無上限、cosine 在 −1 到 1），直接相加會被尺度大的主導；RRF 只看名次，尺度一致。
2. 平滑常數：拉近前後名次的分數差距，避免第 1 名壓倒性領先、也不過度懲罰後段名次。
3. 4–8 筆，取決於重疊程度（範例重疊 2 筆 → 6 筆）。`EnsembleRetriever` 不截斷。
4. A：0.5/61 + 0.5/62 = 0.01626；C：0.5/63 + 0.5/61 = 0.01613。A 較高。
5. 不會。回傳前已依 RRF 分數排序，切片拿到的就是分數最高的前 `top_k` 筆。

</details>
