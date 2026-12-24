---
title: Sub-Query Decomposition（子查詢拆解）
aliases: [sub-query decomposition, query decomposition, multi-query retrieval, bucket allocation, MMR]
tags: [rag, query-transformation, retrieval, reranking]
created: 2026-08-17
related:
  - "[[01-hyde]]"
  - "[[03-agentic-routing]]"
  - "[[01-cross-encoders-and-rerankers]]"
  - "[[01-context-window-management]]"
---
# Sub-Query Decomposition

> [!summary] TL;DR
> - 問題：多面向 / 比較型問題用**單一 embedding** 表示時，向量變成幾個概念的「平均」，最近鄰搜尋抓不到每個子問題的細節（single-vector bottleneck）。
> - 解法四步：**LLM 拆解**成獨立、已解析代名詞的子查詢 → **平行檢索** → **去重 + rerank + 截斷** → **結構化 prompt 合成答案並標註來源**。
> - 實測：3 個子查詢（0.3 / 0.5 / 0.8 s）循序 1.60 s，`asyncio.gather` 0.80 s，**總延遲等於最慢的那個**。
> - 實測 topic skew：所有候選放一起取 global top-4，結果是 3 個 Product A + 1 個 Product B。改用 **bucket allocation**（每個子查詢各取 top-2）才平衡，但**要用各自的子查詢打分**；照原筆記「用原始 query 打分」並把重疊 chunk 算進第一個 bucket，反而變成 1 A + 3 B。
> - 實測 MMR：3 句意思相同的「revenue grew 14%」中，similarity top-3 撈到 2 句重複；MMR（`lambda_mult=0.5`）改撈到一句 churn 的新資訊。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、langchain-core 1.6.11、FlashRank 0.2.10（`ms-marco-MiniLM-L-12-v2`）、fastembed 0.9.0（`BAAI/bge-small-en-v1.5`）。
> - 實測的部分：<u>Section 3</u> 平行檢索計時（用 `asyncio.sleep` 模擬延遲）、<u>Section 4</u> 去重 / global vs bucket / MMR。子查詢的檢索結果是**手寫的**，模擬 vector search 的輸出，重點在合併策略的行為。
> - **未實測**：<u>Section 2</u> 的 LLM 拆解（沒有 API key）、<u>Section 4.4</u> dynamic thresholding（原筆記只有標題，本篇補上的是設計說明）。

---
## 1. 問題：single-vector bottleneck

### 1.1 為什麼一個向量不夠

使用者問：

> *How does the revenue growth of Product A in 2024 compare to Product B's market share in Asia?*

對整句只產生一個 embedding：

- 向量變成四個概念的「平均」：*Product A*、*2024 revenue*、*Product B*、*Asia market share*。
- 最近鄰搜尋可能撈到同時提到 A 和 B 的 chunk，卻漏掉分散在不同文件 / 章節的具體財務數字或區域資料。

---
### 1.2 圖解：整個 lifecycle

用 <u>Section 4.3</u> 實測的例子走一遍：

```mermaid
flowchart LR
    Q["How does the revenue growth of Product A in 2024<br>compare to Product B's market share in Asia?"] --> P["Step 1 LLM 拆解"]
    P --> S1["Product A revenue growth 2024"] --> V1["撈到 5 個 chunk<br>（含 1 個講 Product B 28%）"]
    P --> S2["Product B market share Asia"] --> V2["撈到 3 個 chunk"]
    V1 --> M["Step 3<br>去重 8 → 7<br>每個 bucket 用自己的子查詢 rerank<br>各取 top-2"]
    V2 --> M
    M -->|"A 2 筆 + B 2 筆"| F["Step 4 合成<br>Product A's revenue grew by 14% [doc_12_p3],<br>Product B secured 28% across Asia [doc_45_p12]"]
```

- Step 2（平行檢索）就是中間兩條同時跑的線。
- 子查詢撈到的 chunk 是手寫的（見查證 callout）；去重和 rerank 的結果是實測。

---
## 2. Step 1：拆解（LLM router）

### 2.1 這一步在做什麼

拆解步驟同時是 intent parser 和 task planner：把非結構化、多面向的人類問題，轉成乾淨、機器可讀的「獨立搜尋意圖」陣列。

---
### 2.2 System prompt

> You are an expert query optimizer for a RAG search pipeline. Your task is to analyze a complex user query and decompose it into distinct, self-contained search queries. Rules: 1. Each sub-query must be standalone (resolve all implicit pronouns like "it", "they", "this company"). 2. Do not invent new facts not mentioned in the user query. 3. If the user query is already atomic/simple, return an array containing only the original query. 4. Output strict JSON matching the requested schema.

---
### 2.3 用 structured output 固定格式

```python
from pydantic import BaseModel, Field

class SubQueryPlan(BaseModel):
    reasoning: str = Field(description="Brief explanation of why the query was or was not split.")
    sub_queries: list[str] = Field(description="List of atomic, self-contained search strings.")
```

---
### 2.4 代名詞與 context 依賴

- Sub-query 1：`"Apple 2024 revenue"`
- Sub-query 2：`"its R&D budget"` ← 在 vector DB 會失敗，因為 `its` 沒有指涉對象

Router 必須明確改寫 coreference（指代），讓每個子查詢完全獨立：

- Sub-query 2（改寫後）：`"Apple 2024 R&D budget"`

---
## 3. Step 2：平行檢索

### 3.1 為什麼要平行

循序呼叫（等 Query 1、再等 Query 2、再等 Query 3）會把延遲疊加。平行執行讓總檢索時間等於**最慢的那個子查詢**。

---
### 3.2 Code

```python
import asyncio

async def fetch_vector_chunks(query: str, top_k: int = 5) -> list:
    embedding = await embedding_service.aembed_query(query)
    return await vector_db.asimilarity_search_by_vector(embedding, k=top_k)

async def run_parallel_retrieval(sub_queries: list[str]) -> dict[str, list]:
    tasks = [fetch_vector_chunks(q) for q in sub_queries]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    # 保留「哪個子查詢撈到哪些 chunk」的對應，並丟掉失敗的 task
    return {q: res for q, res in zip(sub_queries, results) if not isinstance(res, Exception)}
```

- `return_exceptions=True`：某個子查詢失敗時不會讓整個 `gather` 丟例外，而是把例外物件放進結果，後面再過濾掉。
- 回傳 `dict` 而不是攤平的 list：<u>Section 4.3</u> 的 bucket allocation 需要這個對應。

---
### 3.3 實測：循序 vs `gather`

```python
import asyncio, time

async def fake_search(q, delay):
    await asyncio.sleep(delay)
    return [f"{q}-chunk"]

async def timing():
    subs = [("q1", 0.3), ("q2", 0.5), ("q3", 0.8)]
    t = time.perf_counter()
    for q, d in subs:
        await fake_search(q, d)
    seq = time.perf_counter() - t
    t = time.perf_counter()
    await asyncio.gather(*(fake_search(q, d) for q, d in subs))
    print(f"sequential={seq:.2f}s  gather={time.perf_counter() - t:.2f}s")

asyncio.run(timing())
```

```text
sequential=1.60s  gather=0.80s
```

```mermaid
flowchart LR
    subgraph SEQ["循序：0.3 + 0.5 + 0.8 = 1.60 s"]
        a1["q1 0.3 s"] --> a2["q2 0.5 s"] --> a3["q3 0.8 s"]
    end
    subgraph PAR["asyncio.gather：取最大值 = 0.80 s"]
        b1["q1 0.3 s"]
        b2["q2 0.5 s"]
        b3["q3 0.8 s<br>最慢的這個決定總時間"]
    end
```

- 循序執行的總時間是三個相加（1.60 s），平行執行只看最慢的那一個（0.80 s）。
- 所以平行之後再想加速，要先處理 q3，縮短 q1、q2 沒有用。

---
## 4. Step 3：合併、去重、rerank

### 4.1 流程

```mermaid
flowchart TD
    R["兩個子查詢共 8 個 chunk<br>「Product B … 28% in 2024」兩邊都撈到"] --> D["1. SHA-256 去重 → 7 個"]
    D --> G["2a. Global<br>全部對原始 query rerank，取 top-4"]
    D --> B["2b. Bucket<br>每個 bucket 對自己的子查詢 rerank，各取 top-2"]
    G --> G2["A 3 筆 + B 1 筆 ❌<br>Product B 只剩一個數字"]
    B --> B2["A 2 筆 + B 2 筆 ✅"]
```

數字來自下面的實測；第三種寫法（bucket 但用原始 query 打分）的結果見「怎麼讀」的表。

---
### 4.2 去重策略

- **精確 ID / content hash**：相同 `chunk_id`，或相同的 MD5 / SHA-256 字串雜湊，直接丟掉。不同子查詢常撈到同一個 chunk（實測範例 8 → 7）。
- **語意去重（可選）**：兩個不同章節的 chunk cosine similarity > 90% 時只留一個，省 prompt 空間。（門檻是原筆記的設定，未實測。）

---
### 4.3 Topic skew 與 bucket allocation（實測）

---
#### 為什麼要注意

把所有子查詢的候選丟進同一個池子、取 global top-K，很容易被某個子主題洗版（context skew / topic imbalance）：那個子主題的 chunk 比較多、或和原始 query 字面更像，就會佔滿名額。

---
#### 實測 code

```python
import hashlib
from flashrank import Ranker, RerankRequest

original = "How does the revenue growth of Product A in 2024 compare to Product B's market share in Asia?"
sub_results = {
    "Product A revenue growth 2024": [
        "Product A revenue grew 14% in 2024, driven by enterprise renewals.",
        "Product A 2024 revenue reached $120M, up from $105M in 2023.",
        "Product A revenue growth in 2024 was strongest in Q4 at 19%.",
        "Product A pricing changes in 2024 contributed to revenue growth.",
        "Product B market share in Asia is estimated at 28% in 2024.",   # 兩個子查詢都撈到
    ],
    "Product B market share Asia": [
        "Product B market share in Asia is estimated at 28% in 2024.",
        "In Japan, Product B holds 35% share; in India, 12%.",
        "Product B's Asian market share rose 3 points after the Singapore launch.",
    ],
}

# 去重
flat = [c for cs in sub_results.values() for c in cs]
seen, pool = set(), []
for c in flat:
    h = hashlib.sha256(c.encode()).hexdigest()
    if h not in seen:
        seen.add(h); pool.append(c)
print(f"before dedup={len(flat)} after={len(pool)}")

rk = Ranker(model_name="ms-marco-MiniLM-L-12-v2", log_level="ERROR")
def rerank(q, chunks):
    res = rk.rerank(RerankRequest(query=q, passages=[{"id": i, "text": c} for i, c in enumerate(chunks)]))
    return [(r["text"], float(r["score"])) for r in res]

print("--- global top-4 (against ORIGINAL query) ---")
for t, s in rerank(original, pool)[:4]:
    print(f"  {s:.4f} {t}")

print("--- bucket top-2, naive (overlap chunk counted in first bucket) ---")
used = set()
for sq, chunks in sub_results.items():
    for t, s in [x for x in rerank(original, chunks) if x[0] not in used][:2]:
        used.add(t); print(f"  [{sq[:9]}] {s:.4f} {t}")

print("--- bucket top-2, each bucket scored against ITS OWN sub-query ---")
used = set()
for sq, chunks in sub_results.items():
    for t, s in [x for x in rerank(sq, chunks) if x[0] not in used][:2]:
        used.add(t); print(f"  [{sq[:9]}] {s:.4f} {t}")
```

---
#### 輸出

```text
before dedup=8 after=7
--- global top-4 (against ORIGINAL query) ---
  0.9979 Product B market share in Asia is estimated at 28% in 2024.
  0.9939 Product A revenue grew 14% in 2024, driven by enterprise renewals.
  0.9883 Product A revenue growth in 2024 was strongest in Q4 at 19%.
  0.9741 Product A 2024 revenue reached $120M, up from $105M in 2023.
--- bucket top-2, naive (overlap chunk counted in first bucket) ---
  [Product A] 0.9976 Product B market share in Asia is estimated at 28% in 2024.
  [Product A] 0.9938 Product A revenue grew 14% in 2024, driven by enterprise renewals.
  [Product B] 0.9544 Product B's Asian market share rose 3 points after the Singapore launch.
  [Product B] 0.9165 In Japan, Product B holds 35% share; in India, 12%.
--- bucket top-2, each bucket scored against ITS OWN sub-query ---
  [Product A] 0.9999 Product A revenue grew 14% in 2024, driven by enterprise renewals.
  [Product A] 0.9998 Product A revenue growth in 2024 was strongest in Q4 at 19%.
  [Product B] 0.9999 Product B market share in Asia is estimated at 28% in 2024.
  [Product B] 0.9998 Product B's Asian market share rose 3 points after the Singapore launch.
```

---
#### 怎麼讀

| 策略 | Product A | Product B | 問題 |
| :-- | :-- | :-- | :-- |
| Global top-4（原始 query 打分） | 3 | 1 | A 的 chunk 多，把 B 擠掉，B 只剩一個數字 |
| Bucket、原始 query 打分、重疊 chunk 歸第一個 bucket | 1 | 3 | B 的 chunk 佔走 A 的名額，skew 反過來 |
| Bucket、各自子查詢打分 | 2 | 2 | 平衡 |

> [!note] 和原筆記的差異
> 原筆記寫「rerank 時一律對**原始 query** 打分」。這在 global 排序時合理（衡量對整個問題的價值），但在 bucket 內挑選時，實測用原始 query 打分會讓「也提到另一個產品」的 chunk 在錯的 bucket 裡勝出。這個例子裡，**bucket 內用自己的子查詢打分**才得到平衡結果。這只是一個手寫範例，結論是**推論**層級，換資料要再量。

---
### 4.4 其他兩種對付 skew 的策略

---
#### MMR（Maximal Marginal Relevance）/ 多樣性 rerank

每次挑下一個 chunk 時，同時考慮「和 query 多相關」以及「和已挑選的 chunk 多重複」：

```text
MMR = argmax_{d ∈ 候選 − 已選} [ λ · sim(d, q) − (1 − λ) · max_{s ∈ 已選} sim(d, s) ]
```

LangChain 的 `lambda_mult` 就是 λ：1 = 只看相關度，0 = 只看多樣性。實測：

```python
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_community.embeddings import FastEmbedEmbeddings

docs = [Document(page_content=t) for t in [
    "Product A revenue grew 14% in 2024.",
    "In 2024, Product A's revenue increased by 14 percent.",
    "Product A saw 14% revenue growth during 2024.",
    "Product A churn fell to 3% in 2024 thanks to onboarding changes.",
    "Product A 2024 revenue growth was strongest in Q4.",
]]
vs = InMemoryVectorStore.from_documents(docs, FastEmbedEmbeddings(model_name="BAAI/bge-small-en-v1.5"))
q = "Product A revenue growth 2024"
for d in vs.similarity_search(q, k=3): print("sim:", d.page_content)
for d in vs.max_marginal_relevance_search(q, k=3, fetch_k=5, lambda_mult=0.5): print("mmr:", d.page_content)
```

```text
sim: Product A 2024 revenue growth was strongest in Q4.
sim: Product A revenue grew 14% in 2024.
sim: Product A saw 14% revenue growth during 2024.
mmr: Product A 2024 revenue growth was strongest in Q4.
mmr: Product A churn fell to 3% in 2024 thanks to onboarding changes.
mmr: Product A revenue grew 14% in 2024.
```

- similarity top-3 裡第 2、3 句講的是同一件事（14%），浪費一個名額。
- MMR 把其中一句換成 churn：和 query 的相關度較低，但帶來新資訊。
- 代價：MMR 也可能把「相關度低但不同」的 chunk 拉進來；λ 要依資料調。

---
#### Dynamic thresholding 與 fallback 警告（原筆記只有標題，以下為設計說明，未實測）

- 不用固定 top-K，而是只留 rerank 分數高於門檻的 chunk。
- 某個子查詢的 bucket **沒有任何 chunk 過門檻**時，不要硬塞低分 chunk，而是在 prompt 裡明確告訴 LLM「關於 X 沒有找到資料」，讓它回答時說明缺口，而不是用不相關的內容編答案。
- 門檻要保守：[reranking/01](../reranking/01-cross-encoders-and-rerankers.md) <u>Section 3.3</u> 實測同一對的分數會隨同批候選浮動。

---
## 5. Step 4：合成答案與 prompt 結構

### 5.1 Context block 版面

把檢索到的片段清楚分組放進 prompt，讓生成模型知道哪些 chunk 回答了問題的哪一部分，也方便 inline attribution：

```text
SYSTEM PROMPT:
You are an expert analytical assistant. Synthesize a precise answer to the
user's question using ONLY the retrieved context fragments below.

<retrieved_context>
  <chunk id="doc_12_p3">
    [Source: Q3_Report.pdf | Page 3]
    Product A achieved a 14% revenue growth rate in 2024...
  </chunk>
  <chunk id="doc_45_p12">
    [Source: Market_Analysis.pdf | Page 12]
    In the Asia region, Product B holds an estimated 28% market share...
  </chunk>
</retrieved_context>

USER QUESTION:
How does the revenue growth of Product A in 2024 compare to Product B's
market share in Asia?
```

---
### 5.2 Attribution

因為 chunk 來自不同子查詢，要求 LLM 把每個結論對應回 chunk ID：

*"Product A's revenue grew by 14% in 2024 [doc_12_p3], whereas Product B secured a 28% market share across Asia [doc_45_p12]."*

---
## Self-Test

1. 為什麼單一 embedding 處理比較型問題會失敗？
2. 拆解時為什麼一定要解析代名詞？
3. `asyncio.gather` 讓總延遲變成什麼？`return_exceptions=True` 的作用？
4. 實測 global top-4 出了什麼問題？bucket allocation 要注意什麼才平衡？
5. MMR 的 λ（`lambda_mult`）調高、調低分別偏向什麼？
6. 某個子查詢完全沒有好結果時，dynamic thresholding 建議怎麼處理？

<details>
<summary>答案</summary>

1. 向量變成多個概念的平均，最近鄰搜尋偏向「同時提到多個概念」的 chunk，漏掉每個子問題的具體細節。
2. 每個子查詢是獨立送進 vector DB 的，`its R&D budget` 裡的 `its` 沒有指涉對象，檢索會失敗。
3. 等於最慢的子查詢（實測 0.8 s vs 循序 1.6 s）。某個 task 失敗時不讓整個 gather 丟例外，把例外放進結果再過濾。
4. 3 個 A + 1 個 B，B 被擠掉（topic skew）。bucket 內要用各自的子查詢打分；用原始 query 打分、且重疊 chunk 歸到第一個 bucket，會變成 1 A + 3 B。
5. 調高偏向相關度（1 = 純 similarity），調低偏向多樣性。
6. 不要硬塞低分 chunk，在 prompt 裡明確說明該子主題沒有找到資料，讓 LLM 回答時指出缺口。

</details>
