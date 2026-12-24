---
title: Vector 在 RAG 裡怎麼用（存進 DB、indexing、querying）
aliases: [vector database, indexing, querying, RAG pipeline, distance metric]
tags: [rag, embedding, vector-store, chroma]
created: 2026-10-21
related:
  - "[[01-what-is-embedding]]"
  - "[[02-how-embedding-is-made]]"
  - "[[03-tokenizer-model-pairing]]"
  - "[[chunk-size-selection]]"
---
# Vector 在 RAG 裡怎麼用

> [!summary] TL;DR
> - **Vector DB 的一筆資料 = ID + 原文 chunk + metadata + vector**。實測 Chroma：`doc_002` / `I'm debugging Java` / `{file: dev-log.md, category: coding}` / 384 個 float（<u>Section 1</u>）。
> - RAG 分兩個 phase：**Indexing**（load → chunk → embed → store，做一次）和 **Querying**（embed query → search → retrieve → augment + generate，每個問題做一次）（<u>Section 2</u>–<u>Section 3</u>）。
> - 實測：query `How do I fix a bug in my Java code?` 排第一的是 `I'm debugging Java`（cosine distance 0.2946）；含 `Java` 但講咖啡的 `I'm drinking a hot Java` 排第三（0.5982）（<u>Section 3.3</u>）。
> - **Chroma 預設 distance 看 embedding function**：給 `SentenceTransformerEmbeddingFunction` 時預設 `cosine`，什麼都不給時才是 `l2`（平方 L2）。在 normalized vector 上 `l2` 剛好是 cosine distance 的 2 倍，排序一樣（實測，<u>Section 3.4</u>）。
> - 三條 production 原則：**同一個 embedding model 到底**、品質重於數量、retrieval 要單獨測（<u>Section 4</u>）。換 model 但維度不同會報錯；維度相同則不會報錯，只是結果靜默變差。

> [!info] 查證
> - <u>Section 1.1</u>、<u>Section 3.3</u>、<u>Section 4.1</u>：2026-10-21 實測；Python 3.13.14、chromadb 1.5.9、sentence-transformers 6.1.0，`SentenceTransformerEmbeddingFunction("all-MiniLM-L6-v2")`，`chromadb.EphemeralClient()`（in-memory），在 scratchpad 的拋棄式 venv 執行。Code 在 <u>Section 5</u>。
> - <u>Section 3</u> 的「LLM 生成答案」那一步沒有實測（沒接 chat model），圖上標示意。
> - Running example 延續 [01-what-is-embedding.md](01-what-is-embedding.md)：A、B 兩句 `Java`，再加兩筆咖啡、程式的文件，共 4 筆。

---
## 1. 存進 DB 的一筆資料長什麼樣

### 1.1 四個欄位

把 vector DB 想成**圖書館**：

| 欄位 | 比喻 | 型別 | 存什麼 |
| :-- | :-- | :-- | :-- |
| **ID** | 書的 ISBN | string 或 int | 唯一識別，例如 `doc_002` |
| **Document / chunk** | 書頁上的文字 | string | 人讀得懂的一段文字。**通常是一個 chunk，不是單一個字** |
| **Metadata** | 書的分類標籤 | dict | 來源檔名、頁碼、建立日期、分類等，可以拿來 filter |
| **Embedding / vector** | 那段文字的 GPS 座標 | `float32[維度]` | model 算出來的 vector（本篇 384 維） |

<br/>

---
>例子：5 筆 record 存進 Chroma 後，用 `col.get(include=["documents", "metadatas", "embeddings"])` 讀出來（實測）：


| ID | Document / chunk | Metadata | Embedding / vector（前 3 維 / 共 384） |
| :-- | :-- | :-- | :-- |
| `doc_001` | `I'm drinking a hot Java` | `{file: "cafe.md", category: "coffee"}` | `[-0.0465, -0.0385, -0.0065, ...]` |
| `doc_002` | `I'm debugging Java` | `{file: "dev-log.md", category: "coding"}` | `[0.0137, 0.0288, -0.0444, ...]` |
| `doc_003` | `Espresso is brewed by forcing hot water through finely ground coffee.` | `{file: "cafe.md", category: "coffee"}` | `[-0.0212, -0.0342, -0.0360, ...]` |
| `doc_004` | `A NullPointerException is thrown when code dereferences a null reference.` | `{file: "dev-log.md", category: "coding"}` | `[-0.0000, 0.0255, -0.0517, ...]` |
| `doc_005` | `Java is an island in Indonesia, home to the capital Jakarta.` | `{file: "travel.md", category: "travel"}` | `[0.0591, 0.0542, -0.0154, ...]` |

- 同一個 `file` 可以有很多筆（`cafe.md` 有 `doc_001`、`doc_003`）：一個檔案切成幾個 chunk，就有幾筆。
- **只有 vector 拿來算距離**；document 是找到之後要送給 LLM 的原文，metadata 用來 filter（例如只查 `category: "coding"`）和標示來源。
- `doc_002` 的前 3 維和 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 0</u> 用 `SentenceTransformer.encode()` 算出的一樣：Chroma 只是幫你呼叫同一個 model。
- `doc_005` 是 `Java` 的第三種意思（地名），只在這張表示範；<u>Section 2</u>–<u>Section 4</u> 的實測只用 `doc_001`–`doc_004`。
- `doc_004` 的 `-0.0000` 是四捨五入後的值：原值是很小的負數。

- 一份 PDF 或筆記會變成**很多筆**：每個 chunk 一筆，各自有自己的 vector。

---
### 1.2 一筆要放多少文字：sentence vs chunk

**一句一筆**：
- 一份 PDF 有 100 句 → DB 有 100 筆
- **優點**：非常精準，具體的問題能找到剛好那一句
- **缺點**：一句話常常 context 不夠。例如 `It is located in the folder.`：`It` 指什麼在前一句，而前一句在另一筆

**一個 chunk 一筆**（業界常用）：
- 每筆約 3–5 句，或約 200–500 tokens，大概一個段落
- **優點**：vector 抓到的是一個「完整的想法」
- 常搭配 **overlapping chunks**（相鄰 chunk 重疊）：

| 筆 | 包含 |
| :-- | :-- |
| 1 | 第 1、2、3 句 |
| 2 | 第 2、3、4 句 |
| 3 | 第 3、4、5 句 |

> 重疊確保一個跨兩句的重點，至少會完整出現在某一筆裡。

- 怎麼選 chunk size 和 overlap 比例，見 [chunk-size-selection.md](../chunking-splitter/chunk-size-selection.md)；embedding model 的長度上限（MiniLM 是 256 tokens）見 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 4.5</u>。

---
## 2. Phase 1：Indexing（建索引，做一次）

```mermaid
flowchart LR
    L["① Load<br>cafe.md、dev-log.md"] --> C["② Chunk<br>4 個 chunk<br>doc_001 … doc_004"]
    C --> E["③ Embed<br>all-MiniLM-L6-v2<br>4 × 384"]
    E --> S["④ Store<br>Chroma collection<br>count = 4"]
```

- ① Load：把檔案讀成純文字（PDF 等格式要先 parse）。
- ② Chunk：本篇每個 chunk 就是一句，真實文件要用 splitter 切。
- ③ Embed：每個 chunk 跑一次 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) 的 4 步。
- ④ Store：Chroma 把 vector 放進 **HNSW**（Hierarchical Navigable Small World）index，查詢時不用逐筆比較就能找到最近的 vector。實測 collection 設定：`{'space': 'l2', 'ef_construction': 100, 'ef_search': 100, 'max_neighbors': 16, ...}`。
    - 這裡的 `'space': 'l2'` 是實測時自己指定的；用本篇的 `SentenceTransformerEmbeddingFunction` 不指定時預設是 `cosine`（<u>Section 3.4</u>）。

---
## 3. Phase 2：Querying（每個問題做一次）

### 3.1 圖解

```mermaid
flowchart LR
    Q["① Question<br>How do I fix a bug<br>in my Java code?"] --> E["② Embed query<br>同一個 all-MiniLM-L6-v2<br>384 維"]
    E --> S["③ Search<br>和 4 筆算距離"]
    S ==> R["④ Retrieve top 2<br>doc_002 0.2946<br>doc_004 0.4877"]
    R --> G["⑤ Augment + generate<br>問題 + 2 個 chunk 送 LLM（示意）"]
    G --> A["⑥ Answer（示意）"]
```

- ② 是整個流程最容易出錯的地方：query **必須**用和 indexing 時同一個 model（<u>Section 4.1</u>）。
- ⑤ **Augment** = 把找到的 chunk 塞進 prompt；**Generate** = chat model 根據它寫答案。

---
### 3.2 完整 pipeline

```mermaid
flowchart TB
    subgraph idx["Indexing（一次）"]
        direction LR
        D["Documents<br>cafe.md、dev-log.md"] --> CH["Chunks<br>doc_001 … doc_004"] --> EM["Embeddings<br>4 × 384"] --> DB[("Chroma")]
    end
    subgraph qry["Querying（每個問題）"]
        direction LR
        QQ["Question"] --> QE["Embed<br>384"] --> SD["Search DB"] --> RD["Retrieved docs"] --> LLM["LLM"] --> ANS["Answer"]
    end
    DB --> SD
```

- 兩個 phase 唯一的交會點是 vector DB；兩邊的 embed 必須是同一個 model。

---
### 3.3 實測：兩個 query 的排序

Collection 設 `space="cosine"`（用 cosine 算距離）
- 表裡的數字是 `Chroma 回傳的 **cosine distance，越小越近**`
- 和 01–03 用的 cosine similarity（越大越像）方向相反，換算見表下方

| 排名 | Q1：`How do I fix a bug in my Java code?` | Q2：`What coffee should I order?` |
| --: | :-- | :-- |
| 1 | `doc_002` I'm debugging Java — **0.2946** | `doc_003` Espresso is brewed… — **0.5479** |
| 2 | `doc_004` A NullPointerException… — 0.4877 | `doc_001` I'm drinking a hot Java — 0.7398 |
| 3 | `doc_001` I'm drinking a hot Java — 0.5982 | `doc_002` I'm debugging Java — 1.0598 |
| 4 | `doc_003` Espresso is brewed… — 1.0086 | `doc_004` A NullPointerException… — 1.0922 |

- Q1 含 `Java`，但講咖啡的 `doc_001` 只排第三；沒有 `Java` 這個字的 `doc_004` 反而排第二：**比的是意思，不是字面**。
- Q2 沒有出現 `Java`，`doc_001` 還是排第二，因為它在講喝東西。
- 兩個 query 的 top 2 都剛好是對的 category（coding / coffee）。

<br/>

> **Distance 和 similarity 怎麼換算**：
>
> ```text
> cosine distance = 1 − cosine similarity
> ```
>
> 實測：用 `SentenceTransformer.encode()` 自己算 Q1 和三筆 document 的 cosine similarity，和 Chroma 回傳的 distance 對照：
>
> | Document | cosine similarity（自己算） | 1 − similarity | Chroma 回傳的 distance |
> | :-- | --: | --: | --: |
> | `doc_002` I'm debugging Java | 0.7054 | 0.2946 | 0.2946 |
> | `doc_004` A NullPointerException… | 0.5123 | 0.4877 | 0.4877 |
> | `doc_003` Espresso is brewed… | -0.0086 | 1.0086 | 1.0086 |
>
> - 三筆都完全吻合：Chroma 的 `cosine` distance 就是 `1 − similarity`。
> - Similarity 範圍是 -1 到 1，所以 distance 範圍是 0 到 2：0 = 方向完全一樣，1 = 無關，2 = 完全相反。
> - `doc_003` 的 distance 大於 1，表示 similarity 是負的，和 query 幾乎無關。

<br/>

> 設 threshold 時先確定看的是哪一個：「similarity 大於 0.7」等於「distance 小於 0.3」。

---
### 3.4 細節：Chroma 的 distance

> **`l2` 是什麼？**
>
> `l2` 是 **L2 distance**，也叫 Euclidean distance（歐幾里得距離）：兩點之間的**直線距離**。
>
> 延續 [01-what-is-embedding.md](01-what-is-embedding.md) 的比喻：vector 是 GPS 座標，L2 distance 就是在地圖上兩點拉一條直線，量它有多長。
>
> 用 2 維算一次（示意，未實測）：
>
> ```text
> a = (0, 0)
> b = (3, 4)
>
> L2 distance = √((3−0)² + (4−0)²) = √25 = 5
> ```
>
> - 384 維也是同一個算法：每一維相減、平方、全部加起來、再開根號。
> - 「L2」這個名字來自數學上的 L2 norm，就是這個「平方相加再開根號」的長度。
>
> Cosine 只比**方向**；L2 比**位置**，方向和 vector 的長度都會影響。

**實測：同一個 query，兩種 space**

| `space` | Q1 的 `doc_002` | Q1 的 `doc_004` |
| :-- | --: | --: |
| `l2` | 0.5892 | 0.9754 |
| `cosine` | 0.2946 | 0.4877 |

- 這兩列都是建 collection 時**明確指定** `space` 測出來的；沒指定時的預設值見下方。
- Chroma 的 `l2` 是**平方** L2，少了開根號那一步：上面 2 維例子會回傳 25，不是 5。
    - 少開根號只改變數值，不改變誰比較近。
- 每一筆 `l2` 剛好是 `cosine` 的 2 倍（0.5892 = 2 × 0.2946）。
    - 原因：MiniLM 的 vector 已 normalize 成長度 1（[02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 4.2</u>），長度沒有差別，只剩方向。
    - 此時 `‖a−b‖² = 2 × (1 − cos)`（推論，由實測數字和公式對照；也是「平方」的依據）。
- 所以對 normalized vector，**兩種 space 排序相同**，只是數值不同；設 threshold 時要知道自己用的是哪一種。
- 沒有 normalize 的 vector，`l2` 會受長度影響，排序可能和 `cosine` 不同（推論，本篇的 model 都有 normalize，沒有實測）。
- 設定方式：`client.create_collection(..., configuration={"hnsw": {"space": "cosine"}})`。

---
**沒指定 `space` 時，預設是哪一個？**

看有沒有給 embedding function。原始碼 `collection_configuration.py`：

```python
config["space"] = ef.default_space() if ef else "l2"
```

| 建 collection 時 | 預設 `space` | 來源 |
| :-- | :-- | :-- |
| 給 `SentenceTransformerEmbeddingFunction`（本篇用的） | **`cosine`** | 實測；原始碼 `default_space()` 回傳 `"cosine"` |
| 給 `OpenAIEmbeddingFunction` | **`cosine`** | 讀原始碼，未實測 |
| 什麼都不給（用 `DefaultEmbeddingFunction`） | **`l2`** | 實測 |
| 自訂 embedding function，沒覆寫 `default_space()` | **`l2`** | 讀原始碼：base class 回傳 `"l2"` |

- 實測：用 `SentenceTransformerEmbeddingFunction`、不傳 `configuration`，collection 的 `space` 是 `cosine`；Q1 回傳 `[0.2946, 0.4877]`，和上表 `cosine` 那一列相同。
- **Top-k 用哪一種距離排，就是這裡決定的**：`n_results` 只決定回傳前幾名，排名用 collection 的 `space`，建好之後 query 時不能換。

> [!note] 和原筆記的差異
> 本篇原本寫「Chroma 沒指定時用 `l2`」，並把 `{'space': 'l2', ...}` 當成預設設定。那是因為 <u>Section 3.3</u> 的實測每次都明確傳了 `space`，從沒測到預設值；原始碼的 `else "l2"` 只在**沒有** embedding function 時成立。2026-10-21 補測後改正。

---
## 4. 三條 production 原則

### 4.1 同一個 embedding model 到底

Ingestion、indexing、query **全部用同一個 model**（同一個 tokenizer、同一個維度、同一個 pooling）。

實測：用 1536 維的 vector 去查 384 維的 collection：

```text
query with 1536-dim vector -> InvalidArgumentError: Collection expecting embedding with dimension of 384, got 1536
```

> [!warning] 維度相同就不會報錯
> 上面的錯誤只在維度不同時出現。如果換成另一個同樣 384 維的 model（例如 `bge-small-en-v1.5`），Chroma 會照樣回傳結果，但 query vector 和 index 不在同一套座標裡，排序沒有意義（推論，根據 [03-tokenizer-model-pairing.md](03-tokenizer-model-pairing.md) <u>Section 1.3</u>：座標不一致時 cosine 掉到 0.0168 也沒有任何錯誤訊息）。換 model 等於要**重建整個 index**。

---
### 4.2 Embedding 品質重於數量

引自原筆記投影片，未實測：

- 優先放**高品質、相關**的 vector，不要塞一大堆雜訊資料
- 少即是多：無關的 chunk 會在 search 時和正確答案競爭排名

---
### 4.3 Retrieval 要單獨測

前兩點引自原筆記投影片，未實測；例子和原因是補充：

- 和 generation **分開**驗證 retrieval 的表現
- 用專門的 retrieval 指標（例如 recall@k、MRR），不要只看最後的答案好不好
- 原因（推論）：答案錯了，可能是沒找到對的 chunk，也可能是找到了但 LLM 沒用好；不分開測就分不出來

| Retrieval | Generation | 結果 | 該修哪裡 |
| :-- | :-- | :-- | :-- |
| 找對了 | 用對了 | ✅ 答對 | — |
| **沒找到**對的 chunk | — | ❌ 答錯 | embedding model、chunk size、top-k |
| 找對了 | **LLM 沒用好** | ❌ 答錯 | prompt、換 LLM |

<br/>

> **recall@k 和 MRR 怎麼算**：
>
> 用 <u>Section 3.3</u> 的實測排序來算。「哪些算相關」是依 category 假設的：Q1 的相關文件是 coding 類的 `doc_002`、`doc_004`；Q2 是 coffee 類的 `doc_003`、`doc_001`。
>
> | Query | 實測排序（1 → 4） | 相關文件 |
> | :-- | :-- | :-- |
> | Q1：`How do I fix a bug in my Java code?` | `doc_002`、`doc_004`、`doc_001`、`doc_003` | `doc_002`、`doc_004` |
> | Q2：`What coffee should I order?` | `doc_003`、`doc_001`、`doc_002`、`doc_004` | `doc_003`、`doc_001` |
>
>---
> **recall@k**（前 k 名的召回率）：所有相關的 chunk 裡，有幾個出現在前 k 名。
>
> | | Q1 | Q2 |
> | :-- | --: | --: |
> | recall@1 | 1/2 = 0.5 | 1/2 = 0.5 |
> | recall@2 | 2/2 = 1.0 | 2/2 = 1.0 |
>
> - 回答的是「該找的有沒有找到」。`top-k 設成 2 時`，送進 LLM 的 chunk 已經包含所有相關文件。
>
>---
> **MRR**（Mean Reciprocal Rank，平均倒數排名）：第一個相關結果排第幾名，取倒數，再對所有 query 平均。
>
> - Q1：第一個相關的 `doc_002` 排第 1 名，得 1/1 = 1。
> - Q2：第一個相關的 `doc_003` 排第 1 名，得 1/1 = 1。
> - MRR = (1 + 1) / 2 = **1.0**
> - 反例（示意，未實測）：如果 Q1 排第 1 名的是講咖啡的 `doc_001`、`doc_002` 掉到第 2 名，Q1 只得 1/2，MRR = (0.5 + 1) / 2 = **0.75**。
> - 回答的是「對的結果排得夠不夠前面」。越接近 1，表示第一個相關結果越常排在最前面。
>
> 排序是實測；相關文件是假設；指標是用兩者算出來的（推論）。只有 2 個 query、4 筆文件，數字只用來示範算法，不代表這個 model 的檢索品質。

- 指標與評估方法見 [00-evaluation-and-metrics.md](../../advanced/rag_routing/05-evaluation/00-evaluation-and-metrics/00-evaluation-and-metrics.md)

---
## 5. 實測 code

```python
import chromadb
from chromadb.utils import embedding_functions as ef

emb = ef.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
client = chromadb.EphemeralClient()

docs = {
    "doc_001": ("I'm drinking a hot Java", {"file": "cafe.md", "category": "coffee"}),
    "doc_002": ("I'm debugging Java", {"file": "dev-log.md", "category": "coding"}),
    "doc_003": ("Espresso is brewed by forcing hot water through finely ground coffee.", {"file": "cafe.md", "category": "coffee"}),
    "doc_004": ("A NullPointerException is thrown when code dereferences a null reference.", {"file": "dev-log.md", "category": "coding"}),
}
queries = ["How do I fix a bug in my Java code?", "What coffee should I order?"]

for space in ("l2", "cosine"):
    col = client.create_collection(
        f"java_{space}", embedding_function=emb,
        configuration={"hnsw": {"space": space}},
    )
    col.add(ids=list(docs),
            documents=[d for d, _ in docs.values()],
            metadatas=[m for _, m in docs.values()])
    for q in queries:
        r = col.query(query_texts=[q], n_results=4)
        print(space, q, list(zip(r["ids"][0], r["distances"][0])))

# 用別的 model 的維度去查
col = client.get_collection("java_cosine")
col.query(query_embeddings=[[0.1] * 1536], n_results=1)   # InvalidArgumentError
```
