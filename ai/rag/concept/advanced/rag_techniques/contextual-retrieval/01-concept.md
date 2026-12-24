---
title: Contextual Retrieval（ingestion 時注入 context）
aliases: [contextual retrieval, context injection, contextual embeddings, contextual BM25]
tags: [rag, ingestion, contextual-retrieval, bm25, embedding, good-practice]
created: 2026-08-17
related:
  - "[[02-code-example]]"
  - "[[03-when-to-use]]"
  - "[[01-dense-vs-sparse-bm25]]"
---
# Contextual Retrieval `[Good Practice]`

> [!summary] TL;DR
> - 問題：文件切成 chunk 之後，chunk 失去全文 context。「The company's revenue grew by 18% in Q2」單獨看，embedding 和 BM25 都不知道是哪家公司、哪一年。
> - 解法：在 embedding / 建索引**之前**，用一個便宜的 LLM 看「全文 + 這個 chunk」，產生一段簡短 context（Anthropic 原文：通常 50–100 tokens），prepend 到 chunk 前面，再拿合併後的字串去建 **dense 與 BM25 兩種索引**。
> - Anthropic 公布的數字（top-20 retrieval failure rate，1 − recall@20）：baseline 5.7% → contextual embeddings 3.7%（−35%）→ 再加 contextual BM25 2.9%（−49%）→ 再加 rerank 1.9%（−67%）。（引自官方 blog，未實測）
> - 實測（BM25 部分）：兩家公司都有「Operating margins for this segment …」，原始 chunk 對 `ACME operating margins` 打出**同分 2.21**；加上 context 後 ACME 的 chunk 3.335 > Globex 2.497。
> - 和 multi-vector 的差別：contextual retrieval 改寫 chunk 文字本身；multi-vector 不改原文，而是為同一份內容建多個向量。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、langchain-community 0.4.2、rank-bm25 0.2.2。
> - 數字來源：Anthropic〈Introducing Contextual Retrieval〉<https://www.anthropic.com/news/contextual-retrieval>（2026-10-16 讀取）。
> - BM25 對照實驗是實測；LLM 產生 context 的部分**沒有實測**（環境沒有 API key），見 [02-code-example.md](02-code-example.md)。

---
## 1. 問題：chunk 失去全文 context

### 1.1 為什麼要注意

標準 RAG 把多頁文件切成獨立 chunk（例如 500 tokens 一塊）。Chunk #47 寫「The company's revenue grew by 18% in Q2」，但公司名稱只出現在第一頁。結果：

- **Embedding**：向量裡沒有「ACME」「2025」這些語意，query 問「ACME 2025 Q2 營收」時距離不夠近。
- **BM25**：chunk 裡根本沒有 `ACME` 這個 token，keyword 比對分數是 0。

---
### 1.2 圖解：兩家公司的 chunk 長得一模一樣

ACME 和 Globex 的年報各有一段「Operating margins for this segment …」。切成 chunk 後，公司名留在第一頁，chunk 裡只剩數字：

```mermaid
flowchart LR
    subgraph DA["ACME Corp FY2025 年報"]
        A1["p.1 ACME Corp<br>Cloud Infrastructure division"]
        A5["chunk：Operating margins for this segment<br>improved to 28.4%"]
    end
    subgraph DG["Globex FY2025 年報"]
        G1["p.1 Globex<br>Retail division"]
        G5["chunk：Operating margins for this segment<br>fell to 12.1%"]
    end
    Q["Query<br>ACME operating margins"]
    Q -->|"BM25 2.21"| A5
    Q -->|"BM25 2.21（同分）"| G5
    A1 ~~~ A5
    G1 ~~~ G5
```

- `acme` 只出現在 p.1，兩個 chunk 都對不到；剩下的 `operating`、`margins` 兩邊一樣，所以**同分**（實測，code 見 <u>Section 3.2</u>）。
- 使用者問的是 ACME，卻有一半機率拿到 Globex 的 12.1%。

---
### 1.3 和 multi-vector 的關係

兩者要解的是同一個問題：**怎麼在保留高層語意的同時，維持精準檢索**。差別在介入的位置：

| | Contextual Retrieval（context injection） | Multi-vector |
| :-- | :-- | :-- |
| 改什麼 | 在 embedding / 建索引前**改寫 chunk 文字**，把全文 context 烤進去 | **不改原文**，為同一個 chunk / 文件建多個表示向量（摘要、假設問題、子 chunk） |
| 索引與回傳內容 | 同一份文字（也可另存 raw chunk，見 [02-code-example.md](02-code-example.md) <u>Section 3</u>） | 索引用的向量和回傳給 LLM 的內容解耦 |

---
## 2. 架構

### 2.1 圖解：Ingestion（每個 chunk 只做一次）

用 ACME 的 margin chunk 走一遍：

```mermaid
flowchart TD
    D["① 全文<br>ACME Corp FY2025 Financial Performance Report"]
    D -->|"切 chunk"| C["② Raw chunk<br>Operating margins for this segment<br>improved to 28.4% ..."]
    D -->|"整份放進 document 欄位"| P["③ LLM prompt（便宜的模型，如 Haiku）<br>document 欄位 = 全文<br>chunk 欄位 = 這個 chunk<br>「請說明這個 chunk 在全文中的位置」"]
    C -->|"放進 chunk 欄位"| P
    P -->|"產生 50–100 tokens"| G["④ Generated context<br>This chunk is from ACME Corp's FY2025 report,<br>describing the Cloud Infrastructure division."]
    G -->|"放在前面"| M["⑤ Contextualized chunk<br>[Context: ...ACME Corp ... Cloud Infrastructure...]<br>Operating margins for this segment improved to 28.4% ..."]
    C -->|"原文接在後面"| M
    M -->|"embedding"| E[("Dense index")]
    M -->|"tokenize"| B[("BM25 index")]
```

- ③ 是唯一的 LLM 步驟，prompt 原文見 <u>Section 4.1</u>。
- ⑤ 是**永久改寫**後的索引內容：dense 和 BM25 兩個索引吃的都是這一整串，不是 ② 的原文。

---
### 2.2 圖解：Query time（和一般 hybrid search 一樣）

```mermaid
flowchart LR
    Q["Query<br>ACME operating margins"] --> E[("Dense index")]
    Q --> B[("BM25 index")]
    E -->|"語意相近的 chunk"| F["RRF 合併"]
    B -->|"keyword 命中的 chunk"| F
    F -->|"可選"| R["Rerank"]
    R --> L["LLM"]
```

- 查詢端**完全不用改**，也不會多一次 LLM 呼叫；額外成本都在 ingestion。
- 合併方式見 [hybrid-search/02](../hybrid-search/02-ensemble-retriever-rrf.md)，rerank 見 [reranking/01](../reranking/01-cross-encoders-and-rerankers.md)。

---
## 3. 為什麼兩種索引都要吃「合併後的字串」

### 3.1 BM25 需要合併字串

- 需要 **prepended context** 提供 chunk 本身缺少的專有名詞和 keyword（`ACME Corp`、`2025`、`Q3`）。
- 需要 **原始 chunk** 提供具體數字和局部用詞（`28.4%`、`operating margins`）。

使用者搜 `ACME operating margins` 時，query 的每個 token 會落在合併字串的不同部分，BM25 把它們的分數加總：

```mermaid
flowchart LR
    subgraph QT["Query tokens"]
        q1["acme"]
        q2["operating"]
        q3["margins"]
    end
    subgraph CC["Contextualized chunk"]
        H["Context header<br>[Context: ACME Corp FY2025 report,<br>Cloud Infrastructure division margins.]"]
        R["Raw chunk<br>Operating margins for this segment<br>improved to 28.4% ..."]
    end
    q1 -->|"只在 header 命中"| H
    q2 -->|"只在原文命中"| R
    q3 --> R
    q3 -.->|"header 也有"| H
```

- 拿掉 header：`acme` 對不到，回到 <u>Section 1.2</u> 同分的情況。
- 拿掉原文：`operating` 對不到，`28.4%` 這種具體數字也不見了。

---
### 3.2 實測：同樣的句子，不同公司

```python
from langchain_community.retrievers import BM25Retriever

raw = [
    "Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.",   # ACME
    "Operating margins for this segment fell to 12.1%, down 80 basis points year-over-year.",      # Globex
    "The primary driver behind this growth was the enterprise adoption of the Kubernetes AutoScaler tool.",  # ACME
]
ctx = [
    "[Context: ACME Corp FY2025 report, Cloud Infrastructure division margins.]\n" + raw[0],
    "[Context: Globex FY2025 report, Retail division margins.]\n" + raw[1],
    "[Context: ACME Corp FY2025 report, driver of Cloud Infrastructure growth.]\n" + raw[2],
]
filler = [f"Unrelated note {i} about office logistics and team lunch schedules." for i in range(7)]
def tok(t): return t.lower().replace(",", " ").replace(".", " ").replace(":", " ").replace("[", " ").replace("]", " ").split()
q = tok("ACME operating margins")
for name, texts in [("raw", raw), ("contextual", ctx)]:
    r = BM25Retriever.from_texts(texts + filler, preprocess_func=tok)
    print(f"{name:10} scores:", [round(float(x), 3) for x in r.vectorizer.get_scores(q)][:3])
```

```text
raw        scores: [2.21, 2.21, 0.0]
contextual scores: [3.335, 2.497, 0.9]
```

```mermaid
flowchart LR
    subgraph RAW["Raw chunk"]
        RA["ACME margin<br>2.21"]
        RG["Globex margin<br>2.21"]
        RD["ACME growth driver<br>0.0"]
    end
    subgraph CTX["Contextualized chunk"]
        CA["ACME margin<br>3.335 ✅ 第一名"]
        CG["Globex margin<br>2.497"]
        CD["ACME growth driver<br>0.9"]
    end
    RA -->|"+1.125（多了 acme）"| CA
    RG -->|"+0.287"| CG
    RD -->|"+0.9（只靠 acme）"| CD
```

- **raw**：ACME 和 Globex 的 margin chunk 同分（2.21）。BM25 無從分辨，因為兩個 chunk 都沒有公司名。
- **contextual**：ACME margin chunk 拿到最高分；第三個 ACME chunk 雖然沒提 margin，也因為 `acme` 拿到 0.9。
- 逐個 token 拆分（**實測**，`get_scores([token])`）：

  | chunk | `acme` | `operating` | `margins` | 合計 |
  | :-- | --: | --: | --: | --: |
  | ACME margin | 0.945 | 0.945 | 1.444 | 3.335 |
  | Globex margin | 0.0 | 0.995 | 1.502 | 2.497 |

- Globex 也多了 0.287，原因是它的 header 也有 `margins`（tf 從 1 變成 2）。把 Globex header 的 `margins` 拿掉再測，Globex 變成 2.036，比 raw 還低。**context 寫了哪些字會直接影響 BM25 分數**，不只影響目標 chunk。

> [!note] 實驗設計的細節
> - context 字串是手寫的，用來模擬 LLM 輸出；重點是 BM25 的行為，不是 LLM 的品質。
> - 加了 7 筆無關的 `filler`、自訂 `tok` 做小寫和去標點。第一次只用 3 筆文件、預設 tokenizer 時，分數出現負數：`rank_bm25` 的 IDF 在「出現在超過一半文件」的 term 上會變負（見 [hybrid-search/01](../hybrid-search/01-dense-vs-sparse-bm25.md) <u>Section 4</u>），而且 LangChain 預設 tokenizer 大小寫敏感。**玩具規模的 BM25 實驗要注意語料大小。**
> - 推論：context 帶進來的 keyword 主要幫助**區分不同文件**；同一份文件的所有 chunk 都會有同樣的公司名，它對「同文件內哪個 chunk 最相關」幫助有限，那部分仍靠原文。

---
### 3.3 Embedding 需要合併字串

Embedding model 用 self-attention 理解字詞之間的關係：

- 只 embed 原始 chunk → 向量缺少全文主題（semantic drift）。
- 只 embed context 摘要 → 丟掉 chunk 裡的具體細節。
- **embed 合併字串** → transformer 會計算 context 和 chunk 文字**之間**的 attention，產生一個代表「這份文件主題下的這些具體細節」的向量。

（這一段是原理說明，**未做 embedding 對照實驗**。）

---
## 4. 範例：prompt 與輸出

### 4.1 Prompt template

Anthropic 原文使用的 prompt（搭配 Claude 3 Haiku）：

```text
<document>
{{WHOLE_DOCUMENT}}
</document>
Here is the chunk we want to situate within the whole document
<chunk>
{{CHUNK_CONTENT}}
</chunk>
Please give a short succinct context to situate this chunk within the overall document for the purposes of improving search retrieval of the chunk. Answer only with the succinct context and nothing else.
```

---
### 4.2 產生的 context 與最終索引文字

以 [02-code-example.md](02-code-example.md) 的 ACME 範例文件為例（數字統一為 28.4%、Cloud Infrastructure division）：

- **Generated context**：*This chunk is from ACME Corp's FY2025 Financial Performance Report, describing the Cloud Infrastructure division.*
- **Final indexed text**：

```text
[Context: This chunk is from ACME Corp's FY2025 Financial Performance Report, describing the Cloud Infrastructure division.]
Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.
```

> [!note] 和原筆記的差異
> 原筆記這一節的範例寫 24.3%、「Q3 FY2025」「Cloud Software division」，和 code 範例的 28.4%、Cloud Infrastructure 對不上，這裡統一成 code 範例的數字。

---
### 4.3 限制與成本（引自 Anthropic 原文，未實測）

- 每個 chunk 在 ingestion 時多一次 LLM 呼叫，成本隨語料大小線性成長。Anthropic 搭配 **prompt caching**（全文只寫入 cache 一次，每個 chunk 只付 cache read）估算的一次性成本是 **每百萬 document tokens 約 $1.02**。

```mermaid
sequenceDiagram
    participant S as Ingestion script
    participant L as Claude Haiku
    S->>L: chunk 1 = 全文（寫入 cache）+ chunk 1
    L-->>S: context 1
    S->>L: chunk 2 = 全文（cache read，較便宜）+ chunk 2
    L-->>S: context 2
    Note over S,L: chunk 3 … N 重複：全文都是 cache read，只有 chunk 本身是新的 input
```
- 知識庫小於 **200,000 tokens（約 500 頁）** 時，Anthropic 建議直接把整個知識庫放進 prompt，不必做 RAG。
- 他們的實驗裡，傳給模型的 chunk 數比較 5、10、20 之後，**20 個表現最好**。

---
## Self-Test

1. Contextual retrieval 是在 pipeline 的哪個階段介入？它改了什麼？
2. 為什麼 BM25 和 embedding 都要吃「context + 原文」的合併字串，而不是只吃其中一個？
3. Anthropic 公布的 35% / 49% / 67% 分別對應哪種組合？衡量的是什麼指標？
4. 實測裡 raw chunk 為什麼對 ACME 和 Globex 打出同分？
5. Contextual retrieval 和 multi-vector 的核心差異是什麼？

<details>
<summary>答案</summary>

1. Ingestion 階段，embedding / 建索引之前。它改寫 chunk 文字本身：在前面 prepend LLM 產生的 context。
2. BM25 需要 context 提供缺少的專有名詞、需要原文提供具體數字；embedding 只 embed 原文會缺主題、只 embed context 會缺細節，合併後 attention 才能把兩者連起來。
3. Top-20 retrieval failure rate（1 − recall@20）：contextual embeddings −35%（5.7%→3.7%）；加 contextual BM25 −49%（→2.9%）；再加 rerank −67%（→1.9%）。
4. 兩個 chunk 都只有「Operating margins for this segment …」，沒有公司名；query 裡的 `acme` 在兩者都對不到，剩下的 `operating`、`margins` 兩邊一樣。
5. Contextual retrieval 改寫 chunk 文字、一個 chunk 一個表示；multi-vector 不改原文，為同一份內容建多個向量，索引和回傳內容解耦。

</details>
