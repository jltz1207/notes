---
title: Embedding 是什麼（vector、semantic space、維度）
aliases: [vector, embedding, semantic space, 向量, embedding dimensions]
tags: [rag, embedding, vector]
created: 2026-10-21
related:
  - "[[02-how-embedding-is-made]]"
  - "[[03-tokenizer-model-pairing]]"
  - "[[04-vectors-in-rag]]"
---
# Embedding 是什麼

> [!summary] TL;DR
> - **Embedding（向量）就是一串 float**，代表一段文字在 semantic space 裡的「座標」。意思相近 → 座標相近。
> - 實測（`all-MiniLM-L6-v2`）：`I'm drinking a hot Java` 和 `I'm debugging Java` 都含 `Java`，但兩句的 cosine 只有 0.4997；前者離 `coffee` 較近（0.3952 vs 0.0758），後者離 `programming` 較近（0.3766 vs 0.2461）（<u>Section 1.3</u>）。
> - **Embedding model 和 chat model 不一樣**：前者 text in → vector out，不會產生文字（<u>Section 2</u>）。
> - **維度由 model 決定**，不能混用：384（MiniLM、BGE-small）、1536（`text-embedding-3-small`）、3072（`text-embedding-3-large`、Gemini 預設）。維度越高越細緻但越貴越慢（<u>Section 3</u>）。

> [!info] 查證
> - <u>Section 1.3</u> 的 cosine：2026-10-21 實測；Python 3.13.14、sentence-transformers 6.1.0、transformers 5.20.2、torch 2.14.1，在 scratchpad 的拋棄式 venv 執行（code 見 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 4</u>）。
> - <u>Section 3.2</u> 的維度：OpenAI 和 Gemini 引自官方文件（查證日期 2026-10-21），未實測；`all-MiniLM-L6-v2`、`bge-small-en-v1.5` 讀 Hugging Face 上的 `config.json` 的 `hidden_size`（實測）。
> - 全系列的 running example 都是這兩句：**A = `I'm drinking a hot Java`**（咖啡）、**B = `I'm debugging Java`**（程式語言）。

---
## 1. Vector 是什麼

### 1.1 機器怎麼知道兩句話「意思相近」？

電腦只會算數字，不懂「意思」。

> Embedding 是「人類語意」和「機器數學」之間的橋：**把一段文字翻譯成一串數字，讓「意思相近」變成「數字相近」。**

這串數字就是 vector，一個 float 的 list：

```text
[0.0137, 0.0288, -0.0444, ...]   ← B 的前 3 維（共 384 維，實測）
```

---
### 1.2 Semantic space：一張「語意地圖」

把 semantic space 想成一張**地圖**，上面放著人類語言裡的每一個概念：

- **Vector = GPS 座標**：一段文字在地圖上住哪裡
- **兩段文字的座標靠近 ⇒ 意思相近**
- 地圖不是 2D 或 3D，而是 384 維、1536 維這種高維空間；下圖只是壓成 3D 的示意

![Word2vec semantic space 與 BART relation space 的 3D 示意圖：意思相近的詞（如 rose、flower）聚在一起](images/embedding-semantic-space.png)

- 左圖：意思相近的詞（例如 `rose`、`flower`）在空間裡聚在一起。
- 右圖：不同 model 學到的空間「軸」不同，同一批詞的排列方式也不同（示意圖，非實測）。

---
### 1.3 實測：兩個 `Java` 在地圖上的位置

```mermaid
flowchart LR
    A["A：I'm drinking a hot Java"] -->|"cos 0.3952"| C["coffee"]
    A -->|"cos 0.2461"| P["programming"]
    B["B：I'm debugging Java"] -->|"cos 0.0758"| C
    B -->|"cos 0.3766"| P
    A <-.->|"cos 0.4997"| B
```

- 同樣有 `Java` 這個字，A 被放在 `coffee` 附近，B 被放在 `programming` 附近。
- A、B 之間只有 0.4997：model 看的是整句的意思，不是「有沒有同一個字」。
- 這是怎麼做到的（static → contextual → pooling），見 [02-how-embedding-is-made.md](02-how-embedding-is-made.md)。

> [!tip] Cosine similarity
> 比較兩個 vector「方向」有多接近：1 = 方向完全一樣，0 = 無關，-1 = 相反。本系列的相似度都用 cosine。

---
## 2. Embedding model vs chat model

### 2.1 差在哪？

兩者都吃文字，但吐出來的東西不一樣：

```mermaid
flowchart LR
    subgraph chat["Chat model（例如 Claude、GPT）"]
        direction LR
        T1["I'm debugging Java"] --> M1["chat model"] --> O1["文字回答（示意）"]
    end
    subgraph emb["Embedding model（例如 all-MiniLM-L6-v2）"]
        direction LR
        T2["I'm debugging Java"] --> M2["embedding model"] --> O2["384 個 float<br>[0.0137, 0.0288, -0.0444, ...]"]
    end
```

- **Chat model**：text in → text out，用來「生成」。
- **Embedding model**：text in → vector out，用來「比較」和「搜尋」。它不會回答問題。
- RAG 兩個都用：embedding model 負責找資料，chat model 負責寫答案（見 [04-vectors-in-rag.md](04-vectors-in-rag.md) <u>Section 3</u>）。

---
## 3. 維度要幾維？

### 3.1 為什麼要注意

維度（dimensions）＝ vector 有幾個 float。它是 **model 決定的**，不是你決定的（少數 API 允許縮短，見 <u>Section 3.4</u>）。

它影響三件事：
- **儲存量**：每個 vector 佔 `維度 × 4 bytes`（float32）
- **速度**：維度越低，計算距離越快
- **相容性**：一個 collection 只能放同一個維度。用 1536 維的 query 去查 384 維的 collection，Chroma 直接報錯（實測，見 [04-vectors-in-rag.md](04-vectors-in-rag.md) <u>Section 4.1</u>）

---
### 3.2 常見 model 的維度

| Model | 預設維度 | 每個 vector 大小（float32） | 來源 |
| :-- | --: | --: | :-- |
| `sentence-transformers/all-MiniLM-L6-v2` | 384 | 1,536 bytes | `config.json` 實測 |
| `BAAI/bge-small-en-v1.5` | 384 | 1,536 bytes | `config.json` 實測 |
| OpenAI `text-embedding-3-small` | 1536 | 6,144 bytes | 官方文件，未實測 |
| OpenAI `text-embedding-3-large` | 3072 | 12,288 bytes | 官方文件，未實測 |
| Google `gemini-embedding-001` / `gemini-embedding-2` | 3072 | 12,288 bytes | 官方文件，未實測 |

- 「每個 vector 大小」是 `維度 × 4` 算出來的（推論），不含 index 和 metadata。
- 10 萬個 chunk 用 3072 維約 1.2 GB，用 384 維約 150 MB（推論，同上算法）。

> [!note] 和原筆記的差異
> 原筆記的投影片寫「Gemini embedding 768 dims（FREE）」。那是舊的 `text-embedding-004`，Gemini 官方 deprecations 頁面列出它在 **2026-01-14 關閉**，取代者是 `gemini-embedding-2`。現在兩個 Gemini embedding model 預設都是 3072 維，可以用 `output_dimensionality` 降到 768（查證日期 2026-10-21）。「FREE」沒有查證。

---
### 3.3 該選高維還是低維？

原筆記的取捨（未實測）：

- **維度多** → 放得下更多 feature，能抓到更細的語意差異
- **維度少** → 計算更快、更省空間
- 原筆記的判斷：**1536 是平衡點**，適合當起點

> 高維 model 不一定比較準：同一份資料的檢索品質要實際評估才知道（見 [04-vectors-in-rag.md](04-vectors-in-rag.md) <u>Section 4.3</u>）。

---
### 3.4 細節：縮短維度

引自官方文件，未實測：

- **OpenAI**：`text-embedding-3-*` 可以傳 `dimensions` 參數，「從尾端拿掉一些數字」來縮短。官方建議在建立 embedding 時就用這個參數，而不是事後自己截斷。
- **Gemini**：`output_dimensionality` 可設 128–3072，建議值 768、1536、3072。
- 縮短後的維度一樣要 **index 和 query 一致**。
