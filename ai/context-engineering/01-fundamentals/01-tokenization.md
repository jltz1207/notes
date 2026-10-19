---
title: Tokenization（BPE 怎麼學出 vocabulary、不同 tokenizer 的差異）
aliases: [BPE, byte-pair encoding, tokenizer 差異, byte fallback]
tags: [context-engineering, tokenizer, bpe, cjk]
created: 2026-10-19
related:
  - "[[01-token-basics]]"
  - "[[01-cjk-basics]]"
  - "[[details-tokenizer]]"
  - "[[02-attention]]"
---
# Tokenization

> [!summary] TL;DR
> - **BPE（Byte-Pair Encoding）** 的 vocabulary 是從語料「學」出來的：反覆把最常一起出現的相鄰兩段合併成新 token。常見字串最後變成 1 個 token，少見字串被切碎。實測玩具語料：出現 21 次的 `token` 經 4 次 merge 變成 1 個 token；出現 7 次的 `context` 經 8 次 merge 後還是 7 段。
> - **同一句話，不同 tokenizer 的 token 數可以差好幾倍**。英文句子在 6 個 tokenizer 都是 9 tokens；中文句子「上下文工程決定每次要把什麼放進 prompt。」從 11（Qwen2.5）到 38（GPT-2 的 `r50k_base`），差 3.5 倍（實測）。
> - Vocab 大小不是唯一因素：Qwen2.5 的 vocab（151,665）比 `o200k_base`（200,019）小，中文句子反而更少 token（11 vs 15）。**推論**：訓練語料的中文比例決定有多少中文詞被合併成 token。
> - **Byte-level BPE 沒有「未知字」**：vocab 裡沒有的字退回成 UTF-8 bytes，一個字變 2–4 個 token。`龘🦜` 兩個字元在 4 個 tokenizer 分別是 4–6 個 token（實測）。
> - 不能用 tiktoken 估 Claude 的 token 數：Claude 的 tokenizer 沒有公開，要用官方 token counting API（引自官方文件，未實測；第 2 階段 `01-token-counting.md` 處理）。

> [!info] 查證
> - 查證日期：2026-10-19；Python 3.14.6、tiktoken 0.14.0、tokenizers 0.23.3、huggingface_hub 2.2.0，在 scratchpad 的拋棄式 venv 執行。
> - HF tokenizer 直接讀各 repo 的 `tokenizer.json`。Llama 3 官方 repo（`meta-llama/`）需要申請權限，改用公開鏡像 `NousResearch/Meta-Llama-3-8B`。
> - Claude 的 tokenizer 不公開，本篇**沒有** Claude 的實測數字。
> - 已有筆記不重複：token 是什麼見 [01-token-basics.md](../../rag/code/langchain/tokens-and-context/01-token-basics.md)；Unicode / UTF-8 與 `cl100k_base`、`o200k_base` 的大量 tokens/字實測見 [01-cjk-basics.md](../../rag/concept/advanced/rag_techniques/chunking/01-cjk-basics.md)。本篇只補 BPE 演算法本身，以及跨 tokenizer 比較。

---
## 1. BPE 怎麼學出 vocabulary

### 1.1 為什麼要注意

Token 數決定三件事：API 費用、context window 用掉多少、`chunk_size` 實際多大。而 token 怎麼切，不是語言學規則，是 **tokenizer 在訓練語料上數出來的統計結果**。理解 BPE 才能預測「哪種文字會比較貴」：訓練語料裡常見的字串便宜，少見的貴。

---
### 1.2 圖解：`token` 和 `context` 的命運

玩具語料（§1.3）裡 `token` 系列的字合計出現 21 次，`context` 系列只有 7 次。同樣跑 8 次 merge：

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
- 這就是中文在英文為主的 tokenizer 裡比較貴的原因：中文字在訓練語料裡出現得少，沒有被合併成大 token（§2）。

---
### 1.3 實測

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
### 1.4 細節

- **Encode 時照「學到的順序」套用 merge**，不是挑最長的 token。這是 BPE 和 WordPiece（BERT 用的，挑最長匹配）的差別之一。
- **平手怎麼辦**：merge 1 時 `t+o`、`o+k`、`k+e`、`e+n` 都是 21 次。這份 code 用字典序挑最大的（`('t','o')`），是實作細節；真實 tokenizer 各有自己的規則。
- **結尾標記 `</w>`** 讓 `token`（整個字）和 `token` 前綴（`tokens` 的前半）可以是不同 token。GPT 系列改成把**前導空白**併進 token：§2.3 的輸出裡是 `' engineering'`（前面有空白），HF 的 byte-level 輸出裡空白顯示成 `Ġ`（例如 `Ġreads`，見 [02-attention.md](02-attention.md) §3.3）。
- **真實規模**：從 bytes（256 個）開始，學 5 萬到 20 萬個 merge（§2.3 的 vocab 欄）。從 bytes 開始的版本叫 **byte-level BPE**，好處見 §3。

---
## 2. 同一句話，不同 tokenizer

### 2.1 為什麼要注意

- **估錯成本與上限**：用 tiktoken 數出 15 tokens，換到另一個模型可能是 38。Context window 用量、chunk 大小、費用全部跟著變。
- **中文受影響最大**：英文在主流 tokenizer 間差異很小，中文差好幾倍（§2.3）。
- **Tokenizer 和模型綁定**：模型只認得自己 tokenizer 的 token ID。換 tokenizer 等於換模型（embedding 模型同理，見 [details-tokenizer.md](../../rag/concept/basic/vector/details-tokenizer.md)）。

---
### 2.2 圖解：同一句中文，6 種切法

```mermaid
flowchart LR
    S["上下文工程決定每次要把什麼放進 prompt。<br>23 個字元"]
    S --> Q["Qwen2.5<br>11 tokens"]
    S --> O["o200k_base（GPT-4o）<br>15 tokens"]
    S --> L["Llama 3<br>15 tokens"]
    S --> C["cl100k_base（GPT-4）<br>23 tokens"]
    S --> M["SmolLM2<br>31 tokens"]
    S --> R["r50k_base（GPT-2）<br>38 tokens"]
    classDef good fill:#e8f5e9,stroke:#43a047
    classDef bad fill:#ffebee,stroke:#e53935
    class Q good
    class R bad
```

- 同一句話最少 11、最多 38 tokens。如果按 token 計價、context 上限也按 token 算，用 `r50k_base` 等於中文的成本和佔用都是 Qwen2.5 的 3.5 倍。
- 同樣的英文句子「Context engineering decides what goes into the prompt.」在 6 個 tokenizer **全部是 9 tokens**：英文的差異遠小於中文。

---
### 2.3 實測

**實測**，同一組句子丟給 3 個 tiktoken encoding 和 3 個 HF tokenizer：

```python
import tiktoken
from tokenizers import Tokenizer
from huggingface_hub import hf_hub_download

EN = "Context engineering decides what goes into the prompt."
ZH = "上下文工程決定每次要把什麼放進 prompt。"
RARE = "龘🦜"

for name in ["r50k_base", "cl100k_base", "o200k_base"]:
    enc = tiktoken.get_encoding(name)
    for s in [EN, ZH, RARE]:
        ids = enc.encode(s)
        pieces = [enc.decode_single_token_bytes(i) for i in ids]   # bytes per token

for repo in ["Qwen/Qwen2.5-1.5B-Instruct", "HuggingFaceTB/SmolLM2-135M", "NousResearch/Meta-Llama-3-8B"]:
    tok = Tokenizer.from_file(hf_hub_download(repo, "tokenizer.json"))
    for s in [EN, ZH, RARE]:
        enc = tok.encode(s, add_special_tokens=False)
        pieces = [s[a:b] for a, b in enc.offsets]                   # char span per token
```

| Tokenizer | 用在 | Vocab | EN tokens | ZH tokens | ZH 字元/token | `龘🦜` tokens |
| :-- | :-- | --: | --: | --: | --: | --: |
| `r50k_base` | GPT-2 / GPT-3 | 50,257 | 9 | **38** | 0.61 | 5 |
| `cl100k_base` | GPT-4 / GPT-3.5-turbo | 100,277 | 9 | 23 | 1.00 | 5 |
| `o200k_base` | GPT-4o | 200,019 | 9 | 15 | 1.53 | 5 |
| Qwen2.5 | Qwen2.5 系列 | 151,665 | 9 | **11** | 2.09 | 4 |
| SmolLM2 | SmolLM2 系列 | 49,152 | 9 | 31 | 0.74 | 6 |
| Llama 3 | Llama 3 系列 | 128,256 | 9 | 15 | 1.53 | 5 |

中文句子的實際切法（輸出節錄；tiktoken 對「不是完整 UTF-8 字元」的 token 印 hex）：

```text
== tiktoken r50k_base
  ZH: 38 tokens, 23 chars, 0.61 chars/token
     ['上', 'e4b8', '8b', 'e696', '87', 'e5b7', 'a5', 'e7', 'a8', '8b', ...]
== tiktoken cl100k_base
  ZH: 23 tokens, 23 chars, 1.00 chars/token
     ['上', '下', '文', '工', '程', 'e6b1', 'ba', '定', '每', '次', '要', 'e68a', '8a', ...]
== tiktoken o200k_base
  ZH: 15 tokens, 23 chars, 1.53 chars/token
     ['上下', '文', '工程', '決', '定', '每', '次', '要', '把', '什', '麼', '放', '進', ' prompt', '。']
== HF Qwen/Qwen2.5-1.5B-Instruct
  ZH: 11 tokens, 2.09 chars/token
     ['上下', '文', '工程', '決定', '每次', '要把', '什麼', '放', '進', ' prompt', '。']
== HF NousResearch/Meta-Llama-3-8B
  ZH: 15 tokens, 1.53 chars/token
     ['上', '下', '文', '工程', '決定', '每', '次', '要', '把', '什', '麼', '放', '進', ' prompt', '。']
```

---
### 2.4 怎麼讀這張表

- **`cl100k_base` 的 23 tokens 不是「一字一 token」，只是剛好相等**：`上下文工程`、`定每次要`、`放` 共 10 個字各 1 個 token；`決`（`e6b1` `ba`）、`把`（`e68a` `8a`）、`什`（`e4bb` `80`）、`進`（`e980` `b2`）各 2 個、`麼`（`e9` `ba` `bc`）3 個，共 11 個 byte token；再加 ` prompt` 和 `。` = 23。
- **合併出「詞」才會低於 1 token/字**：`o200k_base` 合出 `上下`、`工程`；Qwen2.5 再多合出 `決定`、`每次`、`要把`、`什麼`，所以最少。
- **Vocab 大不等於中文便宜**：Qwen2.5（151,665）比 `o200k_base`（200,019）小，中文卻更少 token；SmolLM2（49,152）和 `r50k_base`（50,257）大小相近，中文 31 vs 38。**推論**：決定因素是訓練語料裡中文佔多少，vocab 大小只是上限。

---
### 2.5 限制

- 只測了一句中文、一句英文，用來說明差異的方向和量級，不是 benchmark。更大樣本的 tokens/字（`cl100k_base` 約 1.13、`o200k_base` 約 0.72 tokens/字）見 [01-cjk-basics.md](../../rag/concept/advanced/rag_techniques/chunking/01-cjk-basics.md) §3。
- 這句中文用繁體字。簡體版本的 token 數可能不同（未實測）：訓練語料以簡體為主的 tokenizer，繁體字可能較少被合併。
- **Claude 沒有實測**：tokenizer 不公開，tiktoken 的數字不能套用。官方提供 token counting endpoint 在送出前計數（引自官方文件，未實測）。

---
## 3. Byte fallback：vocab 裡沒有的字

### 3.1 為什麼要注意

Byte-level BPE 的基本單位是 256 個 byte，所以**任何字串都能編碼，不會出現 `[UNK]`**。代價是：vocab 沒收的字會被拆成 UTF-8 bytes，每個 byte（或兩個 byte 合成的片段）各佔一個 token。罕見字、emoji、少見語言因此特別貴。

---
### 3.2 實測：`龘🦜`

`龘`（U+9F98，UTF-8 3 bytes：`e9 be 98`）和 `🦜`（U+1F99C，UTF-8 4 bytes：`f0 9f a6 9c`）。**實測**輸出：

```text
== tiktoken cl100k_base
  RARE: 5 tokens, 2 chars, 0.40 chars/token
     ['e9be', '98', 'f09f', 'a6', '9c']
== HF Qwen/Qwen2.5-1.5B-Instruct
  RARE: 4 tokens, 0.50 chars/token
     ['龘', '龘', '🦜', '🦜']
== HF HuggingFaceTB/SmolLM2-135M
  RARE: 6 tokens, 0.33 chars/token
     ['龘', '龘', '龘', '🦜', '🦜', '🦜']
== HF NousResearch/Meta-Llama-3-8B
  RARE: 5 tokens, 0.40 chars/token
     ['龘', '龘', '🦜', '🦜', '🦜']
```

- tiktoken 直接看得到 bytes：`龘` = `e9be` + `98`（2 tokens），`🦜` = `f09f` + `a6` + `9c`（3 tokens）。三個 tiktoken encoding 結果完全一樣。
- **HF 輸出裡同一個字重複出現**不是 bug：script 用 `offsets` 取原文，同一個字拆出的每個 byte token 都對應回整個字。`龘` 印兩次就是佔了 2 個 token。
- 兩個字元最少 4、最多 6 個 token，等於 2–3 tokens/字元。

---
### 3.3 細節

- **單一 byte token 不是合法 UTF-8**：`e9be` 單獨 decode 會失敗。**推論**（依 §3.2 的 byte 切法）：streaming 輸出時，一個中文字可能分兩次吐出，client 要把 bytes 累積到湊成完整字元才顯示，否則會看到亂碼 `�`。
- `r50k_base` 的中文句子 38 tokens 也是同一個原因：23 個字裡大多數沒被收進 vocab，全部退回 bytes（§2.3 輸出裡滿滿的 hex）。
