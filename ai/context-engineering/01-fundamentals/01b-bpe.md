---
title: BPE（Byte-Pair Encoding 怎麼學出 vocabulary、怎麼切新字）
aliases: [BPE, byte-pair encoding, merge rules, 玩具語料, toy corpus]
tags: [context-engineering, tokenizer, bpe]
created: 2026-10-20
related:
  - "[[01-tokenization]]"
  - "[[01a-corpus]]"
  - "[[02-attention]]"
---
# BPE（Byte-Pair Encoding）

> [!summary] TL;DR
> - **BPE** 的 vocabulary 是從語料「學」出來的：反覆把最常一起出現的相鄰兩段合併成新 token。常見字串最後變成 1 個 token，少見字串被切碎。實測玩具語料（<u>Section 1.3</u>）：出現 21 次的 `token` 經 4 次 merge 變成 1 個 token；出現 7 次的 `context` 經 8 次 merge 後還是 7 段。
> - **每一輪都要用目前的切法重新數 pair**：合併會讓舊 pair 消失（第 2 輪 `o+k` 從 21 變 0）、新 pair 冒出（`to+k` 21 次）（實測，<u>Section 2.2</u>）。
> - **Vocab = 初始零件 + 每輪合併出來的 token，舊的不刪**：玩具語料 8 輪後 vocab 是 12 + 8 = 20 個；其中 `to`、`tok`、`toke` 等 7 個在語料最後的切法裡已經用不到，但還在 vocab 裡（實測，<u>Section 2.2</u>）。
> - Qwen2.5 的 vocab 151,665 = 256 個初始 byte + 151,387 條 merge rule + 22 個特殊 token（實測，<u>Section 2.5</u>）。
> - **Encode 照學到的順序套用 merge，不是挑最長的 token**：語料裡沒有的 `tokenization` 從 13 個零件變成 9 tokens（實測，<u>Section 3.1</u>）。
> - Training（<u>Section 2</u>）和 encoding（<u>Section 3</u>）的並排對照，以及換語料、重複 encode、成本的實測，見 [01c-training-vs-encoding.md](01c-training-vs-encoding.md)。

> [!info] 查證
> - 玩具 BPE（<u>Section 1.3</u>、<u>Section 2.1</u>–<u>Section 2.4</u>、<u>Section 3.1</u>–<u>Section 3.2</u>）：查證日期 2026-10-19；Python 3.14.6，只用標準函式庫，在 scratchpad 的拋棄式 venv 執行。
> - <u>Section 2.2</u>「切法 ≠ vocab」的 vocab 表與 `encode('toke')`：2026-10-20 補測，Python 3.14.6，用 <u>Section 3.2</u> 同一份 code。
> - <u>Section 1.3</u> 真實 tokenizer 切 `tokenization`：2026-10-21；Python 3.14.6、tiktoken 0.14.0、tokenizers 0.23.3、huggingface_hub 2.2.0，在 scratchpad 的拋棄式 venv 執行。`' tokenization'`（前面有空白）在 4 個 tokenizer 也都是 `' token'` + `ization`。同一天、同一個 venv 也查了 <u>Section 1.3</u>「現實中誰在用？」的 model 類型（`type(Tokenizer.model).__name__`）和 ByT5、CANINE 的 repo 檔案清單（`huggingface_hub.list_repo_files`）。
> - <u>Section 2.5</u> 的 Qwen2.5 merges 與 vocab 組成：查證日期 2026-10-20；Python 3.14.4、huggingface_hub 2.2.0，在拋棄式 venv 執行。
> - Tokenizer、vocab、`tokenizer.json` 的基本概念見 [01-tokenization.md](01-tokenization.md) <u>Section 1</u>；語料是什麼見 [01a-corpus.md](01a-corpus.md)。

---
## 1. BPE 是什麼

### 1.1 為什麼要注意

Token 數決定三件事：
- API 費用
- context window 用掉多少
- `chunk_size` 實際多大

>而 token 怎麼切，不是語言學規則，是 **tokenizer 在訓練語料上數出來的統計結果**。

<br/>

>理解 BPE 才能預測「哪種文字會比較貴」：`訓練語料裡常見的字串便宜，少見的貴`。

---
### 1.2 BPE 是什麼？

**BPE（Byte-Pair Encoding）** 是一種 tokenization 演算法：

- **起點**：最小單位，字元或 byte
- **每一步**：把 `語料 (corpus)`（[01a-corpus.md](01a-corpus.md)）裡**最常一起出現的相鄰 pair** 合併成一個新 token
- **停止條件**：vocabulary 達到目標大小

GPT 系列、Llama、Qwen 都用 BPE 的變體（[01-tokenization.md](01-tokenization.md) <u>Section 2.3</u> 的 6 個 tokenizer 都是）。

---
### 1.3 vocab 裡要放「多大塊」的東西？

把 vocab 想成模型認得的**零件清單**：所有文字都要用清單裡的零件拼出來。

> [!info] `玩具語料（toy corpus）`
>
> 本篇從這裡到最後都用同一份玩具語料當例子：一份故意做得很小的假語料，小到每一輪 BPE 都能手算。
>
> ```python
> corpus = {"token": 8, "tokens": 6, "tokenize": 4, "tokenizer": 3, "context": 5, "contexts": 2}
> ```
>
> - **內容**：6 種字，各附出現次數（`token` 出現 8 次…），合計 28 次
> - **為什麼這麼小**：
>     - pair 次數能手算（`t+o = 8+6+4+3 = 21`），<u>Section 2.2</u> 才能逐輪列出切法
>     - 刻意讓 `token` 系列（21 次）遠多於 `context` 系列（7 次），才看得出常見字合成 1 個 token、少見字被切碎（<u>Section 2.3</u>）
> - **和真實語料的差別**：
>     - 最小單位是字母 + `</w>`，不是 256 個 byte（[01-tokenization.md](01-tokenization.md) <u>Section 3</u>）
>     - 只學 8 次 merge，真實 tokenizer 學 5 萬到 20 萬次（Qwen2.5 是 151,387 次，<u>Section 2.5</u>）
>
> 玩具語料是用來看懂演算法的，學到的 vocab 不拿來用。完整 code 和輸出見 <u>Section 3.2</u>。

---
這一節要回答的問題：**vocab 這份零件清單裡，每個零件應該做多大？**

用一個玩具語料裡**沒出現過**的字 `tokenization` 當考題，看三種清單設計各自會怎樣。

- 選它是因為它沒被語料收過，但前半段跟語料裡的 `token` 一樣，最能看出三種做法的差別。
- 「零件」就是 token；`</w>` 是玩具 BPE 的字尾記號，也佔一個 token（真實的 GPT 系列改用前導空白標記字的開頭，見 <u>Section 3.3</u>）。

**① 一個零件 = 一整個字**（word-level）

清單裡只有語料出現過的完整單字：`token`、`tokens`、`tokenize`、`tokenizer`……

- `tokenization` 不在清單上，又不能拆開，只好整個換成「未知」記號 `[UNK]`（示意）。
- 模型收到的只有「這裡有一個不認識的字」，連它跟 `token` 有關都看不出來。

> 問題：清單再大也收不完所有字（新字、拼錯、專有名詞），沒收到的字資訊就全丟了。這叫 **OOV（out-of-vocabulary，未登錄詞）**。

**② 一個零件 = 一個字母**（character-level）

清單只有 `a`–`z`。

- 任何字都拼得出來，永遠不會有 `[UNK]`。
- 代價是很長：`tokenization` 是 12 個字母，加上 `</w>`，共 13 個 token。
- 一整篇文章的 token 數會暴增，吃掉 context window，attention 的計算量也跟著變大（[02-attention.md](02-attention.md)）。

> 問題：拼得出來，但每個字都拆到最碎，太浪費。

**③ 字母 + 常見片段**（subword，BPE 是其中一種）

清單保留 `a`–`z` 當保底，**再加上**語料裡常出現的片段，例如 `token`。

- `tokenization` → `token` + `i` `z` `a` `t` `i` `o` `n` + `</w>`，共 9 個 token（實測，<u>Section 3.2</u>）。
- 認得的部分（`token`）用一個大零件，不認得的部分（`ization`）退回字母。

> Subword 是 ① 和 ② 的折衷：有字母保底，所以不會有未知字；常見部分合成大零件，所以不會太長。

三種做法比一比：

| 清單 | `tokenization` 變成 | token 數 | 資訊有沒有留下 |
| :-- | :-- | --: | :-- |
| ① word-level | `[UNK]`（示意） | 1 | 全丟 |
| ② character-level | `t o k e n i z a t i o n </w>` | 13 | 全留，但很長 |
| ③ subword（BPE） | `token i z a t i o n </w>` | 9 | 全留，比較短 |

**現實中誰在用？**

三種都有人用，但現在幾乎都是 ③ 的天下。查 HF 上幾個 tokenizer 的 model 類型（實測）：

```text
google-t5/t5-small             model=Unigram    vocab=32,100   tokenization → ['▁token', 'ization']
google-bert/bert-base-chinese  model=WordPiece  vocab=21,128   tokenization → ['to', '##ken', '##i', '##za', '##tion']
Qwen/Qwen2.5-1.5B-Instruct     model=BPE        vocab=151,665  tokenization → ['token', 'ization']
google/byt5-small              repo 裡沒有 tokenizer.json、vocab 或 merges 檔，只有 tokenizer_config.json
google/canine-c                同上
```

- **③ subword 是主流，而且不只 BPE 一種**：subword 是「字母（或 byte）保底 + 常見片段」這個想法，實際演算法有三種。
    - **BPE**：GPT 系列、Llama 3、Qwen2.5、SmolLM2。從小合併到大，每輪合併最常見的 pair（本篇在講的）
    - **WordPiece**：BERT。也是合併，但計分標準不同；`##` 代表「接在前一個 token 後面」
    - **Unigram**：T5（透過 SentencePiece）。反過來，先準備很大的清單，再逐步刪掉最不重要的片段；`▁` 代表前導空白
    - 三種對 `tokenization` 的切法不同，但都是 subword。「計分標準不同」和「先大後刪」引自各演算法的介紹，未實測 training 過程。
- **② character / byte-level：少數研究模型**
    - ByT5（Google）直接把每個 UTF-8 byte 當一個 token、沒有 merge；CANINE（Google）直接處理 Unicode 字元。這兩點引自論文，未實測。
    - 實測只能證明這兩個 repo 裡**沒有 vocab 或 merges 檔**，和「不需要學清單」一致。
    - 它們靠模型架構在內部把序列壓短，處理 ② 的「太長」問題，例如 CANINE 先做 downsampling（引自論文，未實測）。
    - 部分 character-level：`bert-base-chinese` 的中文是一字一個 token（[01-tokenization.md](01-tokenization.md) <u>Section 4.1</u>），但英文仍用 WordPiece 切，`tokenization` 被切成 5 塊（實測）。
- **① word-level：現代 LLM 幾乎不用**
    - 早期 NLP 的詞向量（例如 word2vec、GloVe）是一個詞一個向量，沒見過的詞就沒辦法處理（未查證具體模型）。
    - HF 的 `tokenizers` 套件還保留 `WordLevel` 這種 model 類型（引自套件文件，未實測）。
    - 實測過的 LLM tokenizer 沒有一個是 word-level；這只代表查過的這些不是，不代表全部都沒有。

| 做法 | 現在有人用嗎 | 例子 |
| :-- | :-- | :-- |
| ① word-level | 現代 LLM 幾乎沒有 | 早期詞向量（未查證） |
| ② character / byte-level | 少數研究模型 | ByT5、CANINE（引自論文）；BERT 的中文部分（實測） |
| ③ subword | **主流** | BPE（GPT、Llama、Qwen）、WordPiece（BERT）、Unigram（T5），都實測過 model 類型 |

> OOV 太嚴重、純字母太長，所以現代 LLM 幾乎都選 subword；BPE 是其中最常用的一種。

**為什麼 `ization` 還是逐字？**

- 玩具語料只學了 8 條 merge rule，沒學到 `ization` 這個片段，所以它還是一個字母一個 token。
- 真實 tokenizer 學 5 萬到 20 萬條規則，常見的字尾早就是一個零件：`r50k_base`、`cl100k_base`、`o200k_base`、Qwen2.5 **全部**把 `tokenization` 切成 `token` + `ization`，只有 **2 個 token**（實測）。

> 玩具例子的 9 個 token，是因為語料太小；真實 tokenizer 用同一套方法，結果就短很多。

---
## 2. Training：編字典

### 2.1 這本字典怎麼編出來？（Training，只做一次）

- 看語料，數哪兩個相鄰零件最常一起出現，把它們合併
- 每次合併記成一條 **merge rule（合併規則）**：「A + B → AB」
- 規則**有先後順序**：先學到的排前面

> Merge rules 就是這本字典本身。

**Training 的四個步驟**

1. **準備語料，決定目標 vocab 大小**
    - 語料是什麼見 [01a-corpus.md](01a-corpus.md)
    - 目標 vocab 大小就是停止條件，例如 Qwen2.5 的 151,665
2. **切成初始零件**
    - 先用 `pre-tokenization` 的 regex 切成 chunk，merge 不會跨 chunk（[01-tokenization.md](01-tokenization.md) <u>Section 4</u>）
    - 每個 chunk 再拆成最小單位：玩具語料是字母 + `</w>`；byte-level BPE 是 256 個 byte（[01-tokenization.md](01-tokenization.md) <u>Section 3</u>）
3. **反覆合併**
    - 數 pair → 合併次數最多的 → 記成下一條 merge rule → 重新數（<u>Section 2.2</u> 逐輪看）
4. **加入特殊 token**
    - `<|im_start|>` 這類 token 是人為加入的，不是合併出來的（[01-tokenization.md](01-tokenization.md) <u>Section 1.4</u>）

> 產出：vocab（所有零件和編號）+ 有順序的 merge rules。

玩具語料學到 8 條（<u>Section 3.2</u> 實測），`tokenization` 會用到前 4 條：

```text
1. t     + o     → to
2. to    + k     → tok
3. tok   + e     → toke
4. toke  + n     → token
5. token + </w>  → token</w>
6. s     + </w>  → s</w>
7. z     + e     → ze
8. x     + t     → xt
```

>順序怎麼決定：不是人訂的，是 training 時合併的先後。每一輪：
>
>1. 用**目前**的切法，數所有相鄰 pair 的出現次數
>2. 挑次數最多的 pair，記成下一條規則
>3. 把語料裡所有這個 pair 合併掉，回到步驟 1 **重新數**
>
> 順序 = 誰先成為「當下最常見的 pair」。

---
### 2.2 「反覆合併」逐輪看

實測，用 <u>Section 1.3</u> 的玩具語料與 <u>Section 3.2</u> 的 `pair_counts` / `merge` 函式。

先講兩個詞：

- **切法**：每個字**目前**被切成哪幾塊
    - 一開始一個字母一塊：`t o k e n </w>`
    - 每合併一次，切法就變一次：`to k e n </w>`
- **相鄰 pair**：切法裡緊挨著的兩塊
    - `t o k e n </w>` 有 5 個：`t+o`、`o+k`、`k+e`、`e+n`、`n+</w>`

> 「用目前的切法數 pair」= 看每個字**現在**長什麼樣，數裡面緊挨著的兩塊，次數按這個字在語料裡出現幾次來加。

```python
for r in range(1, 3):
    for sym, f in words.items():
        print(f"x{f}  {' '.join(sym)}")                 # 目前的切法
    c = pair_counts(words)                              # 每一輪重算
    best = max(c.items(), key=lambda kv: (kv[1], kv[0]))[0]
    words = merge(words, best)                          # 合併後再進下一輪
```

**第 1 輪**

```text
目前的切法：
  x8  t o k e n </w>
  x6  t o k e n s </w>
  x4  t o k e n i z e </w>
  x3  t o k e n i z e r </w>
  x5  c o n t e x t </w>
  x2  c o n t e x t s </w>
數 pair：
  t+o = 21   （token 8 + tokens 6 + tokenize 4 + tokenizer 3）
  o+k = 21   （同上）
  c+o = 7    （context 5 + contexts 2）
選：t+o → 規則 1
```

> 合併 = 把所有字裡的 `t o` 都黏成一塊 `to`。

**第 2 輪：切法變了，重新數**

```text
目前的切法：
  x8  to k e n </w>
  x6  to k e n s </w>
  x4  to k e n i z e </w>
  x3  to k e n i z e r </w>
  x5  c o n t e x t </w>
  x2  c o n t e x t s </w>
數 pair：
  to+k = 21  ← 新冒出來
  o+k  = 0   ← 消失：o 已經黏進 to，旁邊不再是單獨的 o
  c+o  = 7   ← context 沒受影響，次數不變
選：to+k → 規則 2
```

- 對照：只用一開始的次數排序，前 8 名是 `t+o 21、o+k 21、k+e 21、e+n 21、s+</w> 8、n+</w> 8、z+e 7、x+t 7`（實測）。照這個順序會選到第 2 輪已經不存在的 `o+k`，也永遠不會有 `to+k`。
- 第 2 輪 `to+k` 和 `k+e` 平手（21 次），code 依字典序挑了 `to+k`（<u>Section 3.3</u>）。

> 每輪都要重新數：合併會讓舊 pair 消失、新 pair 冒出。

- **推論**：後面規則的次數只會一樣或更少。新冒出的 pair（`to+k`）最多只能出現 `to` 那麼多次。8 條規則的次數依序是 21、21、21、21、8、8、7、7，和這個推論一致。

---
**切法 ≠ vocab**

上面的「目前的切法」只是 training 過程中某個時間點的狀態。Vocab 是累積出來的：

- **初始零件**：語料裡出現過的字母，加上 `</w>`
- **每輪合併出來的新 token**：每一輪加 1 個，舊的不刪

玩具語料跑完 8 輪後的 vocab（實測）：

| 來源 | Token | 數量 |
| :-- | :-- | --: |
| 初始零件 | `</w>` `c` `e` `i` `k` `n` `o` `r` `s` `t` `x` `z` | 12 |
| merge 1–4 | `to`、`tok`、`toke`、`token` | 4 |
| merge 5–8 | `token</w>`、`s</w>`、`ze`、`xt` | 4 |
| 合計 | | **20** |

- **中間產物留在 vocab 裡**：training 結束時，語料裡沒有任何字被切成 `to`、`tok`、`toke`，`k`、`s`、`x`、`z` 也一樣（實測），但這 7 個 token 都還在 vocab 裡。
    - 真實 tokenizer 也是這樣：Qwen2.5 的 ID 256 `ĠĠ` 是第 1 輪合併出來的，後來雖然有更長的空白 token，它還是留在 vocab 裡（<u>Section 2.5</u>）。
- **encoding 時還用得到**：新字 `toke` 套完 merge 1–3 變成 `['toke', '</w>']`（實測）。規則 4 要 `toke` 後面接 `n`，這裡接的是 `</w>`，所以就停在 `toke`。
- `token` 和 `token</w>` 是**兩個不同的 token**：前者是 `tokens`、`tokenize` 的前綴，後者是一個完整的字（<u>Section 3.3</u>）。

> Vocab = 初始零件 + 所有合併過的 token；切法只是當下用了其中哪幾個。

---
**實測：語料多一個 `ok`（出現 1 次）**

```text
原本（o+k = 21）              改後（o+k = 22）
merge 1: t + o   → to         merge 1: o + k   → ok     ← 先合 ok
merge 2: to + k  → tok        merge 2: t + ok  → tok    ← 改成 t 接 ok
merge 3: tok + e → toke       merge 3: tok + e → toke
merge 4: toke + n → token     merge 4: toke + n → token
merge 5–8 完全相同            merge 5–8 完全相同
```

---
### 2.3 圖解：`token` 和 `context` 的命運

玩具語料（<u>Section 1.3</u>）共 6 個字。把開頭相同的字的出現次數加起來，叫做一個「系列」：

| 系列 | 包含的字 | 合計 |
| :-- | :-- | --: |
| `token` 系列 | `token` ×8、`tokens` ×6、`tokenize` ×4、`tokenizer` ×3 | **21 次** |
| `context` 系列 | `context` ×5、`contexts` ×2 | **7 次** |

> 所以 `t o`、`o k` 這些 pair 出現 21 次，`c o`、`o n` 只出現 7 次。

整份語料**一共只合併 8 次**（不是每個字各 8 次），每次挑當下出現最多次的 pair。8 個名額的去向（<u>Section 3.2</u> 實測）：

```text
merge 1–4：t+o、to+k、tok+e、toke+n   各 21 次  → 全部給 token
merge 5：  token+</w>                 8 次     → token
merge 6：  s+</w>                     8 次     → tokens、contexts 的結尾 s
merge 7：  z+e                        7 次     → tokenize、tokenizer
merge 8：  x+t                        7 次     → context 終於輪到一次
```

- `context` 的 pair 只有 7 次，永遠排在 21 次的 `token` 後面。
- merge 7 和 8 同樣是 7 次，平手時依字典序先挑 `z+e`（<u>Section 3.3</u>）。

> 結果：`token` 合成 1 個 token；`context` 只合併一次，還是 7 段。

下圖只畫這兩個系列：

```mermaid
flowchart LR
    subgraph F["token 系列（合計 21 次）"]
        A["t o k e n"] -->|"merge 1：t + o（21 次）"| B["to k e n"]
        B -->|"merge 2：to + k"| C["tok e n"]
        C -->|"merge 3：tok + e"| D["toke n"]
        D -->|"merge 4：toke + n"| E["token<br>1 個 token"]
    end
    subgraph R["context 系列（合計 7 次）"]
        X["c o n t e x t"] -->|"merge 8：x + t（7 次）"| Y["c o n t e xt<br>7 段（含結尾標記）"]
    end
    classDef good fill:#e8f5e9,stroke:#43a047
    classDef bad fill:#ffebee,stroke:#e53935
    class E good
    class Y bad
```

- 前 4 次 merge 全部花在 `token` 上，因為每一對都出現 21 次；`context` 要等到第 8 次才輪到一次合併。
- 這就是中文在英文為主的 tokenizer 裡比較貴的原因：中文字在訓練語料裡出現得少，沒有被合併成大 token（[01-tokenization.md](01-tokenization.md) <u>Section 2</u>）。

---
### 2.4 為什麼 merge rule 的順序重要？

規則之間有依賴：

- 規則 2 `to + k` 要先有 `to`，而 `to` 是規則 1 產生的
- 順序亂掉，規則 2 就找不到 `to`，切出來的結果不同

> 所以 encode 照「學到的順序」套用，不是挑最長的 token（<u>Section 3.3</u>）。

---
### 2.5 真實 tokenizer 跑了幾輪？為什麼停在 vocab 大小？

**Merge rules 長什麼樣**：讀 Qwen2.5 的 `tokenizer.json`（實測）

```python
import json
from huggingface_hub import hf_hub_download

j = json.load(open(hf_hub_download("Qwen/Qwen2.5-1.5B-Instruct", "tokenizer.json")))
merges = j["model"]["merges"]
print(j["model"]["type"], len(merges))
print(merges[:5])
```

```text
BPE 151387
['Ġ Ġ', 'ĠĠ ĠĠ', 'i n', 'Ġ t', 'ĠĠĠĠ ĠĠĠĠ']
```

- 共 151,387 條 merge rule，每條是空白隔開的兩段：「左 + 右 → 合併」。
- `Ġ` 代表空白：第 1 條是「空白 + 空白」，第 4 條是「空白 + t」（例如 ` the` 的開頭）。
- 前 5 條有 3 條是連續空白。**推論**：訓練語料裡程式碼縮排很多，呼應 [01-tokenization.md](01-tokenization.md) <u>Section 4.5</u> 的縮排實測。

---
**跑了幾輪？** 不是 151,665 輪。讀 vocab 的組成（實測）：

```python
vocab, merges, added = j["model"]["vocab"], j["model"]["merges"], j["added_tokens"]
print("model.vocab", len(vocab), "| merges", len(merges), "| added_tokens", len(added))
print("total", len(vocab) + len(added), "| model.vocab - merges =", len(vocab) - len(merges))
id2tok = {i: t for t, i in vocab.items()} | {a["id"]: a["content"] for a in added}
for i in [0, 13, 255, 256, 1972, 14667, 9934, 102285, 151644]:
    print(f"{i:>6}  {id2tok[i]!r}")
print("merges[0] =", repr(merges[0]))
print("'engineering' id:", vocab.get("engineering"), "| 'Ġengineering' id:", vocab.get("Ġengineering"))
```

```text
model.vocab 151643 | merges 151387 | added_tokens 22
total 151665 | model.vocab - merges = 256
     0  '!'
    13  '.'
   255  'Ń'
   256  'ĠĠ'
  1972  'Context'
 14667  'Ġengineering'
  9934  'Ġprompt'
102285  'ä¸Ĭä¸ĭ'
151644  '<|im_start|>'
merges[0] = 'Ġ Ġ'
'engineering' id: 97915 | 'Ġengineering' id: 14667
```

---
151,665 個 token **有三個來源**，只有中間那段是一輪一輪合併出來的：

```text
開始前          256 個初始 byte（ID 0 '!' … ID 255 'Ń'）           → 0 輪、0 條規則
第 1 輪         + 1 個 token ĠĠ（ID 256）+ 1 條規則 'Ġ Ġ'
第 2 輪         + 1 個 token + 1 條規則
…
第 151,387 輪   + 1 個 token + 1 條規則                           → model.vocab 151,643
結束後          + 22 個特殊 token（例如 <|im_start|>，ID 151644）  → 0 輪、0 條規則
合計            151,665
```

- 每一輪**同時**加 1 個 token 和 1 條規則；開始前的 byte 和結束後的特殊 token 不是合併出來的，所以沒有規則。
- ID 256 的 `ĠĠ` 正好是第 1 條規則 `Ġ Ġ` 合併出來的 token。

> 輪數 = merge rule 數 = vocab − 256 − 22 = 151,387。

---
**為什麼停止條件是 vocab 大小？**

- **兩者等價**：vocab = 256 + rule 數 + 22，起點和特殊 token 固定，定了 vocab 就定了 rule 數。
- **模型在意的是 vocab**：
    - Rule 只在 tokenizer 裡用，負責「怎麼切」
    - Token 會進到模型：模型替每個 token 準備一組 embedding（輸入端）和一組輸出層參數（預測下一個 token）

> Vocab 大小是模型的設計參數，rule 數只是它的副產品。

大 vocab 和小 vocab 的取捨（**推論**，依 vocab 和模型參數的關係）：

- **Vocab 大**（合併更多輪）：
    - 同一段文字用的 token 更少：玩具語料 0 次 merge 時 `tokenization` 是 13 個，8 次 merge 後是 9 個（<u>Section 3.1</u>）
    - 但 embedding 和輸出層更大
    - 越後面合併出來的 token 越少見，模型練習到的機會越少（[01a-corpus.md](01a-corpus.md) <u>Section 1.3</u>）
- **Vocab 小**（合併較少輪）：模型參數少，但文字切得碎，token 數多，context window 和費用都吃得更多

各家實際怎麼選 vocab 大小，未查證。

---
## 3. Encoding：拿到新字怎麼切

### 3.1 照規則順序套用（Encoding，每次輸入都做）

拿到新字，先拆成字母，再**照規則 1 → 8 的順序**套用：

```text
開始：     t o k e n i z a t i o n </w>     13 個（12 個字母 + </w>）
規則 1：   to k e n i z a t i o n </w>      12 個（t+o，只有開頭那組符合）
規則 2：   tok e n i z a t i o n </w>       11 個
規則 3：   toke n i z a t i o n </w>        10 個
規則 4：   token i z a t i o n </w>          9 個
規則 5–8： 沒有符合的 pair，不變             9 個
結果：     token | i | z | a | t | i | o | n | </w>  →  9 tokens
```

- **每套用一次合併，序列就少 1 個 token**：4 次合併，13 − 4 = 9。
- **`token` 只算 1 個**：規則 1–4 把 `t o k e n` 五個字母合成一塊。
- **`</w>` 也算 1 個**：它是結尾標記，不是字母，但在序列裡佔一個位置。
- 後半的 `t i o n` 也有 `t`，但後面接 `i` 不是 `o`，所以規則 1 不合併它。
- 規則 5–8 不符合，是因為玩具語料太小，沒學到 `ization` 這類片段。

> 字典只編一次，之後每次切字都照同一本字典、同一個順序。

兩個階段合起來：

```mermaid
flowchart LR
    subgraph T["① Training：建 tokenizer 時做一次"]
        C["語料：token x8、tokens x6、<br>tokenize x4、tokenizer x3、<br>context x5、contexts x2"] -->|"數相鄰 pair，合併最常見的"| M["有順序的 merge rules：<br>1. t + o<br>2. to + k<br>...<br>8. x + t"]
    end
    subgraph E["② Encoding：每次輸入都做"]
        I["tokenization"] -->|"拆成字元，照 1 到 8 的順序套用 merge"| O["token | i | z | a | t | i | o | n | /w<br>9 tokens"]
    end
    M -->|"merge rules 固定下來"| I
```

- ① 只做一次，產出 **vocabulary + 有順序的 merge rules**；② 每次 encode 都照**學到的順序**套用 merge，不是挑最長的 token（<u>Section 3.3</u>）。
- 圖裡的語料、merge 和 9 tokens 都是 <u>Section 3.2</u> 的實測輸出；`/w` 是結尾標記 `</w>`（mermaid label 不能放 `<` `>`）。
- 現代 tokenizer 還有兩個變化：從 256 個 **byte** 開始合併（byte-level BPE，[01-tokenization.md](01-tokenization.md) <u>Section 3</u>），以及 merge 前先用 regex 切塊（pre-tokenization，[01-tokenization.md](01-tokenization.md) <u>Section 4</u>）。

---
### 3.2 實測：完整 code

**實測**，訓練 8 次 merge：

```python
from collections import Counter

# toy corpus: word -> frequency
corpus = {"token": 8, "tokens": 6, "tokenize": 4, "tokenizer": 3, "context": 5, "contexts": 2}

# each word starts as chars + end-of-word marker
words = {tuple(w) + ("</w>",): f for w, f in corpus.items()}

def pair_counts(words):
    c = Counter()
    for sym, f in words.items():
        for a, b in zip(sym, sym[1:]):
            c[(a, b)] += f
    return c

def merge(words, pair):
    out = {}
    for sym, f in words.items():
        new, i = [], 0
        while i < len(sym):
            if i < len(sym) - 1 and (sym[i], sym[i + 1]) == pair:
                new.append(sym[i] + sym[i + 1]); i += 2
            else:
                new.append(sym[i]); i += 1
        out[tuple(new)] = f
    return out

merges = []
for step in range(1, 9):
    pc = pair_counts(words)
    best, cnt = max(pc.items(), key=lambda kv: (kv[1], kv[0]))
    words = merge(words, best)
    merges.append(best)
    print(f"merge {step}: {best[0]!r} + {best[1]!r} -> {best[0]+best[1]!r}  (count {cnt})")

def encode(word):
    sym = list(word) + ["</w>"]
    for a, b in merges:                      # apply merges in the learned order
        i, new = 0, []
        while i < len(sym):
            if i < len(sym) - 1 and sym[i] == a and sym[i + 1] == b:
                new.append(a + b); i += 2
            else:
                new.append(sym[i]); i += 1
        sym = new
    return sym
```

輸出：

```text
merge 1: 't' + 'o' -> 'to'  (count 21)
merge 2: 'to' + 'k' -> 'tok'  (count 21)
merge 3: 'tok' + 'e' -> 'toke'  (count 21)
merge 4: 'toke' + 'n' -> 'token'  (count 21)
merge 5: 'token' + '</w>' -> 'token</w>'  (count 8)
merge 6: 's' + '</w>' -> 's</w>'  (count 8)
merge 7: 'z' + 'e' -> 'ze'  (count 7)
merge 8: 'x' + 't' -> 'xt'  (count 7)

final segmentation of corpus words:
  token      x8: token</w>
  tokens     x6: token | s</w>
  tokenize   x4: token | i | ze | </w>
  tokenizer  x3: token | i | ze | r | </w>
  context    x5: c | o | n | t | e | xt | </w>
  contexts   x2: c | o | n | t | e | xt | s</w>

encode('tokenizer') -> ['token', 'i', 'ze', 'r', '</w>']  (5 tokens)
encode('contextual') -> ['c', 'o', 'n', 't', 'e', 'xt', 'u', 'a', 'l', '</w>']  (10 tokens)
encode('tokenization') -> ['token', 'i', 'z', 'a', 't', 'i', 'o', 'n', '</w>']  (9 tokens)
```

| 字 | 是否在語料中 | token 數 | 為什麼 |
| :-- | :-- | :-- | :-- |
| `token` | 是（8 次） | 1 | merge 5 把 `token` + 結尾標記合成一個 token |
| `tokenizer` | 是（3 次） | 5 | 共用 `token` 前綴，後半 `izer` 次數太少沒合併完 |
| `tokenization` | **否** | 9 | 沒見過也能切：用學到的 merge 拼，`token` 吃到前綴，其餘逐字 |
| `contextual` | **否** | 10 | `context` 本身就沒合併多少，後面再加 `ual` 逐字 |

---
### 3.3 細節

- **Encode 時照「學到的順序」套用 merge**，不是挑最長的 token。這是 BPE 和 WordPiece（BERT 用的，挑最長匹配）的差別之一。
- **平手怎麼辦**：merge 1 時 `t+o`、`o+k`、`k+e`、`e+n` 都是 21 次。這份 code 用字典序挑最大的（`('t','o')`），是實作細節；真實 tokenizer 各有自己的規則。
- **結尾標記 `</w>`** 讓 `token`（整個字）和 `token` 前綴（`tokens` 的前半）可以是不同 token。GPT 系列改成把**前導空白**併進 token：[01-tokenization.md](01-tokenization.md) <u>Section 2.3</u> 的輸出裡是 `' engineering'`（前面有空白），HF 的 byte-level 輸出裡空白顯示成 `Ġ`（例如 `Ġreads`，見 [02-attention.md](02-attention.md) <u>Section 3.3</u>）。
- **真實規模**：從 bytes（256 個）開始，學 5 萬到 20 萬個 merge（[01-tokenization.md](01-tokenization.md) <u>Section 2.3</u> 的 vocab 欄）。從 bytes 開始的版本叫 **byte-level BPE**，好處見 [01-tokenization.md](01-tokenization.md) <u>Section 3</u>。
