---
title: Embedding 怎麼產生（tokenize → lookup → transformer → pooling）
aliases: [static embedding, contextual embedding, mean pooling, CLS token, embedding matrix]
tags: [rag, embedding, transformer, pooling]
created: 2026-10-21
related:
  - "[[01-what-is-embedding]]"
  - "[[03-tokenizer-model-pairing]]"
  - "[[01-tokenization]]"
  - "[[02-attention]]"
---
# Embedding 怎麼產生

> [!summary] TL;DR
> - 一句話變成一個 vector 要經過 4 步：**① tokenize → ② lookup → ③ transformer → ④ pooling**。實測 `I'm debugging Java` 在 `all-MiniLM-L6-v2` 裡：9 個 token → `9 × 384`（static）→ `9 × 384`（contextual）→ `384`（Section 0）。
> - **② lookup 是查表**：embedding matrix `30522 × 384`，`java` 永遠拿第 9262 列。所以兩句裡的 `java` 在這一步完全一樣（cosine 1.0000）（Section 2）。
> - **③ transformer 讓 token 看到上下文**：6 層之後，兩個 `java` 的 cosine 降到 0.8839（Section 3）。
> - **④ pooling 把 9 個 vector 壓成 1 個**：這個 model 用 mean pooling，然後 normalize 成長度 1。改用 `[CLS]` 會得到明顯不同的 vector（cos 只有 0.6378 / 0.4084），所以 **pooling 方式要跟 model 訓練時一致**（Section 4）。
> - 和原筆記的差異：static 的 `java` **不是**「50% coffee、50% programming」，實測離 `software`（0.1959）比離 `coffee`（0.0767）近（Section 2.4）。

> [!info] 查證
> - 全篇實測：2026-10-21；Python 3.13.14、sentence-transformers 6.1.0、transformers 5.20.2、torch 2.14.1，model `sentence-transformers/all-MiniLM-L6-v2`，在 scratchpad 的拋棄式 venv 執行（CPU）。完整 code 在 Section 5。
> - Running example 和 [01-what-is-embedding.md](01-what-is-embedding.md) 相同：**A = `I'm drinking a hot Java`**、**B = `I'm debugging Java`**。
> - 只測了一個 model。OpenAI、Gemini 等 API model 的內部架構沒有公開，本篇的 shape 和 pooling 方式不一定適用於它們。

---
## 0. 一步一步看：`I'm debugging Java` 怎麼變成 384 個數字

```mermaid
flowchart LR
    T["B：I'm debugging Java"] -->|"① tokenize"| K["9 個 token ID<br>101 1045 1005 1049 2139 8569 12588 9262 102"]
    K -->|"② lookup"| S["9 × 384<br>static embedding"]
    S -->|"③ 6 層 transformer"| C["9 × 384<br>contextual embedding"]
    C -->|"④ mean pooling + normalize"| V["384<br>[0.0137, 0.0288, -0.0444, ...]"]
```

- ① 和 ② 只看「這是哪個字」，③ 才開始看上下文。
- shape 從頭到尾只在 ④ 改變：**每個 token 一個 vector → 整句一個 vector**。
- Vector DB 存的是 ④ 的結果（見 [04-vectors-in-rag.md](04-vectors-in-rag.md)）。

---
## 1. Tokenization

### 1.1 在做什麼？

把文字切成 token（模型認得的最小零件），再把每個 token 換成整數 ID。

- 常見的字是 1 個 token
- 少見的字會被切成幾段 subword
- Tokenizer 怎麼學出這份零件清單，見 [01-tokenization.md](../../../../context-engineering/01-fundamentals/01-tokenization.md) 和 [01b-bpe.md](../../../../context-engineering/01-fundamentals/01b-bpe.md)

---
### 1.2 實測

| | A：`I'm drinking a hot Java` | B：`I'm debugging Java` |
| :-- | :-- | :-- |
| tokens | `[CLS]` `i` `'` `m` `drinking` `a` `hot` `java` `[SEP]` | `[CLS]` `i` `'` `m` `de` `##bu` `##gging` `java` `[SEP]` |
| IDs | `101 1045 1005 1049 5948 1037 2980 9262 102` | `101 1045 1005 1049 2139 8569 12588 9262 102` |

- **`[CLS]`（101）和 `[SEP]`（102）** 是 tokenizer 自動加在頭尾的特殊 token，不是你的文字。
- **`##`** 是 WordPiece 的標記：表示「接在前一段後面，中間沒有空白」。`debugging` 不在 vocab 裡，被切成 `de` + `##bu` + `##gging`。
- **全部變小寫**：這個 tokenizer 的 `do_lower_case=True`，`Java` 變成 `java`。
- 兩句的 `java` 都是 **ID 9262**：到這一步為止，model 分不出它是咖啡還是程式語言。

> [!note] 和原筆記的差異
> 原筆記用 `Jason is Cupidizing the payroll` 當例子，列出 `["Jason", " is", " Cupid", "izing", ...]` 和 ID `[34211, 318, 15420, ...]`，但沒寫是哪個 tokenizer。其中 `318`（` is`）、`262`（` the`）和 GPT-2 vocab 相符，其他 ID 無法對上，已改用上面的實測。另外 MiniLM 用的是 **WordPiece**，不是 BPE；兩者都是 subword tokenizer，但合併規則不同。

---
## 2. Lookup：static embedding

### 2.1 查字典

把 embedding matrix 想成一本**字典**：

- 每一列 = 一個 token（共 30,522 列，就是 vocab 大小）
- 每一欄 = 一個維度（共 384 欄）
- **查字典 = 用 token ID 當列號，拿出那一列的 384 個數字**

| 名詞 | 形狀 | 在字典比喻裡是 |
| :-- | :-- | :-- |
| Token ID | scalar（整數） | 頁碼，例如 `9262` |
| Embedding | vector（1D，384 個 float） | 那一頁的內容 |
| Embedding matrix | matrix（2D，`30522 × 384`） | 整本字典；`matrix[9262]` 就是 `java` 那一列 |

> 這一步的 vector 叫 **static embedding**：同一個 token 不管出現在哪句話，拿到的都是同一列。

---
### 2.2 實測

```
word_embeddings shape: (30522, 384)
id of 'java': 9262
first 5 dims of row 'java': [0.0164, -0.092, 0.0013, -0.0003, -0.1965]
```

- 原筆記說的「50,000 rows × 1,536 columns」是把 GPT-2 的 vocab 大小（約 5 萬）和 OpenAI 的維度（1536）湊在一起，沒有對應的真實 model。真實數字要看各 model 的 `config.json`（`vocab_size`、`hidden_size`）。

---
### 2.3 每一維代表什麼？

直覺上可以想成每一欄是一個「語意特徵」。下表是**示意**，不是實測：

| 維度 | 特徵（概念上） | `Python` | `Snake` |
| :-- | :-- | :-- | :-- |
| Dim 1 | 是動物嗎？ | -0.95（否） | +0.92（是） |
| Dim 2 | 和科技有關嗎？ | +0.88（是） | -0.85（否） |
| Dim 3 | 有毒嗎？ | 0.01（中性） | +0.75（是） |

- 真實 model 的維度**通常無法這樣命名**：一個概念散在很多維裡，一維也混著很多概念。
- 能實際觀察的是**整個 vector 之間的距離**，見 Section 2.4。

---
### 2.4 實測：static 的 `java` 靠近誰？

| 比較 | cosine |
| :-- | --: |
| `java` vs `python` | 0.2571 |
| `java` vs `software` | 0.1959 |
| `java` vs `coffee` | 0.0767 |
| `java` vs `snake` | -0.0256 |

- 在這個 model 裡，static 的 `java` 偏向程式語言，幾乎不靠近 `coffee`。
- 所以 A 句（喝咖啡）的意思**不可能只靠 lookup 得到**，要靠 Section 3 的上下文。

> [!note] 和原筆記的差異
> 原筆記說 static 的 Java「大約 50% Coffee、50% Programming」。在 `all-MiniLM-L6-v2` 上不成立：離 `software` 0.1959、離 `coffee` 0.0767。這只是一個 model 的結果，其他 model 的 static vector 可能不同。

---
### 2.5 細節：BERT 的 embedding layer 不只查表

實測 `model.embeddings`：

```
BertEmbeddings(
  (word_embeddings): Embedding(30522, 384, padding_idx=0)
  (position_embeddings): Embedding(512, 384)
  (token_type_embeddings): Embedding(2, 384)
  (LayerNorm): LayerNorm((384,), ...)
  (dropout): Dropout(p=0.1, inplace=False)
)
```

- 送進 transformer 之前，word embedding 還會加上 **position embedding**（第幾個位置）和 token type embedding，再做 LayerNorm。
- 所以「static」嚴格來說只指 `word_embeddings` 那張表；加上 position 後，同一個字在不同位置會略有不同。本篇的兩個 `java` 剛好都在位置 7。

---
## 3. Transformer：contextual embedding

### 3.1 為什麼要注意

Lookup 之後，兩句的 `java` 一模一樣。Model 需要一個機制讓每個 token **看其他 token**，把自己往正確的意思推：

- A 句有 `drinking`、`hot` → `java` 應該往「飲料」移
- B 句有 `debugging` → `java` 應該往「軟體」移

這就是 transformer 在做的事：**static embedding ⇒ contextual embedding**，shape 不變（`9 × 384` 進、`9 × 384` 出）。

---
### 3.2 每一層裡有什麼

實測 `all-MiniLM-L6-v2` 有 **6 層**，每一層都一樣：

```mermaid
flowchart LR
    I["9 × 384"] --> SA["Multi-head self-attention<br>Q、K、V 各 384 → 384"]
    SA --> FF["Feed-forward network<br>384 → 1536 → 384"]
    FF --> O["9 × 384"]
    O -.->|"重複 6 次"| I
```

- **Self-attention**：每個 token 決定要從哪些 token 讀資訊（`java` 讀到 `debugging`）。原理見 [02-attention.md](../../../../context-engineering/01-fundamentals/02-attention.md)。
- **Feed-forward network**：每個 token 各自做一次非線性轉換，不和其他 token 交流。

> [!note] 和原筆記的差異
> 原筆記寫「main 3 layers：Self-Attention、Multi-Head Attention、Feed-Forward Network」。實際上 self-attention 和 multi-head 是**同一個元件**（multi-head 是 self-attention 分成多個 head 平行算）；每一層 = 1 個 multi-head self-attention + 1 個 FFN，然後重複 N 層。

---
### 3.3 圖解：兩個 `java` 的 before / after

```mermaid
flowchart TB
    subgraph before["② lookup 之後"]
        A1["A 的 java<br>第 9262 列"] ---|"cos 1.0000（同一列）"| B1["B 的 java<br>第 9262 列"]
    end
    subgraph after["③ 6 層 transformer 之後"]
        A2["A 的 java<br>讀到 drinking、hot"] ---|"cos 0.8839"| B2["B 的 java<br>讀到 de ##bu ##gging"]
    end
    before ==>|"-0.1161（被上下文推開）"| after
```

- 同一個 token ID，經過 transformer 後**不再相同**，這就是「contextual」。
- 只推開到 0.8839：單一 token 的 vector 還是保有大量「我是 java」的資訊。兩句整體的差異更大（0.4997，Section 4.4），因為句子裡其他 token 也不一樣。

---
### 3.4 實測

| 比較 | cosine |
| :-- | --: |
| `java`@A vs `java`@B，lookup 之後 | 1.0000 |
| `java`@A vs `java`@B，transformer 之後 | 0.8839 |
| `java`@A vs 單字 `coffee` | 0.1662 |
| `java`@B vs 單字 `coffee` | 0.1179 |
| `java`@A vs 單字 `software` | 0.1882 |
| `java`@B vs 單字 `software` | 0.1972 |

- 方向對：A 的 `java` 比 B 的更靠近 `coffee`（0.1662 vs 0.1179）。
- **但差距很小，這組 token 對單字的比較不太能下結論**。單字 `coffee` 是另外跑一次 `[CLS] coffee [SEP]` 取出來的，上下文不同，不是好的參照點。清楚的差異要看 Section 4.4 的整句比較。

---
### 3.5 Static vs contextual 對照

| | ② Static embedding | ③ Contextual embedding |
| :-- | :-- | :-- |
| 依賴什麼 | 只看 token ID | 看同一句的所有 token |
| 同一個字 | `split` 永遠是同一組數字 | `split a string` 的 `split` ≠ `split the bill` 的 `split` |
| 知道什麼 | 這個字一般是什麼意思 | 在這句話裡的意圖和文法角色 |
| 在空間裡的位置 | 固定的錨點 | 被上下文推拉過的動態座標 |

原筆記的另一個例子（未實測）：
- **Static** 看到 `Jason`、`is`、`coding`，只知道它們是人、動詞、動作。
- **Contextual**（self-attention）知道 `Jason` 是執行 `coding` 的**主詞**，把兩者的資訊連起來。

---
## 4. Pooling：9 個 vector 壓成 1 個

### 4.1 為什麼要注意

Transformer 之後，每個 token 都有一個高品質的 vector（`9 × 384`）。但 vector DB 通常要的是**一段文字一個 vector**（`384`），才能拿來和 query 比較。

Pooling 就是把多個 token vector 合成一個。

---
### 4.2 Mean pooling：取平均

```mermaid
flowchart LR
    H["9 × 384<br>[CLS] i ' m de ##bu ##gging java [SEP]"] -->|"每一維對 9 個 token 取平均<br>（用 attention mask 排除 padding）"| M["384"]
    M -->|"normalize 成長度 1"| V["384，norm 1.0000<br>[0.0137, 0.0288, -0.0444, ...]"]
```

- **為什麼取平均**：每個 token 都對最後的「味道」有貢獻。如果一句話大部分 token 都偏向「技術」，平均之後整句也會被拉到技術那一區。
- 實測 `all-MiniLM-L6-v2` 的設定：

```
modules: ['Transformer', 'Pooling', 'Normalize']
pooling config: {'embedding_dimension': 384, 'pooling_mode': 'mean', 'include_prompt': True}
```

- 自己手算 mean pooling + normalize，和 `SentenceTransformer.encode()` 的結果比較，A、B 兩句的 cosine 都是 **1.000000**：`encode()` 做的就是這件事。

---
### 4.3 另一種做法：`[CLS]` token

有些 model（例如原始的 BERT）不取平均，而是用開頭那個特殊 token `[CLS]`（Classification）的 vector 代表整句：

- 因為 self-attention，`[CLS]` 在每一層都「聽」過其他所有 token，到最後一層時已經吸收了整句的摘要。
- **優點**：最快，直接拿第一個 vector，其他丟掉。
- **缺點**（原筆記說法，未實測）：句子很長時，mean pooling 通常比單一 `[CLS]` 更能保留細節。

實測：在同一個 model 上，`[CLS]` vector 和 mean pooling vector 差很多：

| 句子 | cos(`[CLS]`, mean) |
| :-- | --: |
| A：`I'm drinking a hot Java` | 0.6378 |
| B：`I'm debugging Java` | 0.4084 |

> [!warning] Pooling 方式要和 model 一致
> `all-MiniLM-L6-v2` 是用 mean pooling 訓練的；自己改用 `[CLS]` 拿到的是另一個 vector，和這個 model 的其他 embedding 不在同一套座標裡（推論，根據上表 0.6378 / 0.4084 和 pooling config）。用 `SentenceTransformer` 載入時會讀 model 自帶的 pooling 設定，自己用 `AutoModel` 拼時要自己照做。

---
### 4.4 實測：最後的整句 vector

| 比較 | cosine |
| :-- | --: |
| A vs B | 0.4997 |
| A vs `coffee` | 0.3952 |
| B vs `coffee` | 0.0758 |
| A vs `programming` | 0.2461 |
| B vs `programming` | 0.3766 |

- 從 lookup 的 1.0000 → token 層的 0.8839 → 整句的 0.4997：兩個 `Java` 句被一路分開。
- A 靠近 `coffee`、B 靠近 `programming`：**語意被正確分開了**，這是 vector search 能用的前提。

---
### 4.5 細節

- **長度上限**：實測 `max_seq_length = 256`（token）。超過的部分會被截斷，不會進入 vector（截斷行為引自 sentence-transformers 文件，未實測）。這也是 chunk 不能太大的原因之一，見 [chunk-size-selection.md](../chunking-splitter/chunk-size-selection.md)。
- **API model 的 pooling 不公開**：OpenAI、Gemini 沒有說它們用哪種 pooling；用 API 時你拿到的就是最終 vector，不需要也無法自己 pool。

---
## 5. 實測 code

```python
import torch
import torch.nn.functional as F
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer, AutoModel

NAME = "sentence-transformers/all-MiniLM-L6-v2"
tok = AutoTokenizer.from_pretrained(NAME)
model = AutoModel.from_pretrained(NAME)
st = SentenceTransformer(NAME)

A = "I'm drinking a hot Java"
B = "I'm debugging Java"

# ① tokenize
for s in (A, B):
    enc = tok(s)
    print(tok.convert_ids_to_tokens(enc["input_ids"]), enc["input_ids"])

# ② lookup：static embedding
W = model.embeddings.word_embeddings.weight          # (30522, 384)
jid = tok.convert_tokens_to_ids("java")              # 9262
for w in ("coffee", "software", "python", "snake"):
    wid = tok.convert_tokens_to_ids(w)
    print(w, F.cosine_similarity(W[jid], W[wid], dim=0).item())

# ③ transformer：contextual embedding
def hidden(s):
    enc = tok(s, return_tensors="pt")
    with torch.no_grad():
        return enc, model(**enc).last_hidden_state[0]   # (9, 384)

encA, hA = hidden(A)
encB, hB = hidden(B)
iA = encA["input_ids"][0].tolist().index(jid)
iB = encB["input_ids"][0].tolist().index(jid)
print(F.cosine_similarity(hA[iA], hB[iB], dim=0).item())   # 0.8839

# ④ pooling
def mean_pool(enc, h):
    m = enc["attention_mask"][0].unsqueeze(-1).float()
    return (h * m).sum(0) / m.sum()

for s, enc, h in ((A, encA, hA), (B, encB, hB)):
    mp = mean_pool(enc, h)
    lib = torch.tensor(st.encode(s))
    print(F.cosine_similarity(F.normalize(mp, dim=0), lib, dim=0).item())  # 1.000000
    print(F.cosine_similarity(h[0], mp, dim=0).item())                     # [CLS] vs mean

eA, eB = st.encode([A, B], convert_to_tensor=True)
print(F.cosine_similarity(eA, eB, dim=0).item())          # 0.4997
```
