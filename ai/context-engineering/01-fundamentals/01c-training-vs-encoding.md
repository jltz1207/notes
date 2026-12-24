---
title: Tokenizer 的 training vs encoding（編字典 vs 查字典）
aliases: [tokenizer training, encoding, 編字典, 查字典, BpeTrainer]
tags: [context-engineering, tokenizer, bpe]
created: 2026-10-21
related:
  - "[[01-tokenization]]"
  - "[[01a-corpus]]"
  - "[[01b-bpe]]"
---
# Tokenizer 的 training vs encoding

> [!summary] TL;DR
> - **Training = 編字典，只做一次**：讀語料，學出有順序的 merge rules 和 vocab。**Encoding = 查字典，每次輸入都做**：照學好的 merge 把文字切成 token，字典不變（<u>Section 1</u>）。
> - **語料決定切法**：同 6 個字、只改出現次數，`contextual` 在語料 A 切成 10 個 token，在 `context` 比較常見的語料 B 只要 5 個（實測，<u>Section 2</u>）。
> - **Encoding 不會學**：`contextual` encode 10 萬次，結果每次都一樣、merge rules 一條都沒變；自訓 tokenizer 和 Qwen2.5 encode 1 萬次前後，vocab 大小都不變（實測，<u>Section 3</u>）。
> - **語料沒見過的文字切得碎**：用本資料夾 4 篇筆記（98,137 bytes）自訓一個 2,000 詞的 tokenizer。語料裡出現 7 次的句子切成 9 個 token，跟 Qwen2.5 一樣；沒出現過的 `The quick brown fox...` 切成 28 個，Qwen2.5 只要 10 個（實測，<u>Section 2.4</u>）。
> - **成本差好幾個數量級**：自訓 tokenizer 的 training 花 0.11 秒，encode 一句約 11 微秒，差約 1 萬倍（實測，<u>Section 4</u>）。

> [!info] 查證
> - 查證日期：2026-10-21；Python 3.14.6、tokenizers 0.23.3、huggingface_hub 2.2.0，在 scratchpad 的拋棄式 venv 執行，CPU only。
> - <u>Section 2.2</u>、<u>Section 3.2</u> 的玩具 BPE 用的是 [01b-bpe.md](01b-bpe.md) <u>Section 3.2</u> 同一份 `pair_counts` / `merge` / `encode`，語料 A 也就是 01b 的玩具語料。
> - <u>Section 2.4</u>、<u>Section 3.2</u>、<u>Section 4.2</u> 的自訓 tokenizer 是 HF `tokenizers` 的 `BpeTrainer`（ByteLevel pre-tokenizer、`vocab_size=2000`）。語料是當時 `01-fundamentals/` 裡的 `01-tokenization.md`、`02-attention.md`、`03-kv-cache.md`、`04-long-context-quality.md`，共 98,137 bytes。
> - 時間是在這台筆電上量的，只看數量級，不代表其他機器。
> - <u>Section 1.2</u> 的 mermaid 未經 `mermaid.parse()` 驗證（環境沒有 node）。

---
## 1. 兩件事各在做什麼

### 1.1 為什麼要分清楚

讀者常會問：**tokenizer 什麼時候在學，什麼時候只是在用？**

用 [01b-bpe.md](01b-bpe.md) 的比喻：

- **Training = 編字典**：讀一大批語料，數出常見片段，寫成有順序的 merge rules。建 tokenizer 時做**一次**，編好就固定。
- **Encoding = 查字典**：拿到一段文字，照字典的規則切成 token、換成 ID。**每次**輸入都做，字典不會因此改變。

> 語料只影響編字典，不影響查字典（[01a-corpus.md](01a-corpus.md) <u>Section 1.2</u>）。

分不清楚會誤會兩件事：

- **以為 prompt 會讓 tokenizer 學到東西**：你在 prompt 裡打 100 萬次 `contextual`，它也不會變成 1 個 token，因為 encoding 不會改字典（<u>Section 3</u>）。
- **以為 token 數只看文字本身**：同一段文字切成幾個 token，是當初 **training 用的語料**決定的。換一個語料編出來的字典，切法就不同（<u>Section 2</u>）。

---
### 1.2 圖解：玩具語料 A 和 `contextual`

```mermaid
flowchart LR
    subgraph T["① Training：建 tokenizer 時做一次"]
        C["語料 A：token x8、tokens x6、<br>tokenize x4、tokenizer x3、<br>context x5、contexts x2"] -->|"數 pair、合併最常見的，共 8 輪"| M["8 條 merge rules：<br>1. t + o（21 次）<br>...<br>8. x + t（7 次）"]
    end
    subgraph E["② Encoding：每次輸入都做"]
        I["contextual"] -->|"拆成字母，照 1 到 8 的順序套用"| O["c o n t e xt u a l /w<br>10 tokens"]
    end
    M ==>|"merge rules 固定下來，只讀不寫"| I
```

- ① 的輸出（8 條 merge rules）就是 ② 唯一的依據；② 跑幾次都只讀不寫，所以箭頭是單向的。
- `contextual` 只用到第 8 條（`x + t`），所以切成 10 個 token：語料 A 裡 `context` 不常見，沒學到更大的片段（<u>Section 2</u>）。
- `/w` 是結尾標記 `</w>`（mermaid label 不能放 `<` `>`）。

---
### 1.3 對照表

| | Training（編字典） | Encoding（查字典） |
| :-- | :-- | :-- |
| 什麼時候做 | 建 tokenizer 時，在訓練模型**之前** | 每次把文字送進模型前；模型輸出後 decode 反過來查 |
| 做幾次 | 一次，之後固定 | 每段輸入一次 |
| 輸入 | 語料（一大批文字，例如玩具語料 A） | 一段文字（例如 `contextual`） |
| 輸出 | 有順序的 merge rules + vocab | token 序列 + token ID |
| 會不會改字典 | **會**：字典就是它產出的 | **不會**（<u>Section 3</u>） |
| 由誰做 | 模型開發者，一般使用者碰不到 | 每次呼叫模型或 API 時都會做 |
| 成本 | 自訓 2,000 詞：0.11 秒 | 一句約 11 微秒（<u>Section 4</u>） |
| Pre-tokenization | 有：先切 chunk，merge 不跨 chunk | 有：用同一條 regex 切，再在 chunk 裡套 merge |
| 特殊 token | training 結束後才加入，不是合併出來的（[01b-bpe.md](01b-bpe.md) <u>Section 2.1</u>） | 照字典直接對應 ID，例如 `<\|im_start\|>` |

- Pre-tokenization 兩邊都用同一條 regex（[01-tokenization.md](01-tokenization.md) <u>Section 4.1</u>）。**推論**：如果兩邊的切法不一樣，encoding 時就會出現 training 沒看過的 chunk 邊界，學到的 merge 會對不上。

---
## 2. 實測：換一份語料，同一個字切法就不同

### 2.1 為什麼要注意

Encoding 的結果完全取決於 training 學到什麼。所以：

- **你沒辦法在 encoding 時改善切法**：只能換一個 tokenizer，也就是換一份語料重新 training
- **同一個字在不同 tokenizer 的成本不同**，原因要回頭看各自的語料（[01-tokenization.md](01-tokenization.md) <u>Section 2.4</u>）

---
### 2.2 實測：語料 A vs 語料 B

兩份語料用同樣 6 個字，只改出現次數：

- **語料 A**：[01b-bpe.md](01b-bpe.md) 的玩具語料，`token` 系列 21 次、`context` 系列 7 次
- **語料 B**：反過來，`context` 系列 14 次、`token` 系列 9 次

```python
A = {"token": 8, "tokens": 6, "tokenize": 4, "tokenizer": 3, "context": 5, "contexts": 2}
B = {"token": 5, "tokens": 2, "tokenize": 1, "tokenizer": 1, "context": 8, "contexts": 6}
```

各自 train 8 輪，學到的 merge rules（實測）：

```text
語料 A                                  語料 B
merge 1: t + o       → to       (21)    merge 1: x + t       → xt       (14)
merge 2: to + k      → tok      (21)    merge 2: t + e       → te       (14)
merge 3: tok + e     → toke     (21)    merge 3: te + xt     → text     (14)
merge 4: toke + n    → token    (21)    merge 4: o + n       → on       (14)
merge 5: token + </w>→ token</w> (8)    merge 5: on + text   → ontext   (14)
merge 6: s + </w>    → s</w>     (8)    merge 6: c + ontext  → context  (14)
merge 7: z + e       → ze        (7)    merge 7: t + o       → to        (9)
merge 8: x + t       → xt        (7)    merge 8: to + k      → tok       (9)
```

再用兩本字典 encode 同樣兩個字（兩個字都不在語料裡）：

```text
                 語料 A 的字典                                     語料 B 的字典
contextual       c | o | n | t | e | xt | u | a | l | </w>  10 個    context | u | a | l | </w>                        5 個
tokenization     token | i | z | a | t | i | o | n | </w>    9 個    tok | e | n | i | z | a | t | i | on | </w>    10 個
```

---
### 2.3 怎麼讀

- **8 個名額給了誰，由語料決定**：語料 A 把前 4 輪都給了 `token`；語料 B 把前 6 輪都給了 `context`，一路合到完整的 `context`。
- **同一個字，切法差一倍**：`contextual` 在 A 是 10 個 token，在 B 只要 5 個。encode 的程式碼完全一樣，差別只在字典。
- **好處是用壞處換來的**：B 的 `context` 變便宜，`tokenization` 卻從 9 個變 10 個，因為 B 只剩 2 輪給 `token` 系列，只合到 `tok`。
- B 的 `tokenization` 最後是 `on`，不是 `o n`：merge 4 學到的 `o + n` 也套用到了字尾。

> Encoding 沒有自己的判斷，它只會照 training 留下的規則切。

---
### 2.4 實測：真實套件，語料裡有 vs 沒有的句子

用本資料夾當時的 4 篇筆記（98,137 bytes）訓練一個 2,000 詞的 BPE tokenizer，再和 Qwen2.5（151,665 詞）比較兩句英文：

```python
from tokenizers import Tokenizer, models, trainers, pre_tokenizers

tk = Tokenizer(models.BPE())
tk.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
tk.train(files, trainers.BpeTrainer(vocab_size=2000,
                                    initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
```

```text
'Context engineering decides what goes into the prompt.'   語料裡出現 7 次
  自訓：  9  ['Context', ' engineering', ' decides', ' what', ' goes', ' into', ' the', ' prompt', '.']
  Qwen2.5：9  ['Context', ' engineering', ' decides', ' what', ' goes', ' into', ' the', ' prompt', '.']

'The quick brown fox jumps over the lazy dog.'             語料裡出現 0 次
  自訓：  28 ['The', ' ', 'qu', 'i', 'c', 'k', ' b', 'ro', 'wn', ' f', 'o', 'x', ' ', 'j', 'ump', 's', ' o', 'v', 'er', ' the', ' ', 'la', 'z', 'y', ' ', 'do', 'g', '.']
  Qwen2.5：10 ['The', ' quick', ' brown', ' fox', ' jumps', ' over', ' the', ' lazy', ' dog', '.']
```

- **第一句看不出差別**：這句是 [01-tokenization.md](01-tokenization.md) <u>Section 1.1</u> 的例句，在語料裡出現 7 次，所以 2,000 詞的小字典也把每個字都合成了 1 個 token。
- **第二句差將近 3 倍**：語料裡沒有 `quick`、`fox`、`lazy` 這些字，自訓的字典只能拆成 `qu` `i` `c` `k` 這種碎片；Qwen2.5 的語料大得多，每個字都是 1 個 token。

> 測 tokenizer 要用它**沒見過**的文字；拿語料裡的句子來測，再小的字典看起來都很好。

---
## 3. 實測：encoding 不會學

### 3.1 為什麼要注意

這是「prompt 不是語料」（[01a-corpus.md](01a-corpus.md) <u>Section 1.2</u>）的直接證據：

- 同一個 tokenizer 版本，同一段文字每次切出來都一樣
- 用得再多，字典也不會變大、規則也不會變

---
### 3.2 實測

**玩具 BPE**：用語料 A 的字典把 `contextual` encode 10 萬次

```text
encode('contextual') x 100,000: all identical=True; merges unchanged=True; still 10 tokens
```

- 10 萬次的結果全部相同，8 條 merge rules 一條都沒變，`contextual` 還是 10 個 token。

**真實套件**：自訓 tokenizer 和 Qwen2.5，各 encode 同一句 1 萬次

```text
自訓（2,000）       vocab before/after 10k encodes：2000 / 2000
Qwen2.5（151,665）  vocab before/after 10k encodes：151665 / 151665
```

> Encoding 只讀字典，不寫字典：要讓 `contextual` 變成 1 個 token，唯一的方法是換一份 `contextual` 很常見的語料，重新 training。

---
## 4. 實測：成本差多少

### 4.1 為什麼要注意

- Training 只做一次，慢一點沒關係；encoding 每個請求都要做，必須很快。
- 所以 tokenizer 的 training 通常在模型開發時離線完成，使用者只會碰到 encoding。這是**推論**，依據是下面的成本差距。

---
### 4.2 實測

| 對象 | Training | Encoding 一次 | 差距 |
| :-- | --: | --: | --: |
| 玩具 BPE（6 個字、8 輪） | 74.5 µs | 4.6 µs（`contextual`） | 約 16 倍 |
| 自訓 BPE（98,137 bytes、2,000 詞） | 0.11 s | 11.3 µs（一句 9 個 token） | 約 1 萬倍 |
| Qwen2.5（151,665 詞） | 未公開 | 12.9 µs（同一句） | — |

- 玩具 BPE 的差距小，是因為語料只有 6 個字；語料一變大，training 的時間就跟著暴增。
- Qwen2.5 學了 151,387 條 merge rule（[01b-bpe.md](01b-bpe.md) <u>Section 2.5</u>），用的語料和花的時間都沒有公開（未查證）。但它 encode 一句只比 2,000 詞的自訓 tokenizer 慢一點點（12.9 vs 11.3 µs）。
- **推論**：vocab 大 75 倍，encode 時間卻只差約 14%，所以 encoding 的成本主要看輸入多長，跟字典大小關係不大。這只量了一句，沒有測不同長度。

> Training 的成本跟著語料長大；encoding 的成本跟著輸入長大。

---
## 5. 細節

- **特殊 token 不經過 training**：`<|im_start|>` 這類 token 是 training 結束後才人為加入的，encoding 時直接對應成 ID（[01b-bpe.md](01b-bpe.md) <u>Section 2.1</u>）。
- **「同一個 tokenizer」要看版本**：<u>Section 3</u> 證明同一份字典的結果是確定的。如果模型換了 tokenizer（例如 `cl100k_base` 換成 `o200k_base`），等於換了一本字典，同一段文字的 token 數就會變（[01-tokenization.md](01-tokenization.md) <u>Section 2.3</u>）。
- **Training 時的平手規則也會影響結果**：玩具 BPE 平手時依字典序挑；真實套件各有自己的規則（[01b-bpe.md](01b-bpe.md) <u>Section 3.3</u>）。換套件重新 training，即使語料一樣，字典也可能不同（**推論**，未實測）。
- **還有第三種 training**：本篇的 training 是 tokenizer 的 training。模型本身的 training 是另一件事：先用編好的字典把語料切成 token ID，再讓模型學預測下一個 token（[01a-corpus.md](01a-corpus.md) <u>Section 1.2</u>）。
