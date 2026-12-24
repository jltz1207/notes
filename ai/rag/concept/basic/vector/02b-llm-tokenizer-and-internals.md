---
title: LLM 的 tokenizer 與內部流程（encode、decode、LM head）
aliases: [encode decode, LLM tokenizer, LM head, tie_word_embeddings]
tags: [rag, embedding, tokenizer, llm]
created: 2026-10-21
related:
  - "[[02-how-embedding-is-made]]"
  - "[[03-tokenizer-model-pairing]]"
  - "[[01-tokenization]]"
---
# LLM 的 tokenizer 與內部流程

> [!summary] TL;DR
> - 前提：tokenizer 不在 model 的權重裡，`tokenizer.json` 和 `model.safetensors` 是兩個檔案，見 [03-tokenizer-model-pairing.md](03-tokenizer-model-pairing.md) <u>Section 0</u>。
> - **LLM 也一樣**，而且兩頭都要用 tokenizer：encode（文字 → ID）→ model → decode（ID → 文字）。用 API 時 tokenizer 在服務商那邊跑，所以感覺不到（<u>Section 1</u>）。
> - **問 LLM 時，內部一定會做 embedding lookup 和 transformer**：Qwen2.5-0.5B 是 `151936 × 896` 的表加 24 層。和 embedding model 的差別在最後一步：不做 pooling，改用 LM head 預測下一個 token，而且每生成一個 token 就跑一次（config 實測，生成未實測，<u>Section 2</u>）。
> - **RAG 的 embedding model 是另一個 model**，只有檢索時才需要。RAG 裡有兩套 tokenizer：同一句 `I'm debugging Java`，MiniLM 切成 9 個 token，Qwen2.5 只切成 4 個；兩套互不相干（實測，<u>Section 3</u>）。
> - **Embedding model 和 LLM 可以不同家**：兩者之間只傳文字。必須一致的是 indexing 和 query 用同一個 embedding model，以及每個 model 配自己的 tokenizer（<u>Section 3.1</u>）。

> [!info] 查證
> - 實測：2026-10-21；Python 3.14.4、tokenizers 0.23.3、huggingface_hub 2.2.0，在 scratchpad 的拋棄式 venv 執行（只裝 `tokenizers`，沒有裝 torch）。
> - 用到的兩個 repo：embedding model `sentence-transformers/all-MiniLM-L6-v2`，LLM `Qwen/Qwen2.5-0.5B-Instruct`（選它是因為 tokenizer 公開、檔案小）。
> - **沒有實際跑 LLM 生成**：<u>Section 1.1</u> 圖裡 model 那一步、<u>Section 2.2</u> 的 ④⑤⑥ 是示意。只實測了 tokenizer 的 encode / decode，以及讀兩個 model 的 `config.json`（沒有下載權重）。
> - Running example 和 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) 相同：**B = `I'm debugging Java`**。

---
## 1. LLM 也要 tokenizer：encode 和 decode

### 1.1 圖解：encode → model → decode

```mermaid
sequenceDiagram
    participant U as 你的程式
    participant T as tokenizer（Qwen2.5）
    participant M as LLM 權重（Qwen2.5）
    U->>T: ① encode：I'm debugging Java
    T->>M: 4 個 ID：40 2776 27703 7943
    M->>M: ② 每一步預測下一個 token ID（示意，未實測）
    M->>T: 生成的 token ID（示意）
    T->>U: ③ decode：ID 換回文字
```

- **Tokenizer 和 LLM 權重都屬於 Qwen2.5**：兩者來自同一個 repo `Qwen/Qwen2.5-0.5B-Instruct`，是配好的一對（檔案清單見 <u>Section 1.2</u>）。
- **兩頭都要用 tokenizer**：LLM 輸出的也是 token ID，要靠 tokenizer 換回文字。
- ① 和 ③ 是實測（<u>Section 1.2</u>），② 這次沒有跑。

---
### 1.2 實測：同一句在 LLM 的 tokenizer

```text
Qwen/Qwen2.5-0.5B-Instruct
  tokenizer files: ['merges.txt', 'tokenizer.json', 'tokenizer_config.json']
  weight files   : ['model.safetensors']
  tokens : ['I', "'m", 'Ġdebugging', 'ĠJava']
  ids    : [40, 2776, 27703, 7943]
  decode : "I'm debugging Java"
  vocab size: 151665
```

- **一樣是兩組檔案**：LLM 的 repo 也是 `tokenizer.json` 加上 `model.safetensors`。
- **`Ġ` 是空白**：Qwen 用 byte-level BPE，把「前面有空白」記在 token 的開頭（`ĠJava`）。
    - 和 WordPiece 的 `##` 剛好相反：`##` 標的是「前面**沒有**空白」（[02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 1.3</u> ③）。
- **Decode 能完整還原**：Qwen decode 回來是 `I'm debugging Java`，大小寫和空白都和原文一樣。
    - MiniLM 做不到：同一句 decode 回來是 `i ' m debugging java`（實測），因為 ① 已經轉成小寫，② 也把 `'` 切開了。
    - LLM 要把生成的 ID 換回給人看的文字，所以 tokenizer 必須能還原（推論，根據上面兩個 decode 結果）。

---
### 1.3 用 API 時

- **Tokenizer 在服務商的伺服器上跑**：用 Claude、OpenAI 時，`你送的是文字，回來的也是文字，看不到 ID`。
- **但它確實存在**：計費和 context window 都是用 token 數算的。
    - Anthropic 提供 token counting API，可以送出前先算 token 數（引自官方文件，未實測）。
    - Claude 的 tokenizer 沒有公開，所以本篇沒辦法像 Qwen 一樣印出它的 ID。
- **自己跑 open model 時**（Llama、Qwen），要自己載入 tokenizer、encode，再把 ID 傳給 model，和 [03-tokenizer-model-pairing.md](03-tokenizer-model-pairing.md) <u>Section 0.3</u> 的做法一樣（推論，這次沒有跑 LLM）。

> Tokenizer 不在 model 的權重裡，但永遠和 model 配對。換了 tokenizer，model 就看不懂了（見 [03-tokenizer-model-pairing.md](03-tokenizer-model-pairing.md)）。

---
## 2. 問 LLM 時，內部也要 embedding 和 transformer 嗎？

### 2.1 為什麼要注意

要。每次問 LLM，它**內部**一定會做 embedding lookup 和 transformer。但「embedding」這個字在這裡指兩種不同的東西：

- **LLM 內部的 embedding layer**：model 的第一層，把 ID 換成 vector，每次都有。
- **RAG 的 embedding model**：另一個獨立的 model，產生整句一個 vector，只有檢索時才用（<u>Section 3.1</u>）。

> 本節講的是前者。

---
### 2.2 圖解：Qwen2.5 處理 `I'm debugging Java`

```mermaid
flowchart TB
    T["I'm debugging Java"] -->|"① tokenizer（model 外面）"| ID["4 個 ID：40 2776 27703 7943"]
    ID -->|"② embedding lookup：151936 × 896 的表"| E["4 × 896"]
    E -->|"③ 24 層 transformer"| H["4 × 896"]
    H -->|"④ LM head：只用最後一個 token 的 vector"| L["151936 個分數（示意）"]
    L -->|"⑤ 選出下一個 token"| N["下一個 token ID（示意）"]
    N -.->|"⑥ 接到後面，回到 ② 再跑一次（示意）"| ID
```

- ①②③ 和 [02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 0</u> 的 ①②③ 是同一回事，只是表更大、層數更多。
- 差在 ④：embedding model 做 pooling，LLM 改用 LM head 預測下一個 token。
- ⑥ 的迴圈表示**每生成一個 token 就跑一次**；embedding model 只跑一次。
- 圖裡的 shape 來自 <u>Section 2.3</u> 的 config；④⑤⑥ 這次沒有實際跑。

---
### 2.3 實測：兩個 model 的 `config.json`

```text
Qwen/Qwen2.5-0.5B-Instruct {'architectures': ['Qwen2ForCausalLM'], 'vocab_size': 151936, 'hidden_size': 896, 'num_hidden_layers': 24, 'tie_word_embeddings': True}
sentence-transformers/all-MiniLM-L6-v2 {'architectures': ['BertModel'], 'vocab_size': 30522, 'hidden_size': 384, 'num_hidden_layers': 6, 'tie_word_embeddings': None}
```

- `vocab_size` × `hidden_size` 就是 ② 那張表的大小。
- `num_hidden_layers` 就是 ③ 的層數。
- `CausalLM` 表示這是用來「預測下一個 token」的 model。

---
### 2.4 和 embedding model 對照

| | Embedding model（MiniLM） | LLM（Qwen2.5-0.5B） |
| :-- | :-- | :-- |
| ② embedding lookup | `30522 × 384` | `151936 × 896` |
| ③ transformer | 6 層 | 24 層 |
| 最後一步 | **pooling**：9 個 vector 壓成 1 個 | **LM head**：最後一個 vector → 每個 token 的分數 |
| 輸出 | 一個 384 維 vector | 下一個 token |
| 跑幾次 | 一次 | 每生成一個 token 就跑一次 |

> 兩者都做 lookup 和 transformer；LLM 沒有 pooling，因為它不需要「整句一個 vector」，只要用最後一個位置預測下一個字。

---
### 2.5 細節

- **`tie_word_embeddings: True`**：Qwen 的 LM head 和 ② 的 embedding matrix 共用同一張表，「ID → vector」和「vector → 每個 ID 的分數」用同一份權重（推論，根據 config，沒有載入權重驗證）。
- **`vocab_size` 比 tokenizer 大**：config 是 151,936，tokenizer 是 151,665（<u>Section 1.2</u>），多出來的列沒有對應的 token。原因未查證，常見說法是為了對齊運算效率。
- **用 API 時**（Claude），①–⑥ 全在服務商那邊跑，你只看到文字進、文字出。

---
## 3. RAG 裡有兩套 tokenizer

### 3.1 什麼時候才需要 embedding model？

<u>Section 2</u> 的 embedding layer 是 LLM 內部的一層，每次都有。RAG 的 embedding model 是 LLM 之外的**另一個 model**，只有要檢索資料時才需要：

- **沒有 RAG**：直接問 LLM，只走 <u>Section 2.2</u> 的 ①–⑥；不需要 embedding model，也不需要 vector DB。
- **有 RAG**：先用 embedding model 把 query 變成 vector、到 vector DB 找 chunk，再把 query 加上 chunk 送進 LLM 走 ①–⑥。

> 「LLM 內部的 embedding layer」每次都有；「embedding model 產生的句子 vector」只有 RAG 檢索時才有。

---
**所以 embedding model 和 LLM 可以來自不同家**（例如本篇的 MiniLM + Qwen2.5，或 OpenAI `text-embedding-3-small` + Claude）：

- 兩個 model 之間只交換**文字**：embedding model 產生的 vector 只在 vector DB 裡比距離，從不送進 LLM。
- 送進 LLM 的是 chunk 的**原文**，LLM 用自己的 tokenizer 再切一次（<u>Section 3.3</u>）。

真正必須一樣的是另外兩組：

| 誰和誰 | 要一樣嗎？ | 不一樣會怎樣 |
| :-- | :-- | :-- |
| Embedding model vs LLM | **不用** | 沒影響，中間只傳文字 |
| Indexing 用的 embedding model vs query 用的 embedding model | **必須一樣** | 維度不同會報錯；維度相同則不報錯，但結果靜默變差（[04-vectors-in-rag.md](04-vectors-in-rag.md) <u>Section 4.1</u>） |
| 每個 model vs 它自己的 tokenizer | **必須一樣** | 查到別的字，cos 掉到 0.0168（[03-tokenizer-model-pairing.md](03-tokenizer-model-pairing.md) <u>Section 1.3</u>） |

> 換 LLM 不用重建 index；換 embedding model 就要重建整個 index（推論，根據上表第 2 列）。

選不同 model 時要注意：
- **長度上限用不同的尺量**：chunk 要同時塞得進 embedding model 的上限和 LLM 的 context window（<u>Section 3.4</u>）。
- **語言要兩邊都支援**：例如中文文件，embedding model 也要能處理中文，否則檢索就找錯；LLM 只看得到檢索回來的 chunk，換 LLM 也救不回來（推論，未實測中文）。

---
### 3.2 圖解：query time

```mermaid
flowchart TB
    Q["query：I'm debugging Java"]
    Q -->|"embedding 用"| E1["MiniLM tokenizer：9 個 token<br>de ##bu ##gging"]
    E1 --> E2["MiniLM model：384 維 vector"]
    E2 --> S["vector DB 找到相關 chunk"]
    S --> P["prompt = query + chunk"]
    Q --> P
    P -->|"LLM 用"| L1["Qwen tokenizer：4 個 token<br>Ġdebugging"]
    L1 --> L2["LLM 生成回答"]
```

- 同一句 query 被**兩套 tokenizer 各切一次**：一次給 embedding model 做檢索，一次給 LLM 生成回答。
- 兩套各配自己的 model，互不相干；MiniLM 的 ID 9262 送進 Qwen 沒有意義，反之亦然。

---
### 3.3 實測：token 數不同

| 文字 | MiniLM（WordPiece） | Qwen2.5（byte-level BPE） |
| :-- | --: | --: |
| `I'm debugging Java` | 9 | 4 |
| 一段 RAG prompt（見下方） | 26 | 22 |

```text
Context:
I'm drinking a hot Java
I'm debugging Java

Question: Which sentence is about programming?
```

- MiniLM 多出來的來自三處：`[CLS]` / `[SEP]`、把 `'` 切開、把 `debugging` 拆成 3 段。
- Qwen 的 vocab 有 151,665 個，比 MiniLM 的 30,522 大約 5 倍，所以 `debugging` 是一整個 token。
- Qwen 這裡沒有加任何特殊 token；實際對話時 chat template 會再加上角色標記（未實測）。

---
### 3.4 限制：兩個上限，用不同的尺量

- **Embedding model 的上限**：`all-MiniLM-L6-v2` 的 `max_seq_length = 256`，數的是 **MiniLM 的 token**（[02-how-embedding-is-made.md](02-how-embedding-is-made.md) <u>Section 4.5</u>）。
- **LLM 的 context window**：數的是 **LLM 自己的 token**。
- 所以同一個 chunk，在兩邊算出來的長度不同；設 `chunk_size` 時要先確定是拿哪一個 tokenizer 在數（推論，根據 <u>Section 3.3</u> 的 token 數差異）。
