---
title: Tokenization（tokenizer 與 vocab、不同 tokenizer 的差異、pre-tokenization）
aliases: [tokenizer, vocab, tokenizer.json, tokenizer 差異, byte fallback, pre-tokenization, strawberry 問題]
tags: [context-engineering, tokenizer, cjk]
created: 2026-10-19
related:
  - "[[01a-corpus]]"
  - "[[01b-bpe]]"
  - "[[01-token-basics]]"
  - "[[01-cjk-basics]]"
  - "[[details-tokenizer]]"
  - "[[02-attention]]"
---
# Tokenization

> [!summary] TL;DR
> - **Tokenizer** 在模型前後各做一次翻譯：encode（文字 → token ID）、decode（token ID → 文字）。「Context engineering decides what goes into the prompt.」在 Qwen2.5 切成 9 塊、換成 9 個 ID（實測，<u>Section 1.1</u>）。
> - **Vocab** 是 tokenizer 認得的所有 token 的總表。前導空白也是片段的一部分：`Ġengineering`（14667）和 `engineering`（97915）是兩個不同的 token（實測，<u>Section 1.3</u>）。Vocab 怎麼用 BPE 學出來見 [01b-bpe.md](01b-bpe.md)。
> - **Context 裡的 token = vocab 品項被用了一次**：100 次 ` the` 佔 100 個 token，ID 都是 279；本篇全文 8,556 個 token 只用到 1,118 種 ID，是 vocab 的 0.74%（實測，<u>Section 1.5</u>）。
> - **同一句話，不同 tokenizer 的 token 數可以差好幾倍**。英文句子在 6 個 tokenizer 都是 9 tokens；中文句子「上下文工程決定每次要把什麼放進 prompt。」從 11（Qwen2.5）到 38（GPT-2 的 `r50k_base`），差 3.5 倍（實測）。
> - **一個 token 能裝多少文字由四個因素決定**：tokenizer 語料裡多常見（最主要）、vocab 大小（只是上限）、pre-tokenization 的 regex，以及文字本身（罕見字、前導空白、大小寫）（<u>Section 5</u>）。
> - Vocab 大小不是唯一因素：Qwen2.5 的 vocab（151,665）比 `o200k_base`（200,019）小，中文句子反而更少 token（11 vs 15）。**推論**：訓練語料的中文比例決定有多少中文詞被合併成 token。
> - **Byte-level BPE 沒有「未知字」**：vocab 裡沒有的字退回成 UTF-8 bytes，一個字變 2–4 個 token。`龘🦜` 兩個字元在 4 個 tokenizer 分別是 4–6 個 token（實測）。
> - **BPE 之前還有一步 pre-tokenization**：先用 regex 切塊，merge 不跨塊。`2026` 在 `r50k_base` 是 `20|26`、`cl100k_base` 是 `202|6`、Qwen2.5 是 `2|0|2|6`；`' strawberry'` 是 1 個 token，模型看不到裡面的 3 個 `r`；8 格縮排在 `r50k_base` 讓同一段 code 從 7 變 13 tokens，因為它的 vocab 沒有連續空白（實測，<u>Section 4</u>）。
> - 不能用 tiktoken 估 Claude 的 token 數：Claude 的 tokenizer 沒有公開，要用官方 token counting API（引自官方文件，未實測；第 2 階段 `01-token-counting.md` 處理）。

> [!info] 查證
> - 查證日期：2026-10-19；Python 3.14.6、tiktoken 0.14.0、tokenizers 0.23.3、huggingface_hub 2.2.0，在 scratchpad 的拋棄式 venv 執行。
> - <u>Section 1.1</u> 的 encode / decode、<u>Section 1.3</u> 的 vocab ID、<u>Section 4</u> 查證日期：2026-10-20；Python 3.14.4、tiktoken 0.14.0、tokenizers 0.23.3、huggingface_hub 2.2.0，同樣在拋棄式 venv 執行。
> - <u>Section 1.5</u> 的重複 ` the` 與全文 distinct ID 統計：2026-10-20；Python 3.14.6、tokenizers 0.23.2、huggingface_hub 1.30.0（版本和上面不同，因為是在另一個環境補測）。
> - <u>Section 4.1</u> 的英文 chunk、中文 chunk 與 BERT normalizer：2026-10-20；英文例句用 Python 3.14.6、tiktoken 0.14.0、tokenizers 0.23.3、huggingface_hub 2.2.0，中文與 BERT 用 Python 3.14.6、tokenizers 0.23.2、huggingface_hub 1.30.0。tiktoken 的 chunk 用 `regex.findall(enc._pat_str, s)` 取得，HF 的 chunk 用 `pre_tokenizer.pre_tokenize_str`（BERT 先跑 normalizer）。
> - HF tokenizer 直接讀各 repo 的 `tokenizer.json`。Llama 3 官方 repo（`meta-llama/`）需要申請權限，改用公開鏡像 `NousResearch/Meta-Llama-3-8B`。
> - Claude 的 tokenizer 不公開，本篇**沒有** Claude 的實測數字。
> - 已有筆記不重複：token 是什麼見 [01-token-basics.md](../../rag/code/langchain/tokens-and-context/01-token-basics.md)；Unicode / UTF-8 與 `cl100k_base`、`o200k_base` 的大量 tokens/字實測見 [01-cjk-basics.md](../../rag/concept/advanced/rag_techniques/chunking/01-cjk-basics.md)。BPE 演算法見 [01b-bpe.md](01b-bpe.md)，語料見 [01a-corpus.md](01a-corpus.md)。本篇只補 tokenizer / vocab 的基本概念、跨 tokenizer 比較，以及 pre-tokenization 對數字、拼字、縮排的影響。

> [!tip] 閱讀順序
> 1. 本篇 <u>Section 1</u>：tokenizer、vocab、`tokenizer.json` 是什麼
> 2. [01a-corpus.md](01a-corpus.md)：vocab 是從什麼資料學出來的
> 3. [01b-bpe.md](01b-bpe.md)：BPE 怎麼學出 vocab、怎麼切新字
> 4. 回到本篇 <u>Section 2</u>–<u>Section 4</u>：真實 tokenizer 之間的差異
> 5. 本篇 <u>Section 5</u>：把前面整理成「一個 token 能裝多少文字」的四個因素

---
## 1. Tokenizer 與 vocab 是什麼

### 1.1 Tokenizer 在做什麼？

模型看不懂文字，只看得懂整數（token ID）。**Tokenizer** 在模型前後各做一次翻譯：

- **Encode**：文字 → token ID，送進模型前
- **Decode**：token ID → 文字，模型輸出後

> BPE（[01b-bpe.md](01b-bpe.md)）是「怎麼切」的演算法；tokenizer 是實際執行切割、還負責換成數字的工具。

用 Qwen2.5 的 tokenizer 實測，句子沿用 <u>Section 2.3</u> 的英文句：

```python
from tokenizers import Tokenizer
from huggingface_hub import hf_hub_download

tok = Tokenizer.from_file(hf_hub_download("Qwen/Qwen2.5-1.5B-Instruct", "tokenizer.json"))
s = "Context engineering decides what goes into the prompt."
e = tok.encode(s, add_special_tokens=False)
print(e.tokens, e.ids)
print(tok.decode(e.ids))
```

**① Encode：文字 → token ID**

```text
文字：  Context engineering decides what goes into the prompt.
切成：  Context | Ġengineering | Ġdecides | Ġwhat | Ġgoes | Ġinto | Ġthe | Ġprompt | .
ID：    1972, 14667, 27627, 1128, 5780, 1119, 279, 9934, 13
```

- 先切成 9 塊，再查字典把每一塊換成一個整數 ID；模型實際收到的只有這 9 個整數。
- 常見的英文字大多剛好 1 個 token。
- `Ġ` 代表前導空白：`Ġengineering` 就是 ` engineering`。句首的 `Context` 前面沒有空白，所以沒有 `Ġ`。

**② Decode：token ID → 文字**

```text
ID：    1972, 14667, 27627, 1128, 5780, 1119, 279, 9934, 13
文字：  Context engineering decides what goes into the prompt.
```

- 模型每一步只吐出一個 ID，由 tokenizer 換回文字。
- `Ġ` 還原成空白，結果和原句一模一樣。

> 模型從頭到尾只處理整數，文字和整數之間的轉換都由 tokenizer 負責。

---
### 1.2 Vocab 是什麼？

**Vocab（vocabulary，詞表）** 是 tokenizer 認得的**所有 token 的總表**，每個 token 配一個整數 ID。

- **比喻**：vocab 是一份**零件清單**，所有文字都要用清單上的零件拼出來（[01b-bpe.md](01b-bpe.md) <u>Section 1.3</u> 會用這個比喻比較三種清單）
- **怎麼來的**：training 時編出來的，編好後就固定（[01b-bpe.md](01b-bpe.md) <u>Section 2.1</u>）
- **多大**：Qwen2.5 是 151,665 個 token，`o200k_base` 是 200,019 個（<u>Section 2.3</u>）
- **存在哪**：Qwen2.5 的 `tokenizer.json` 裡，`model.vocab` 存 256 個初始 byte 加上合併出來的 token，共 151,643 個；`added_tokens` 存 22 個特殊 token（[01b-bpe.md](01b-bpe.md) <u>Section 2.5</u>）

> Encode 就是查這份清單，把每一塊換成 ID；decode 就是反過來查。

---
### 1.3 Vocab 裡的 token 長什麼樣？

清單上的**每個 token，是一個有編號的零件**。

- **片段**：一段固定的文字或 byte，可能是一個字母、一個字、半個字、一串空白
- **ID**：這個片段的編號，模型實際收到的就是它

> Token 不等於「字」，而是 tokenizer 認得的任何一個片段。

把上面 encode 出來的 ID 反查回 vocab，再加幾個對照（Qwen2.5 實測，code 見 [01b-bpe.md](01b-bpe.md) <u>Section 2.5</u>）：

```text
ID       片段              是什麼
0        !                 初始 byte（256 個之一）
13       .                 初始 byte；上面句尾的 .
256      ĠĠ                第 1 輪合併出來：兩個空白
1972     Context           上面句首的 Context
14667    Ġengineering      空白 + engineering
97915    engineering       沒有前導空白的 engineering
9934     Ġprompt           空白 + prompt
102285   ä¸Ĭä¸ĭ          「上下」（Section 2.3 中文句的第一個 token）
151644   <|im_start|>      特殊 token（人為加入）
```

- `Ġengineering`（14667）和 `engineering`（97915）是**兩個不同的 token**：前導空白也是片段的一部分。
- 「上下」看起來像亂碼，因為 byte-level BPE 存的是 byte：6 個 UTF-8 byte 各換成一個可印出的替代字元，decode 時再換回來（<u>Section 3</u>）。

> Vocab 的每個 token 本質上是「一串 byte + 一個 ID」。

---
### 1.4 tokenizer.json 裡有什麼？

Qwen2.5 `tokenizer.json` 的主要欄位（實測）：

| 部分 | 欄位 | 作用 | 見 |
| :-- | :-- | :-- | :-- |
| 切塊規則 | `pre_tokenizer` | 先用 regex 把文字切成 chunk | <u>Section 4</u> |
| 字典 | `model` | vocab（151,665 個 token 與 ID 的對照）和 merge rules | [01b-bpe.md](01b-bpe.md) <u>Section 2.1</u> |
| 特殊 token | `added_tokens` | 22 個，例如 `<\|im_start\|>`、`<\|im_end\|>`、`<\|endoftext\|>` | [01-token-counting.md](../02-api-cost-and-limits/01-token-counting.md) <u>Section 1</u> |
| 還原規則 | `decoder` | ID 換回文字時怎麼處理空白和 byte | <u>Section 3</u> |

- 特殊 token 不是從語料學來的，是人為加入的，用來標記角色和結尾；chat template 就是用它們組出來的。
- **Tokenizer 和模型綁定**：模型只認得自己 tokenizer 的 ID。同一句話換一個 tokenizer，ID 和 token 數都不同（<u>Section 2</u>）。

---
### 1.5 Vocab 裡的 token，就是 context 裡的 token 嗎？

是同一種東西，但兩邊數的不一樣：

- **Vocab 裡的 token**：清單上的一個**品項**，每個品項只列一次，各有一個 ID
- **Context 裡的 token**：文章裡**用了一次**某個品項，同一個品項可以重複用

> 用零件清單的比喻：vocab 是清單，context 是拼出來的成品。成品的每一塊都來自清單，但同一種零件可以用很多塊。

沿用 <u>Section 1.1</u> 的句子（Qwen2.5 實測）：

```text
切成：  Context | Ġengineering | Ġdecides | Ġwhat | Ġgoes | Ġinto | Ġthe | Ġprompt | .
ID：    1972, 14667, 27627, 1128, 5780, 1119, 279, 9934, 13
```

- 這句話在 context 裡佔 **9 個 token**。
- 每個 ID 都是 vocab 裡的一個品項，例如 `279` 是 `Ġthe`、`13` 是 `.`。

同一個品項重複用，每用一次就算一個 token（實測）：

```python
s = "the cat and" + " the" * 100
e = tok.encode(s, add_special_tokens=False)
print(len(e.ids), len(set(e.ids)), e.tokens.count("Ġthe"), tok.token_to_id("Ġthe"))
```

```text
103 tokens，4 種 ID；' the' 出現 100 次，ID 都是 279
```

> Vocab 的 151,665 是「有幾種零件」；context window 的上限是「成品最多用幾塊零件」。兩個數字沒有直接關係。

---
**容易誤會的三個地方**

- **Context 裡的 token 不一定是完整的字**：罕見字會退回 byte，`龘` 在 Qwen2.5 佔 2 個 token（<u>Section 3.2</u>）。
    - 這 2 個 byte token 也是 vocab 裡的品項，因為 256 個初始 byte 本身就在 vocab 裡（[01b-bpe.md](01b-bpe.md) <u>Section 2.5</u>）。
- **特殊 token 也算在 context 裡**：chat template 用 `<|im_start|>`（ID 151644）這類特殊 token 標記角色，它們同樣是 vocab 裡的品項，也會佔 context（<u>Section 1.4</u>）。
- **Vocab 裡大部分品項，一段 context 根本用不到**：本篇筆記全文（加入本節前）用 Qwen2.5 切是 8,556 個 token，只用到 1,118 種 ID，佔 vocab 的 0.74%（實測）。

---
## 2. 同一句話，不同 tokenizer

### 2.1 為什麼要注意

- **估錯成本與上限**：用 tiktoken 數出 15 tokens，換到另一個模型可能是 38。Context window 用量、chunk 大小、費用全部跟著變。
- **中文受影響最大**：英文在主流 tokenizer 間差異很小，中文差好幾倍（<u>Section 2.3</u>）。
- **Tokenizer 和模型綁定**：模型只認得自己 tokenizer 的 token ID。換 tokenizer 等於換模型（embedding 模型同理，見 [03-tokenizer-model-pairing.md](../../rag/concept/basic/vector/03-tokenizer-model-pairing.md) <u>Section 1</u>）。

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

- 只測了一句中文、一句英文，用來說明差異的方向和量級，不是 benchmark。更大樣本的 tokens/字（`cl100k_base` 約 1.13、`o200k_base` 約 0.72 tokens/字）見 [01-cjk-basics.md](../../rag/concept/advanced/rag_techniques/chunking/01-cjk-basics.md) <u>Section 3</u>。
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

- **單一 byte token 不是合法 UTF-8**：`e9be` 單獨 decode 會失敗。**推論**（依 <u>Section 3.2</u> 的 byte 切法）：streaming 輸出時，一個中文字可能分兩次吐出，client 要把 bytes 累積到湊成完整字元才顯示，否則會看到亂碼 `�`。
- `r50k_base` 的中文句子 38 tokens 也是同一個原因：23 個字裡大多數沒被收進 vocab，全部退回 bytes（<u>Section 2.3</u> 輸出裡滿滿的 hex）。

---
## 4. Pre-tokenization：BPE 之前先用 regex 切塊

### 4.1 Pre-tokenization 是什麼？為什麼要先剪？

[01b-bpe.md](01b-bpe.md) 的玩具 BPE 直接對整個字做 merge。

>真實 tokenizer 在 BPE 之前多一步 **pre-tokenization**：先用一條 regex 把文字切成 chunk，**BPE 的 merge 只在 chunk 內部進行，不會跨 chunk**。

**Pre-tokenization 是什麼？**

**Pre-tokenization（預切分）** 是 tokenizer 在跑 BPE **之前**的一步：先用一條規則（通常是 regex）把整段文字剪成一段一段，每一段叫做 **chunk**。

- **Pre-tokenization = 剪刀**：沿著空白、標點、數字把文字剪開
- **BPE = 零件清單**：每一段剪下來以後，再用 vocab 裡的零件拼

> 剪刀只決定「哪裡一定要斷開」，不決定每一段最後是幾個 token。

`cl100k_base` 實測（`␣` 代表空白）：

```text
原文：    I'm sure GPT-4's tokenizer can't handle 12345 tokens!!

① 剪刀：  I | 'm | ␣sure | ␣GPT | - | 4 | 's | ␣tokenizer | ␣can | 't | ␣handle | ␣ | 123 | 45 | ␣tokens | !!     ← 16 個 chunk
② BPE：   I | 'm | ␣sure | ␣G PT | - | 4 | 's | ␣tokenizer | ␣can | 't | ␣handle | ␣ | 123 | 45 | ␣tokens | !!   ← 17 個 token
```

- **① 剪刀照規則剪**：
    - 前導空白跟後面的字放在一起（`␣sure`）
    - 縮寫的 `'m`、`'t` 切開
    - 數字最多 3 位一段（`123` | `45`）
    - 連續的標點放在一起（`!!`）
- **② BPE 只在每一段裡面工作**：
    - 大部分 chunk 本身就是 1 個 token
    - 只有 `␣GPT` 在 `cl100k_base` 的 vocab 裡沒有，被拆成 `␣G` + `PT`
- **BPE 永遠不會跨過剪刀剪開的地方**：`123` 和 `45` 不可能再合成一個 token。
- 玩具 BPE 的語料本來就以「一個字」為單位、字尾加 `</w>`，等於已經先剪好，所以 [01b-bpe.md](01b-bpe.md) <u>Section 2.2</u> 沒有任何 merge 跨過兩個字。

**它在 tokenizer 裡的位置**：HF 的 `tokenizer.json` 裡，各步驟依序是

```text
normalizer（可選）→ pre_tokenizer → model（BPE）→ 換成 ID
```

- **normalizer**：BPE 系列（Qwen2.5 等）通常沒有這一步或很少做事；BERT（`bert-base-chinese`）在這一步替每個中文字前後加空白，`上下文 2026` 變成 `' 上  下  文  2026'`（實測，設定是 `BertNormalizer` 的 `handle_chinese_chars: true`）
- **pre_tokenizer**：就是這裡講的剪刀，也是 <u>Section 1.4</u> 表格裡的欄位
- **model**：BPE，用 merge rules 和 vocab 把每個 chunk 拼成 token

**例外：中文幾乎剪不開**

- 中文不用空白分詞，Qwen2.5、Llama 3、SmolLM2 都把 `上下文工程決定` 這 7 個字放在**同一個 chunk**（實測）。
- 切成詞的是 BPE：Qwen2.5 切成 `上下` | `文` | `工程` | `決定`，Llama 3 切成 `上` | `下` | `文` | `工程` | `決定`。

> 對中文來說，「切詞」這件事幾乎全部是 BPE 在做。

---
**為什麼要先剪？**

- **不讓 merge 跨過字的邊界**：如果不先剪，BPE 可能會學到 `dog.`、`dog!`、`dog?` 這種「字 + 標點」的 token，同一個字佔掉好幾個 vocab 名額。
    - GPT-2 論文就是用這個理由，禁止 BPE 跨字元類別合併，空白例外（引自 GPT-2 論文，未實測）。
- **人為控制 BPE 本身管不到的事**：BPE 是從語料統計出來的，有些切法設計者想直接用規則決定：
    - 數字最多幾位一組（影響算術）：`2026` 在 Qwen2.5 是 `2|0|2|6`，在 `cl100k_base` 是 `202|6`（<u>Section 4.3</u>）
    - 空白、換行要不要和後面的字黏在一起（影響程式碼的 token 數）（<u>Section 4.5</u>）
    - 大小寫、前導空白要不要分開（影響「數字母」這類任務）（<u>Section 4.4</u>）
    - 縮寫要不要切開：`o200k_base` 讓 `I'm`、` can't` 各自黏成一塊，`cl100k_base` 切成 `I` | `'m`、` can` | `'t`（實測）

> Pre-tokenization 是**人寫的規則**；BPE 是**從語料學出來的統計**。前者畫邊界，後者在邊界裡合併。

---
### 4.2 圖解：`2026` 在三種 regex 下

```mermaid
flowchart LR
    N["2026"]
    N -->|"r50k_base：數字整段一塊，再交給 BPE"| A["20 | 26<br>2 tokens"]
    N -->|"cl100k_base、o200k_base、Llama 3：每 3 位一塊"| B["202 | 6<br>2 tokens"]
    N -->|"Qwen2.5：每 1 位一塊"| C["2 | 0 | 2 | 6<br>4 tokens"]
    classDef warn fill:#fff8e1,stroke:#f9a825
    class A,B warn
```

- 同樣是 2 tokens，r50k 切成 `20|26`、cl100k 切成 `202|6`：**切點由 regex 決定，不是由數學意義決定**。r50k 的切法來自 BPE 學到的 merge，不同數字的切法沒有規律。
- Qwen2.5 的 token 最多，但每個 digit 永遠各自一個 token，位數和位值一眼可見。**推論**：這是為了讓模型做算術時位數對齊。<u>Section 4.3</u> 只觀察到切法，沒有測算術準確率。

---
### 4.3 實測

**實測**，`_pat_str`（tiktoken）和 `tokenizer.json` 的 `pre_tokenizer`（HF）裡和數字相關的片段：

| Tokenizer | 數字的 regex 片段 | 意思 |
| :-- | :-- | :-- |
| `r50k_base` | ` ?\p{N}++` | 連續數字整段一塊（可帶前導空白），再交給 BPE 合併 |
| `cl100k_base`、`o200k_base`、Llama 3 | `\p{N}{1,3}` | 從左邊起每 3 位一塊，前導空白不併入 |
| Qwen2.5 | `\p{N}` | 每 1 位一塊 |

```python
import tiktoken
from tokenizers import Tokenizer
from huggingface_hub import hf_hub_download

SAMPLES = {
    "NUM": ["2026", "12345", "1234567", "3.14159", "9.11 vs 9.9"],
    "WORD": ["strawberry", " strawberry", "Strawberry", " STRAWBERRY"],
    "CODE": ["def f():\n    return 1", "def f():\n\treturn 1", "def f():\n        return 1"],
}

enc = tiktoken.get_encoding("cl100k_base")
print(enc._pat_str)                                   # pre-tokenization regex
ids = enc.encode("2026")
print([enc.decode_single_token_bytes(i) for i in ids])

tok = Tokenizer.from_file(hf_hub_download("Qwen/Qwen2.5-1.5B-Instruct", "tokenizer.json"))
e = tok.encode("2026", add_special_tokens=False)
print([s[a:b] for s in ["2026"] for a, b in e.offsets])
```

數字的切法（輸出節錄；Llama 3 和 `cl100k_base` 每一行都相同，所以省略）：

```text
== tiktoken r50k_base
  '2026':        2 -> ['20', '26']
  '1234567':     3 -> ['123', '45', '67']
  '3.14159':     4 -> ['3', '.', '14', '159']
  '9.11 vs 9.9': 7 -> ['9', '.', '11', ' vs', ' 9', '.', '9']
== tiktoken cl100k_base（o200k_base 相同）
  '2026':        2 -> ['202', '6']
  '1234567':     3 -> ['123', '456', '7']
  '3.14159':     4 -> ['3', '.', '141', '59']
  '9.11 vs 9.9': 8 -> ['9', '.', '11', ' vs', ' ', '9', '.', '9']
== HF Qwen2.5
  '2026':        4 -> ['2', '0', '2', '6']
  '1234567':     7 -> ['1', '2', '3', '4', '5', '6', '7']
  '3.14159':     7 -> ['3', '.', '1', '4', '1', '5', '9']
  '9.11 vs 9.9': 9 -> ['9', '.', '1', '1', ' vs', ' ', '9', '.', '9']
```

- **`9.11` vs `9.9`**：在 3-digit 切法下，模型看到的是 `11` 和 `9` 兩個 token。**推論**：比較小數大小時，模型容易被「11 大於 9」帶偏。這是常見的解釋，本篇沒有測模型的回答。
- **3 位一組是從左邊算，不是從右邊**：`1234567` 切成 `123|456|7`，不是千分位的 `1|234|567`。
- `cl100k_base` 的 `' 9'` 被拆成 `' '` + `'9'`：數字的 regex 不吃前導空白，空白自己變成 1 個 token。`r50k_base` 的 ` ?\p{N}++` 會把空白併進數字，所以少 1 個 token。

---
### 4.4 實測：`strawberry` 有幾個 r

**實測**，5 個 tokenizer（`r50k_base` 以外的 4 個結果完全相同）：

```text
== cl100k_base、o200k_base、Qwen2.5、Llama 3
  'strawberry':   3 -> ['str', 'aw', 'berry']
  ' strawberry':  1 -> [' strawberry']
  'Strawberry':   3 -> ['Str', 'aw', 'berry']
  ' STRAWBERRY':  4 -> [' STR', 'AW', 'B', 'ERRY']
== r50k_base
  'strawberry':   3 -> ['st', 'raw', 'berry']
  ' STRAWBERRY':  4 -> [' ST', 'RAW', 'BER', 'RY']
```

- 句中最常見的寫法 `' strawberry'`（前面有空白）是 **1 個 token**。模型拿到的是一個 token ID，看不到裡面有 3 個 `r`。**推論**：數字母要靠模型「記得」這個 token 的拼法，不是直接看，所以容易錯。
- 同一個字因為前導空白和大小寫不同，變成 1、3、4 個 token，而且切點不一樣：對模型來說，這是好幾組互不相關的 token ID。
- **推論**：要模型數字母，可以先讓它把字逐字拆開（`s-t-r-a-w-...`），讓每個字母各自變成 token，再數。本篇未實測效果。

---
### 4.5 實測：程式碼縮排

**實測**，同一段 code，縮排用 4 個空白、tab、8 個空白：

| 縮排 | `r50k_base` | `cl100k_base` / `o200k_base` / Qwen2.5 / Llama 3 |
| :-- | --: | --: |
| 4 個空白 | 9 | 7 |
| tab | 7 | 6 |
| 8 個空白 | **13** | 7 |

```text
== r50k_base, 8 spaces
  13 -> ['def', ' f', '():', '\n', ' ', ' ', ' ', ' ', ' ', ' ', ' ', ' return', ' 1']
== cl100k_base, 8 spaces
   7 -> ['def', ' f', '():\n', '       ', ' return', ' ', '1']
```

為什麼差這麼多？分兩步查，**實測**：

```text
regex 切出的 chunk：
  r50k_base:   ['def', ' f', '():', '\n       ', ' return', ' 1']
  cl100k_base: ['def', ' f', '():\n', '       ', ' return', ' ', '1']
vocab 裡有沒有連續空白：
  r50k_base:   '  ' / '    ' / '       ' 都 not in vocab
  cl100k_base: '  ' = 256、'    ' = 257、'       ' = 286
```

- 兩邊的 regex 都把 7 個空白切成一個 chunk（第 8 個空白併進 `' return'`）。差別在 **vocab**：`r50k_base` 沒有學過連續空白的 token，只能一個空白一個 token；`cl100k_base` 的 vocab 前段就有各種長度的空白 token。
- 所以 `cl100k_base` 以後的 tokenizer，**縮排越深不會越貴**；GPT-2 時代的 tokenizer 每多一層縮排就多 4 個 token。**推論**：`cl100k_base` 的訓練語料含大量程式碼，所以連續空白被合併成 token。

---
### 4.6 細節

- **Pre-tokenization 和 BPE 是兩步**：regex 決定 merge 不能跨過哪裡（<u>Section 4.2</u> 的數字），vocab 決定 chunk 內部能合併到多大（<u>Section 4.5</u> 的空白）。看到奇怪的切法時，先看是哪一步造成的。
- **讀 regex 的位置**：tiktoken 是 `enc._pat_str`（底線開頭，是內部屬性，未來版本可能改名）；HF 是 `tokenizer.json` 的 `pre_tokenizer`。
- **Claude 一樣沒有實測**：pre-tokenization 規則沒有公開，本節的數字和切法都不能套用到 Claude。

---
## 5. 一個 token 能裝多少文字？

### 5.1 為什麼要注意

Token 越小，同一段文字的 token 數越多。這會直接影響三件事（[01b-bpe.md](01b-bpe.md) <u>Section 1.1</u>）：

- API 費用
- context window 用掉多少
- `chunk_size` 實際有多大

反過來，token 做大的代價是 vocab 要更大，模型的 embedding 和輸出層參數也跟著變多（**推論**，[01b-bpe.md](01b-bpe.md) <u>Section 2.5</u>）。

> Token 的大小不是固定的「一個字」或「一個詞」。

---
### 5.2 四個決定因素

一個 token 能裝多少文字，主要由四個因素決定：

- 前三個是 tokenizer 在 training 時就決定好的
- 第四個是你輸入的文字本身

**① 這段文字在 tokenizer 語料裡多常見（最主要）**

BPE 每一輪挑最常見的 pair 合併，越常見的字串越早被合併成一個大 token。

- 玩具語料裡 `token` 系列出現 21 次，合成 1 個 token；`context` 系列只有 7 次，最後還是 7 段（[01b-bpe.md](01b-bpe.md) <u>Section 2.3</u>）。
- 同一句中文，Qwen2.5 切成 11 tokens，`r50k_base` 切成 38 tokens（<u>Section 2.3</u>–<u>Section 2.4</u>）。
    - Qwen2.5 合出了 `決定`、`每次`、`什麼` 這類詞
    - `r50k_base` 大多退回 byte

> 常見 = 大 token = 便宜；少見 = 被切碎 = 貴。

**② Vocab 大小（合併了幾輪）**

Vocab 越大，合併的輪數越多，大 token 就越多。

- 玩具語料 0 次 merge 時 `tokenization` 是 13 個 token，8 次 merge 後是 9 個（[01b-bpe.md](01b-bpe.md) <u>Section 2.5</u>）。
- 但 vocab 大小只是**上限**，不是決定因素：Qwen2.5 的 vocab（151,665）比 `o200k_base`（200,019）小，中文反而更少 token（11 vs 15）。
    - **推論**：真正的決定因素是語料裡中文佔多少（<u>Section 2.4</u>）。

> Vocab 大小是名額總數，語料決定名額分給誰。

**③ Pre-tokenization 的 regex（合併不能跨過哪裡）**

Merge 只在 regex 切出的 chunk 裡進行，所以 regex 決定了 token **最大**能到多大。

- **數字**：`2026` 在 Qwen2.5 是每位數一塊（`2|0|2|6`），在 `cl100k_base` 最多 3 位一塊（`202|6`）（<u>Section 4.3</u>）。
- **縮排**：`cl100k_base` 的 vocab 有連續空白的 token，所以 7 個空白是 1 個 token；`r50k_base` 沒有，只能一個空白一個 token（<u>Section 4.5</u>）。
    - 嚴格說縮排是 vocab 的事，不是 regex：兩邊的 regex 都把 7 個空白切成同一個 chunk（<u>Section 4.5</u>）。

> Regex 畫出上限，vocab 決定 chunk 內能合到多大。

**④ 文字本身：字元種類、空白、大小寫**

- **罕見字和 emoji**：vocab 沒收的字會退回 UTF-8 bytes，一個字變成 2–4 個 token（<u>Section 3.2</u>）。
    - 最小的 token 就是 1 個 byte，比 1 個字還小。
- **前導空白和大小寫**：`' strawberry'` 是 1 個 token，`'strawberry'` 是 3 個，`' STRAWBERRY'` 是 4 個（<u>Section 4.4</u>）。

> 一句話總結：token 的大小由 **tokenizer 語料、vocab 大小、regex** 加上**你的文字長什麼樣**一起決定。
