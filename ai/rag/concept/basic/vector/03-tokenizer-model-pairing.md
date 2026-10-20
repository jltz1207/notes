---
title: Tokenizer 與 embedding model 必須配對（以及 local vs cloud）
aliases: [tokenizer mismatch, embedding function, HuggingFaceEmbeddingFunction, SentenceTransformerEmbeddingFunction, local embedding]
tags: [rag, embedding, tokenizer, chroma]
created: 2026-10-21
related:
  - "[[02-how-embedding-is-made]]"
  - "[[04-vectors-in-rag]]"
  - "[[01-tokenization]]"
---
# Tokenizer 與 embedding model 必須配對

> [!summary] TL;DR
> - **Embedding model 只認得自己 tokenizer 的 ID**。同一個 ID 9262，在 MiniLM 是 `java`、在 GPT-2 是 ` maintenance`、在 cl100k 是 `pective`（實測，Section 1.2）。
> - 把 cl100k 的 ID 餵給 MiniLM：`I'm debugging Java` 被讀成 `[unused39] range telecast basement`，vector 和正確結果的 cosine 只剩 **0.0168**；ID 超出 vocab 範圍時直接 `IndexError`（實測，Section 1.3–1.4）。
> - 避免方法：**永遠不要把 model 和 tokenizer 拆開**。API model 直接送文字；Hugging Face model 用同一個 repo 名稱載入兩者（Section 2）。
> - **Chroma 的 `HuggingFaceEmbeddingFunction` 是 cloud，不是 local**：它把文字 POST 到 `api-inference.huggingface.co`。真正在本機跑的是 `SentenceTransformerEmbeddingFunction`（實測，Section 3）。原筆記這裡寫錯了。

> [!info] 查證
> - 全篇實測：2026-10-21；Python 3.13.14、transformers 5.20.2、sentence-transformers 6.1.0、tiktoken 0.14.0、chromadb 1.5.9，在 scratchpad 的拋棄式 venv 執行。
> - Section 3.3 的 `HuggingFaceEmbeddingFunction`：讀 chromadb 1.5.9 原始碼 `chromadb/utils/embedding_functions/huggingface_embedding_function.py`，並把 HTTP client 換成假的來攔截請求，**沒有真的送出**。所以沒有測這個 endpoint 現在是否還能用。
> - Running example：**B = `I'm debugging Java`**，和 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) 相同。

---
## 1. 為什麼必須配對

### 1.1 為什麼要注意

Embedding model 本質上是一張**用 token ID 查的大表**（embedding matrix，見 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) Section 2）。

- 訓練時，model 學到的是「**ID 9262 這一列**」代表什麼，不是「`java` 這個字串」代表什麼。
- 如果送進去的 ID 是另一個 tokenizer 產生的，model 照樣查表，只是查到**別的字**。

後果有三種（原筆記列的；前兩種在 Section 1.3–1.4 實測過）：
- 產生無意義的 vector
- 找不到相關資料
- 直接 crash

---
### 1.2 圖解：同一個 ID，三本字典

```mermaid
flowchart LR
    ID["ID 9262"] --> M["MiniLM（BERT vocab）<br>java"]
    ID --> G["GPT-2<br>' maintenance'"]
    ID --> C["cl100k_base<br>'pective'"]
```

實測更多 ID：

| ID | MiniLM（BERT） | GPT-2 | cl100k_base |
| --: | :-- | :-- | :-- |
| 9262 | `java` | `' maintenance'` | `'pective'` |
| 2139 | `de` | `' service'` | `' nil'` |
| 1045 | `i` | `'ata'` | `'date'` |

- ID 只是「第幾頁」，同一頁在不同字典寫的是完全不同的字。

---
### 1.3 實測：把 cl100k 的 ID 餵給 MiniLM

```mermaid
flowchart LR
    T["I'm debugging Java"] -->|"cl100k 切"| X["40 2846 28803 8102"]
    X -->|"MiniLM 查表"| W["⚠️ [unused39] range telecast basement"]
    T -->|"MiniLM 自己切"| R["101 1045 1005 1049 2139 8569 12588 9262 102"]
    R -->|"MiniLM 查表"| OK["i ' m de ##bu ##gging java"]
    W -.->|"cos 0.0168"| OK
```

| 比較 | 正確 vector | 錯配 vector |
| :-- | --: | --: |
| 和正確 vector 的 cosine | 1.0000 | 0.0168 |
| 和 query `software bug` 的 cosine | 0.4126 | 0.0060 |
| 和 query `programming` 的 cosine | 0.3766 | 0.0984 |

- **沒有任何錯誤訊息**：model 照樣吐出 384 個數字，只是意思全錯。
- 用這種 vector 建 index，`software bug` 這種 query 就找不到這筆資料。

> [!warning] 靜默失敗
> Tokenizer 錯配時，如果 ID 剛好都在 vocab 範圍內，程式不會報錯，只是檢索品質悄悄崩掉。這比 crash 更難發現。

---
### 1.4 實測：ID 超出 vocab 範圍

` NullPointerException` 在 cl100k 是 1 個 token，ID `57950`；MiniLM 的 vocab 只有 30,522 個：

```
cl100k ids: [57950]  MiniLM vocab size: 30522
ERROR: IndexError index out of range in self
```

- 這種情況至少會 crash，比 Section 1.3 容易發現。

---
## 2. 怎麼確保配對

### 2.1 原則

**永遠不要手動把 model 和它的 tokenizer 拆開。** 用官方的配對工具：

- **OpenAI 等 API model**（例如 `text-embedding-3-small`）：不要自己用 local tokenizer 準備輸入，直接把**文字**交給 client library，tokenize 在 server 上做。
- **Hugging Face / local model**：tokenizer 和 model **從同一個 repo 名稱**載入。

---
### 2.2 怎麼設定：Hugging Face

```python
from transformers import AutoTokenizer, AutoModel

# 兩個元件都指向「完全相同」的 repo 字串
model_name = "sentence-transformers/all-MiniLM-L6-v2"

tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModel.from_pretrained(model_name)
```

- 更簡單的做法是 `SentenceTransformer(model_name)`：一次載入 tokenizer、model 和 pooling 設定（見 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) Section 4.3）。

---
### 2.3 細節：第一次慢、之後快

第一次執行會從網路下載 weights，之後從本機 cache 讀。實測同一個 script：

| 情況 | 時間 | 包含什麼 |
| :-- | --: | :-- |
| 第 1 次（空 cache） | 56.96 s | import torch / transformers + 下載 + 載入 |
| 第 2 次 | 15.17 s | import + 從 cache 載入 |
| 設 `HF_HUB_OFFLINE=1` | 0.50 s | 只算從 cache 載入 model + tokenizer（不含 import） |

- 第 2 次的 15 秒大多花在 import，不是讀 model。
- `HF_HUB_OFFLINE=1` 還能跑，證明之後**不需要網路**；cache 位置由 `HF_HOME` 決定。

---
## 3. Local vs cloud

### 3.1 這個設定在決定什麼

Tokenizer 和 transformer 在**哪台機器上跑**：

- **Local**：文字不離開你的機器，不用 API key，但要自己的 CPU / GPU
- **Cloud**：文字送到 provider 的 server，tokenize 和 embedding 都在那裡做，你只拿回 vector

> 選哪一個，主要看**資料能不能離開你的機器**。

---
### 3.2 圖解：cloud 的一次 `collection.add()`

```mermaid
sequenceDiagram
    participant App as 你的 Python app
    participant API as Embedding API（例如 OpenAI）
    participant DB as Chroma
    App->>API: HTTP POST 文字 "I'm debugging Java"
    Note over API: ① provider 自己的 tokenizer<br>② transformer
    API-->>App: JSON：float 陣列
    App->>DB: 存文字 + vector
```

Local 的版本沒有中間那一段：tokenizer 和 transformer 都在 app 的同一個 process 裡跑。

---
### 3.3 實測：Chroma 的兩個 Hugging Face embedding function

| Embedding function | 在哪裡跑 | 實測 |
| :-- | :-- | :-- |
| `SentenceTransformerEmbeddingFunction` | **Local**（`device="cpu"` 預設） | 在 `HF_HUB_OFFLINE=1` 下正常輸出 384 維，前 3 維 `[0.0137, 0.0288, -0.0444]`，和 `SentenceTransformer.encode()` 相同 |
| `HuggingFaceEmbeddingFunction` | **Cloud**（Hugging Face Inference API） | 沒給 key：`ValueError: The CHROMA_HUGGINGFACE_API_KEY environment variable is not set.`；給了 key，會 POST 到下面的 URL |

攔截到的請求：

```
POST https://api-inference.huggingface.co/pipeline/feature-extraction/sentence-transformers/all-MiniLM-L6-v2
body: {'inputs': ["I'm debugging Java"], 'options': {'wait_for_model': True}}
```

- Chroma 不指定 embedding function 時，用的是 `DefaultEmbeddingFunction`：ONNX 版的 `all-MiniLM-L6-v2`，**local** 執行；第一次會從 `chroma-onnx-models.s3.amazonaws.com` 下載到 `~/.cache/chroma/onnx_models/`（讀原始碼 `onnx_mini_lm_l6_v2.py`，未實測下載）。

> [!note] 和原筆記的差異
> 原筆記說用 `HuggingFaceEmbeddingFunction(api_key=..., model_name=...)` 就能「100% locally」執行。實測和原始碼都顯示它會把**文字送到 Hugging Face 的 server**：要 local 應該用 `SentenceTransformerEmbeddingFunction`。

---
### 3.4 判斷流程

```mermaid
flowchart TD
    Q{"文字可以送出你的機器嗎？"}
    Q -->|"不行：公司內部文件、個資"| L["Local<br>SentenceTransformerEmbeddingFunction<br>或 Chroma 預設的 ONNX MiniLM"]
    Q -->|"可以：公開文件、個人筆記"| P{"要 3072 維等大型 model？"}
    P -->|"是"| C["Cloud API<br>OpenAIEmbeddingFunction 等"]
    P -->|"否，384 維就夠"| L
    Q -.->|"⚠️ 以為 HuggingFaceEmbeddingFunction 是 local"| X["其實還是送到 Hugging Face server"]
```

---
### 3.5 怎麼設定

**Local**：

```python
import chromadb
from chromadb.utils import embedding_functions

local_ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2",   # 第一次下載，之後讀 cache
    device="cpu",                    # 有 NVIDIA GPU 可改 "cuda"
)

client = chromadb.EphemeralClient()
collection = client.create_collection(
    name="my_knowledge_base",
    embedding_function=local_ef,
)
collection.add(
    documents=["I'm debugging Java"],
    ids=["doc_002"],
)
```

**Cloud（Hugging Face Inference API）**：

```python
# 先設環境變數 CHROMA_HUGGINGFACE_API_KEY=hf_...
hf_ef = embedding_functions.HuggingFaceEmbeddingFunction(
    api_key_env_var="CHROMA_HUGGINGFACE_API_KEY",
    model_name="sentence-transformers/all-MiniLM-L6-v2",
)
```

- 用 `api_key_env_var` 比直接傳 `api_key=` 好：chromadb 原始碼裡，直接傳的 key 會出現 warning「Direct api_key configuration will not be persisted」。
- 不管哪一種，**建 collection 和查詢都要用同一個 embedding function**，見 [04-vectors-in-rag.md](04-vectors-in-rag.md) Section 4.1。
