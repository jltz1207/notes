---
title: Tokenizer 與 embedding model 必須配對（以及 local vs cloud）
aliases: [tokenizer outside model, tokenizer.json, tokenizer mismatch, embedding function, HuggingFaceEmbeddingFunction, SentenceTransformerEmbeddingFunction, local embedding]
tags: [rag, embedding, tokenizer, chroma]
created: 2026-10-21
related:
  - "[[02-how-embedding-is-made]]"
  - "[[04-vectors-in-rag]]"
  - "[[01-tokenization]]"
---
# Tokenizer 與 embedding model 必須配對

> [!summary] TL;DR
> - **Embedding model 只吃 token ID**，第一層就是 embedding lookup。所以文字一定要先經過 tokenizer，但 **tokenizer 不在 embedding model 的權重裡**：同一個 repo 裡，`tokenizer.json` 和 `model.safetensors` 是兩個檔案（實測，<u>Section 0.3</u>）。
> - `SentenceTransformer.encode()` 看起來直接吃文字，其實是把 tokenizer 和 embedding model 包在一起（<u>Section 0.3</u>）。
> - **Embedding model 只認得自己 tokenizer 的 ID**。同一個 ID 9262，在 MiniLM 是 `java`、在 GPT-2 是 ` maintenance`、在 cl100k 是 `pective`（實測，<u>Section 1.2</u>）。
> - 把 cl100k 的 ID 餵給 MiniLM：`I'm debugging Java` 被讀成 `[unused39] range telecast basement`，vector 和正確結果的 cosine 只剩 **0.0168**；ID 超出 vocab 範圍時直接 `IndexError`（實測，<u>Section 1.3</u>–<u>Section 1.4</u>）。
> - 避免方法：**永遠不要把 model 和 tokenizer 拆開**。API model 直接送文字；Hugging Face model 用同一個 repo 名稱載入兩者（<u>Section 2</u>）。
> - **Chroma 的 `HuggingFaceEmbeddingFunction` 是 cloud，不是 local**：它把文字 POST 到 `api-inference.huggingface.co`。真正在本機跑的是 `SentenceTransformerEmbeddingFunction`（實測，<u>Section 3</u>）。原筆記這裡寫錯了。

> [!info] 查證
> - 全篇實測：2026-10-21；Python 3.13.14、transformers 5.20.2、sentence-transformers 6.1.0、tiktoken 0.14.0、chromadb 1.5.9，在 scratchpad 的拋棄式 venv 執行。
> - <u>Section 0.3</u>：Python 3.14.4、tokenizers 0.23.3、huggingface_hub 2.2.0，另一個只裝 `tokenizers` 的 venv（沒有 torch）。
> - <u>Section 2.2</u> 的 OpenAI：openai 3.35.1、tiktoken 0.14.0（Python 3.14.4，另一個 venv）；用 `httpx2.MockTransport` 攔截 request，**沒有真的送出**，沒有測 server 的回應。
> - <u>Section 3.3</u> 的 `HuggingFaceEmbeddingFunction`：讀 chromadb 1.5.9 原始碼 `chromadb/utils/embedding_functions/huggingface_embedding_function.py`，並把 HTTP client 換成假的來攔截請求，**沒有真的送出**。所以沒有測這個 endpoint 現在是否還能用。
> - Running example：**B = `I'm debugging Java`**，和 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) 相同。

---
## 0. Tokenizer 在 embedding model 裡面嗎？

### 0.1 為什麼要注意

`Embedding model（神經網路本身）`只吃 token ID：

- 它的第一層就是 embedding matrix 查表，用 ID 當列號（[02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 2</u>）。
- 文字不能直接送進去，一定要先有人把它換成 ID。

> 負責這件事的是 tokenizer。它和 embedding model 永遠配套，但**不在 embedding model 裡面**。

<br/>

> **Embedding model 和 transformer model 的分別**
>
> 兩個詞分類的角度不同：
>
> - **Embedding model**：從**用途**分，輸出是代表整段文字的 vector。
> - **Transformer model**：從**架構**分，內部用 self-attention 層。
>
> 所以一個 model 可以兩者都是，也可以只是其中一個：
>
> | Model | 用途 | 架構 | 是 embedding model？ | 是 transformer model？ |
> | :-- | :-- | :-- | :-- | :-- |
> | `all-MiniLM-L6-v2` | 輸出 384 維 vector | `BertModel`，6 層 | 是 | 是 |
> | `Qwen2.5-0.5B-Instruct` | 預測下一個 token | `Qwen2ForCausalLM`，24 層 | 否（是 LLM） | 是 |
> | word2vec | 每個字一個 vector | 沒有 self-attention | 是 | 否 |
>
> - MiniLM 和 Qwen2.5 的架構和層數來自兩者 `config.json` 的實測（見 [02b-llm-tokenizer-and-internals.md](02b-llm-tokenizer-and-internals.md) <u>Section 2.3</u>）；word2vec 那一列未實測。
> - 本篇講的是 tokenizer 和 **embedding model** 的配對，所以用 embedding model 這個詞。
> - 「transformer」在 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 3</u> 只指 encoder 那 6 層，不包含第一層的 lookup；說「transformer model」時則是指整個 model，兩者範圍不同。

---
### 0.2 圖解

```mermaid
flowchart LR
    T["B：I'm debugging Java"] -->|"encode"| TK["tokenizer.json"]
    TK --> ID["9 個 ID<br>101 1045 1005 1049 2139 8569 12588 9262 102"]
    ID --> M["model.safetensors<br>第一層：查 30522 × 384 的表"]
    M --> V["384 維 vector"]
    subgraph repo["同一個 repo：all-MiniLM-L6-v2"]
        TK
        M
    end
```

- 同一個 repo 裡是**兩個檔案**：tokenizer 負責文字 → ID，embedding model 負責 ID → vector。
- Embedding model 從頭到尾沒看過文字，只看過那 9 個數字。

---
### 0.3 實測：repo 裡是兩組檔案

```text
sentence-transformers/all-MiniLM-L6-v2
  tokenizer files: ['special_tokens_map.json', 'tokenizer.json', 'tokenizer_config.json', 'vocab.txt']
  weight files   : ['model.safetensors', 'pytorch_model.bin']
```

- **Tokenizer 可以單獨載入**：這次的 venv 只裝了 `tokenizers`，沒有 torch，也沒有下載權重，照樣能 encode 出 9 個 ID。
- **Embedding model 也是單獨載入的**：`AutoTokenizer` 和 `AutoModel` 是分開的兩個物件，code 見 <u>Section 2.3</u>。
- **`SentenceTransformer` 是把兩者包在一起**：`encode()` 裡面先跑 tokenizer，再跑 embedding model。
    - [02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 4.2</u> 實測過：自己用 tokenizer + embedding model 手算的結果，和 `encode()` 的 cosine 是 1.000000。

> 不只 embedding model，LLM 也一樣：Qwen2.5 的 repo 也是 `tokenizer.json` 加 `model.safetensors`，見 [02b-llm-tokenizer-and-internals.md](02b-llm-tokenizer-and-internals.md) <u>Section 1.2</u>。

---
## 1. 為什麼必須配對

### 1.1 為什麼要注意

Embedding model 本質上是一張**用 token ID 查的大表**（embedding matrix，見 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 2</u>）。

- 訓練時，model 學到的是「**ID 9262 這一列**」代表什麼，不是「`java` 這個字串」代表什麼。
- 如果送進去的 ID 是`另一個 tokenizer` 產生的，model 照樣查表，只是查到**別的字**。

**後果有三種**（原筆記列的；前兩種在 <u>Section 1.3</u>–<u>Section 1.4</u> 實測過）：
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

- 上面那條路是錯配：cl100k 切出來的 ID 拿去查 MiniLM 的表，查到完全無關的字。
- 過程中沒有任何錯誤訊息，只有最後的 cosine 0.0168 看得出來壞了。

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

```text
cl100k ids: [57950]  MiniLM vocab size: 30522
ERROR: IndexError index out of range in self
```

- 這種情況至少會 crash，比 <u>Section 1.3</u> 容易發現。

---
## 2. 怎麼確保配對

### 2.1 原則

>**永遠不要手動把 model 和它的 tokenizer 拆開。** 

用官方的配對工具：

- **OpenAI 等 API model**（例如 `text-embedding-3-small`）：不要自己用 local tokenizer 準備輸入，直接把**文字**交給 client library，tokenize 在 server 上做（code 見 <u>Section 2.2</u>）。
- **Hugging Face / local model**：tokenizer 和 model **從同一個 repo 名稱**載入。

---
### 2.2 怎麼設定：API model（OpenAI）

直接把**文字**交給 client library：

```python
from openai import OpenAI

client = OpenAI()   # 讀環境變數 OPENAI_API_KEY

# ✅ 正確：送文字，tokenize 在 OpenAI 的 server 上做
resp = client.embeddings.create(
    model="text-embedding-3-small",
    input="I'm debugging Java",
)
vector = resp.data[0].embedding
```

不要自己先 tokenize 再送 ID：

```python
import tiktoken

# ⚠️ 不建議：自己 encode 再送 ID，等於把配對的責任攬到自己身上
ids = tiktoken.encoding_for_model("text-embedding-3-small").encode("I'm debugging Java")
client.embeddings.create(model="text-embedding-3-small", input=ids)

# ❌ 錯誤：拿別的 tokenizer 的 ID（這裡是 MiniLM 的），client 照樣送出
client.embeddings.create(
    model="text-embedding-3-small",
    input=[101, 1045, 1005, 1049, 2139, 8569, 12588, 9262, 102],
)
```

實測：把 HTTP client 換成假的，攔截這三次呼叫實際送出的 request body（**沒有真的送出**）：

```text
A url : POST https://api.openai.com/v1/embeddings
A body: {'model': 'text-embedding-3-small', 'input': "I'm debugging Java", 'encoding_format': 'base64'}
tiktoken encoding: cl100k_base [40, 2846, 28803, 8102]
B body: {'model': 'text-embedding-3-small', 'input': [40, 2846, 28803, 8102], 'encoding_format': 'base64'}
C body: {'model': 'text-embedding-3-small', 'input': [101, 1045, 1005, 1049, 2139, 8569, 12588, 9262, 102], 'encoding_format': 'base64'}
```

- **送文字時，client 沒有在本機 tokenize**：A 的 `input` 就是原文字串，tokenize 確實留給 server。
- **API 也接受 token ID**：B 送的是 `cl100k_base` 的 ID，和 <u>Section 1.3</u> cl100k 切出來的 `40 2846 28803 8102` 一樣。
- **Client 不會檢查 ID 是哪個 tokenizer 產生的**：C 把 MiniLM 的 ID 原封不動送出去，沒有任何錯誤。
    - Server 收到後會怎樣這次沒有測（沒有 API key）。推論會和 <u>Section 1.3</u> 一樣，查到別的字、產生沒意義的 vector，因為這些 ID 都在 cl100k 的範圍內。
- `encoding_format: 'base64'` 是 client 自動加的：vector 用 base64 傳回來再在本機解開，`resp.data[0].embedding` 拿到的仍是 float list（讀 client 行為推論，未查證原始碼）。

> 送文字，就不可能配錯；送 ID，配對要自己負責。

---
### 2.3 怎麼設定：Hugging Face

```python
from transformers import AutoTokenizer, AutoModel

# 兩個元件都指向「完全相同」的 repo 字串
model_name = "sentence-transformers/all-MiniLM-L6-v2"

tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModel.from_pretrained(model_name)
```

- 更簡單的做法是 `SentenceTransformer(model_name)`：一次載入 tokenizer、model 和 pooling 設定（見 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 4.3</u>）。

---
### 2.4 細節：第一次慢、之後快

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

Tokenizer 和 embedding model 在**哪台機器上跑**：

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
    Note over API: ① OpenAI 的 tokenizer（cl100k_base）：文字 → ID<br>② embedding model：ID → vector
    API-->>App: JSON：float Array
    App->>DB: 存文字 + vector
```

- ①② 就是 <u>Section 0.2</u> 的兩步，只是搬到 provider 的 server 上跑：你送出的是文字，看不到中間的 ID。
- Tokenizer 和 embedding model 都由 provider 管理，所以送文字不可能配錯；`cl100k_base` 是根據 <u>Section 2.2</u> 的 `tiktoken.encoding_for_model()` 推論的，server 內部無法直接驗證。
- Local 的版本沒有中間那一段：tokenizer 和 embedding model 都在 app 的同一個 process 裡跑。

---
### 3.3 實測：Chroma 的兩個 Hugging Face embedding function

| Embedding function | 在哪裡跑 | 實測 |
| :-- | :-- | :-- |
| `SentenceTransformerEmbeddingFunction` | **Local**（`device="cpu"` 預設） | 在 `HF_HUB_OFFLINE=1` 下正常輸出 384 維，前 3 維 `[0.0137, 0.0288, -0.0444]`，和 `SentenceTransformer.encode()` 相同 |
| `HuggingFaceEmbeddingFunction` | **Cloud**（Hugging Face Inference API） | 沒給 key：`ValueError: The CHROMA_HUGGINGFACE_API_KEY environment variable is not set.`；給了 key，會 POST 到下面的 URL |

攔截到的請求：

```text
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

- 第一個問題就決定大半：文字不能送出機器，就只能選 local。
- 虛線是常見誤會：`HuggingFaceEmbeddingFunction` 名字像 local，其實會把文字送出去。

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
- 不管哪一種，**建 collection 和查詢都要用同一個 embedding function**，見 [04-vectors-in-rag.md](04-vectors-in-rag.md) <u>Section 4.1</u>。
