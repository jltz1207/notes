---
title: Tokenization（BPE 怎麼學出 vocabulary、不同 tokenizer 的差異）
aliases: [BPE, byte-pair encoding, tokenizer 差異, byte fallback, pre-tokenization, strawberry 問題]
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
> - **BPE（Byte-Pair Encoding）** 的 vocabulary 是從語料「學」出來的：反覆把最常一起出現的相鄰兩段合併成新 token。常見字串最後變成 1 個 token，少見字串被切碎。實測玩具語料（Section 0.7）：出現 21 次的 `token` 經 4 次 merge 變成 1 個 token；出現 7 次的 `context` 經 8 次 merge 後還是 7 段。Qwen2.5 的 vocab 151,665 = 256 個初始 byte + 151,387 條 merge rule + 22 個特殊 token（實測，Section 0.11）。
> - **同一句話，不同 tokenizer 的 token 數可以差好幾倍**。英文句子在 6 個 tokenizer 都是 9 tokens；中文句子「上下文工程決定每次要把什麼放進 prompt。」從 11（Qwen2.5）到 38（GPT-2 的 `r50k_base`），差 3.5 倍（實測）。
> - Vocab 大小不是唯一因素：Qwen2.5 的 vocab（151,665）比 `o200k_base`（200,019）小，中文句子反而更少 token（11 vs 15）。**推論**：訓練語料的中文比例決定有多少中文詞被合併成 token。
> - **Byte-level BPE 沒有「未知字」**：vocab 裡沒有的字退回成 UTF-8 bytes，一個字變 2–4 個 token。`龘🦜` 兩個字元在 4 個 tokenizer 分別是 4–6 個 token（實測）。
> - **BPE 之前還有一步 pre-tokenization**：先用 regex 切塊，merge 不跨塊。`2026` 在 `r50k_base` 是 `20|26`、`cl100k_base` 是 `202|6`、Qwen2.5 是 `2|0|2|6`；`' strawberry'` 是 1 個 token，模型看不到裡面的 3 個 `r`；8 格縮排在 `r50k_base` 讓同一段 code 從 7 變 13 tokens，因為它的 vocab 沒有連續空白（實測，Section 4）。
> - 不能用 tiktoken 估 Claude 的 token 數：Claude 的 tokenizer 沒有公開，要用官方 token counting API（引自官方文件，未實測；第 2 階段 `01-token-counting.md` 處理）。

> [!info] 查證
> - 查證日期：2026-10-19；Python 3.14.6、tiktoken 0.14.0、tokenizers 0.23.3、huggingface_hub 2.2.0，在 scratchpad 的拋棄式 venv 執行。
> - Section 0.1 的 encode / decode、Section 0.3 的 vocab ID、Section 0.11 的 Qwen2.5 merges 與 vocab 組成、Section 4 查證日期：2026-10-20；Python 3.14.4、tiktoken 0.14.0、tokenizers 0.23.3、huggingface_hub 2.2.0，同樣在拋棄式 venv 執行。
> - HF tokenizer 直接讀各 repo 的 `tokenizer.json`。Llama 3 官方 repo（`meta-llama/`）需要申請權限，改用公開鏡像 `NousResearch/Meta-Llama-3-8B`。
> - Claude 的 tokenizer 不公開，本篇**沒有** Claude 的實測數字。
> - 已有筆記不重複：token 是什麼見 [01-token-basics.md](../../rag/code/langchain/tokens-and-context/01-token-basics.md)；Unicode / UTF-8 與 `cl100k_base`、`o200k_base` 的大量 tokens/字實測見 [01-cjk-basics.md](../../rag/concept/advanced/rag_techniques/chunking/01-cjk-basics.md)。本篇只補 BPE 演算法本身、跨 tokenizer 比較，以及 pre-tokenization 對數字、拼字、縮排的影響。

---
## 0. Tokenizer 與 BPE 是什麼

### 0.1 Tokenizer 在做什麼？

模型看不懂文字，只看得懂整數（token ID）。**Tokenizer** 在模型前後各做一次翻譯：

- **Encode**：文字 → token ID，送進模型前
- **Decode**：token ID → 文字，模型輸出後

> BPE 是「怎麼切」的演算法；tokenizer 是實際執行切割、還負責換成數字的工具。

用 Qwen2.5 的 tokenizer 實測，句子沿用 Section 2.3 的英文句：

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
### 0.2 Vocab 是什麼？

**Vocab（vocabulary，詞表）** 是 tokenizer 認得的**所有 token 的總表**，每個 token 配一個整數 ID。

- **比喻**：vocab 是一份**零件清單**，所有文字都要用清單上的零件拼出來（Section 0.7 會用這個比喻比較三種清單）
- **怎麼來的**：training 時編出來的，編好後就固定（Section 0.8）
- **多大**：Qwen2.5 是 151,665 個 token，`o200k_base` 是 200,019 個（Section 2.3）
- **存在哪**：Qwen2.5 的 `tokenizer.json` 裡，`model.vocab` 存 256 個初始 byte 加上合併出來的 token，共 151,643 個；`added_tokens` 存 22 個特殊 token（Section 0.11）

> Encode 就是查這份清單，把每一塊換成 ID；decode 就是反過來查。

---
### 0.3 Vocab 裡的 token 長什麼樣？

清單上的**每個 token，是一個有編號的零件**。

- **片段**：一段固定的文字或 byte，可能是一個字母、一個字、半個字、一串空白
- **ID**：這個片段的編號，模型實際收到的就是它

> Token 不等於「字」，而是 tokenizer 認得的任何一個片段。

把上面 encode 出來的 ID 反查回 vocab，再加幾個對照（Qwen2.5 實測，code 見 Section 0.11）：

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
- 「上下」看起來像亂碼，因為 byte-level BPE 存的是 byte：6 個 UTF-8 byte 各換成一個可印出的替代字元，decode 時再換回來（Section 3）。

> Vocab 的每個 token 本質上是「一串 byte + 一個 ID」。

---
### 0.4 tokenizer.json 裡有什麼？

Qwen2.5 `tokenizer.json` 的主要欄位（實測）：

| 部分 | 欄位 | 作用 | 見 |
| :-- | :-- | :-- | :-- |
| 切塊規則 | `pre_tokenizer` | 先用 regex 把文字切成 chunk | Section 4 |
| 字典 | `model` | vocab（151,665 個 token 與 ID 的對照）和 merge rules | Section 0.8 |
| 特殊 token | `added_tokens` | 22 個，例如 `<\|im_start\|>`、`<\|im_end\|>`、`<\|endoftext\|>` | [01-token-counting.md](../02-api-cost-and-limits/01-token-counting.md) Section 1 |
| 還原規則 | `decoder` | ID 換回文字時怎麼處理空白和 byte | Section 3 |

- 特殊 token 不是從語料學來的，是人為加入的，用來標記角色和結尾；chat template 就是用它們組出來的。
- **Tokenizer 和模型綁定**：模型只認得自己 tokenizer 的 ID。同一句話換一個 tokenizer，ID 和 token 數都不同（Section 2）。

---
### 0.5 BPE 是什麼？

**BPE（Byte-Pair Encoding）** 是一種 tokenization 演算法：

- **起點**：最小單位，字元或 byte
- **每一步**：把 `語料 (corpus)` 裡**最常一起出現的相鄰 pair** 合併成一個新 token
- **停止條件**：vocabulary 達到目標大小

GPT 系列、Llama、Qwen 都用 BPE 的變體（Section 2.3 的 6 個 tokenizer 都是）。

---
### 0.6 語料是什麼？和模型的訓練語料一樣嗎？

>`語料（corpus）`就是拿來訓練或分析的一大批文字資料。
>
>- 單位：一份份文件或句子，例如網頁、書、維基百科、程式碼 repo、對話紀錄
>- 規模：LLM 的訓練語料是幾千億到幾兆 token；tokenizer 語料通常是其中的抽樣（見下方）
>- 用途：讓演算法從裡面「數」出統計規律

**語料 = tokenizer 的所有餵食資料？** 大致是，但要分清楚哪個階段、餵給誰：

- **對：語料是 training 時用的文字**
    - 用來學 merge rules（Section 0.8），只在編字典時用一次
    - 學完後 merge rules 就固定了
- **不對 ①：之後輸入的 prompt 不是語料**
    - Encoding 時送進去的文字只是**拿字典來切**，tokenizer 不會從中學新規則
    - 你打 100 萬次 `contextual`，它也不會變成 1 個 token
- **不對 ②：`tokenizer 語料和模型的訓練語料是兩回事`**
    - 做一個 LLM 有**兩個不同的 training**，各自吃各自的文字資料



>**用字典的比喻看「兩回事」**
>> 語料只影響編字典，不影響查字典。
>
>① **先編字典**（訓練 tokenizer）
>
>- 拿一批文字，數出常見片段，產出 merge rules 和 vocab
>- 這批文字叫 **tokenizer 語料**
>- 產出的是**字典**：不理解意思，只負責切字
>
>② **再用字典讀書**（訓練模型）
>
>- 拿另一批（通常大很多的）文字，`先用字典切成 token ID`
>- 模型讀這些 ID，學「下一個 token 是什麼」
>- 這批文字叫**模型的訓練語料**
>- 產出的是**模型**：會理解、會生成
>
>>一個產出字典，一個產出模型：不同的步驟，也是不同的資料。

```mermaid
flowchart LR
    B["模型的訓練語料<br>幾千億到幾兆 token"]
    B -->|"抽一部分樣本（未查證）"| A["tokenizer 語料"]
    A -->|"① 編字典"| D["字典<br>merge rules + vocab<br>編好後固定"]
    B -->|"全部，用字典切成 token ID"| M["② 訓練模型"]
    D -->|"切字"| M
```

- Tokenizer 語料通常是模型語料的抽樣，兩者重疊但大小不同；各家怎麼抽、抽多少大多沒有公開（未查證）。
- 字典一定**先**編好、固定下來，才開始訓練模型；訓練期間字典不會改。

**為什麼要分清楚**

- **字典裡常見 ≠ 模型學得好**：某個片段在 tokenizer 語料裡常見而變成 token，但如果它在模型語料裡很少出現，模型就很少練習到這個 token。
    - **推論**：這類 token 的行為可能比較怪。社群稱為 glitch token，常見例子是 GPT-2 / GPT-3 tokenizer 裡的 `SolidGoldMagikarp`（引自社群報告，未查證）。
- **比例不一定一樣**：Qwen2.5 的中文 token 少（Section 2.3），只代表它的 **tokenizer 語料**中文比例高（**推論**）；模型語料通常相近，但不保證一樣。

**公開的大型語料資料集**

以下都是可以下載或有論文描述的公開語料（查證日期 2026-10-20，引自各資料集的論文或官方頁面，未實測）：

| 資料集 | 內容 | 規模 | 用在 |
| :-- | :-- | :-- | :-- |
| **Common Crawl** | 定期爬取的整個網路快照，未清洗 | — | 下面 C4、RefinedWeb、FineWeb、RedPajama 都從它取材 |
| **C4**（Colossal Clean Crawled Corpus） | 2019 年 4 月 Common Crawl 快照，清洗後只留英文網頁 | 超過 1,560 億 token | Google T5 |
| **WebText** | Reddit 上至少 3 karma 的貼文所連到的網頁，移除了 Wikipedia | 約 40 GB 文字，**未公開** | OpenAI GPT-2 |
| **The Pile** | EleutherAI 混合 22 個子資料集（網頁、論文、書、程式碼…） | 825 GiB 英文文字 | EleutherAI 的 GPT-Neo、Pythia（未查證） |
| **The Stack** | GitHub 上開源授權（permissive license）的程式碼，作者可要求移除 | v1.2 為 6.4 TB | BigCode StarCoder |
| **RefinedWeb** | 嚴格過濾、去重的 Common Crawl | 約 5 兆 token，公開其中 6,000 億 | Falcon |
| **RedPajama-V1** | 照 LLaMA 論文描述重建的語料（CommonCrawl、C4、GitHub、arXiv、書、Wikipedia、StackExchange） | 約 1.2 兆 token | 重建 LLaMA 的開源模型 |
| **FineWeb** | Hugging Face 清洗、去重的 96 個 Common Crawl 快照 | 約 15 兆 token（後續版本更大） | 開源模型的預訓練 |
| **Dolma** | AI2 混合網頁、論文、程式碼、公版書、社群媒體、百科 | 約 3 兆 token | AI2 OLMo |

- 規模的單位各家不同（token、GB、GiB），直接照原文寫，不互相換算。
- 很多資料集都以 Common Crawl 為原料，差別在**怎麼清洗、留下什麼**：留下越多某類文字，tokenizer 就越可能把那類文字切得省（**推論**，依 Section 2.4）。
- GPT-4、Claude、Qwen 等商業模型的語料**大多不公開**，所以 Section 2.3 只能從切出來的結果反推。
- 社群曾重建 WebText，稱為 OpenWebText（未查證）。

> 公開語料讓人看得到「餵了什麼」；商業模型通常只能從 tokenizer 留下的痕跡反推。

來源：[C4 / T5 論文](https://arxiv.org/pdf/1910.10683)、[C4 documentation（Dodge et al.）](https://arxiv.org/pdf/2104.08758)、[GPT-2 model card](https://huggingface.co/openai-community/gpt2)、[The Pile](https://arxiv.org/abs/2101.00027v1)、[The Stack / StarCoder 案例](https://book.the-turing-way.org/project-design/data-governance/bigcode-casestudy)、[RefinedWeb](https://proceedings.neurips.cc/paper_files/paper/2023/hash/fa3ed726cc5073b9c31e3e49a807789c-Abstract.html)、[RedPajama](https://arxiv.org/pdf/2411.12372)、[FineWeb](https://huggingfacefw-blogpost-fineweb-v1.static.hf.space/)、[Dolma](https://arxiv.org/abs/2402.00159v1)。

---
### 0.7 vocab 裡要放「多大塊」的東西？

把 vocab 想成模型認得的**零件清單**：所有文字都要用清單裡的零件拼出來。

> [!info] `玩具語料（toy corpus）`
>
> 本篇從這裡到 Section 1 都用同一份玩具語料當例子：一份故意做得很小的假語料，小到每一輪 BPE 都能手算。
>
> ```python
> corpus = {"token": 8, "tokens": 6, "tokenize": 4, "tokenizer": 3, "context": 5, "contexts": 2}
> ```
>
> - **內容**：6 種字，各附出現次數（`token` 出現 8 次…），合計 28 次
> - **為什麼這麼小**：
>     - pair 次數能手算（`t+o = 8+6+4+3 = 21`），Section 0.9 才能逐輪列出切法
>     - 刻意讓 `token` 系列（21 次）遠多於 `context` 系列（7 次），才看得出常見字合成 1 個 token、少見字被切碎（Section 1.2）
> - **和真實語料的差別**：
>     - 最小單位是字母 + `</w>`，不是 256 個 byte（Section 3）
>     - 只學 8 次 merge，真實 tokenizer 學 5 萬到 20 萬次（Qwen2.5 是 151,387 次，Section 0.11）
>
> 玩具語料是用來看懂演算法的，學到的 vocab 不拿來用。完整 code 和輸出見 Section 1.3。

---
用玩具語料裡**沒有**的字 `tokenization`，比較三種清單：

**① 清單只放整個字**（word-level）

- 清單裡有 `token`、`tokens`、`tokenizer`……
- `tokenization` 沒收進去 → 只能變成 `[UNK]`（未知，示意）
- 模型完全不知道這個字是什麼

> 問題：沒見過的字資訊全丟（OOV，out-of-vocabulary，未登錄詞）。

**② 清單只放單一字母**（character-level）

- 清單只有 `a`–`z`，任何字都拼得出來
- `tokenization` = 12 個零件，加結尾標記 `</w>` 共 13 個
- 整篇文章會變得非常長：吃 context window，attention 也更貴（[02-attention.md](02-attention.md)）

> 問題：永遠拼得出來，但太長。

**③ BPE：字母 + 常見片段**（subword）

- 清單有 `a`–`z`，**再加上**語料裡常出現的片段，例如 `token`
- `tokenization` = `token` + `i z a t i o n` + `</w>`，共 9 個零件（實測，Section 1.3）
- 常見的部分用大零件，罕見的部分退回字母

> BPE 是 ① 和 ② 的折衷：不會出現未知字，也不會太長。

- 玩具語料只學了 8 次 merge，所以 `ization` 還是逐字；真實 tokenizer 學 5 萬到 20 萬次，常見後綴也會變成零件（Section 1.4）。

---
### 0.8 這本字典怎麼編出來？（Training，只做一次）

- 看語料，數哪兩個相鄰零件最常一起出現，把它們合併
- 每次合併記成一條 **merge rule（合併規則）**：「A + B → AB」
- 規則**有先後順序**：先學到的排前面

> Merge rules 就是這本字典本身。

**Training 的四個步驟**

1. **準備語料，決定目標 vocab 大小**
    - 語料是什麼見 Section 0.6
    - 目標 vocab 大小就是停止條件，例如 Qwen2.5 的 151,665
2. **切成初始零件**
    - 先用 pre-tokenization 的 regex 切成 chunk，merge 不會跨 chunk（Section 4）
    - 每個 chunk 再拆成最小單位：玩具語料是字母 + `</w>`；byte-level BPE 是 256 個 byte（Section 3）
3. **反覆合併**
    - 數 pair → 合併次數最多的 → 記成下一條 merge rule → 重新數（Section 0.9 逐輪看）
4. **加入特殊 token**
    - `<|im_start|>` 這類 token 是人為加入的，不是合併出來的（Section 0.4）

> 產出：vocab（所有零件和編號）+ 有順序的 merge rules。

玩具語料學到 8 條（Section 1.3 實測），`tokenization` 會用到前 4 條：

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
### 0.9 「反覆合併」逐輪看

實測，用 Section 1.3 的語料與 `pair_counts` / `merge` 函式。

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
- 第 2 輪 `to+k` 和 `k+e` 平手（21 次），code 依字典序挑了 `to+k`（Section 1.4）。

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
    - 真實 tokenizer 也是這樣：Qwen2.5 的 ID 256 `ĠĠ` 是第 1 輪合併出來的，後來雖然有更長的空白 token，它還是留在 vocab 裡（Section 0.11）。
- **encoding 時還用得到**：新字 `toke` 套完 merge 1–3 變成 `['toke', '</w>']`（實測）。規則 4 要 `toke` 後面接 `n`，這裡接的是 `</w>`，所以就停在 `toke`。
- `token` 和 `token</w>` 是**兩個不同的 token**：前者是 `tokens`、`tokenize` 的前綴，後者是一個完整的字（Section 1.4）。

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
### 0.10 為什麼 merge rule 的順序重要？

規則之間有依賴：

- 規則 2 `to + k` 要先有 `to`，而 `to` 是規則 1 產生的
- 順序亂掉，規則 2 就找不到 `to`，切出來的結果不同

> 所以 encode 照「學到的順序」套用，不是挑最長的 token（Section 1.4）。

---
### 0.11 真實 tokenizer 跑了幾輪？為什麼停在 vocab 大小？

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
- 前 5 條有 3 條是連續空白。**推論**：訓練語料裡程式碼縮排很多，呼應 Section 4.5 的縮排實測。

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
    - 同一段文字用的 token 更少：玩具語料 0 次 merge 時 `tokenization` 是 13 個，8 次 merge 後是 9 個（Section 0.12）
    - 但 embedding 和輸出層更大
    - 越後面合併出來的 token 越少見，模型練習到的機會越少（Section 0.6「為什麼要分清楚」）
- **Vocab 小**（合併較少輪）：模型參數少，但文字切得碎，token 數多，context window 和費用都吃得更多

各家實際怎麼選 vocab 大小，未查證。

---
### 0.12 拿到新字怎麼切？（Encoding，每次輸入都做）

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

- ① 只做一次，產出 **vocabulary + 有順序的 merge rules**；② 每次 encode 都照**學到的順序**套用 merge，不是挑最長的 token（Section 1.4）。
- 圖裡的語料、merge 和 9 tokens 都是 Section 1.3 的實測輸出；`/w` 是結尾標記 `</w>`（mermaid label 不能放 `<` `>`）。
- 現代 tokenizer 還有兩個變化：從 256 個 **byte** 開始合併（byte-level BPE，Section 3），以及 merge 前先用 regex 切塊（pre-tokenization，Section 4）。

---
## 1. BPE 怎麼學出 vocabulary

### 1.1 為什麼要注意

Token 數決定三件事：
- API 費用
- context window 用掉多少
- `chunk_size` 實際多大

>而 token 怎麼切，不是語言學規則，是 **tokenizer 在訓練語料上數出來的統計結果**。

>理解 BPE 才能預測「哪種文字會比較貴」：`訓練語料裡常見的字串便宜，少見的貴`。

---
### 1.2 圖解：`token` 和 `context` 的命運

玩具語料（Section 1.3）共 6 個字。把開頭相同的字的出現次數加起來，叫做一個「系列」：

| 系列 | 包含的字 | 合計 |
| :-- | :-- | --: |
| `token` 系列 | `token` ×8、`tokens` ×6、`tokenize` ×4、`tokenizer` ×3 | **21 次** |
| `context` 系列 | `context` ×5、`contexts` ×2 | **7 次** |

> 所以 `t o`、`o k` 這些 pair 出現 21 次，`c o`、`o n` 只出現 7 次。

整份語料**一共只合併 8 次**（不是每個字各 8 次），每次挑當下出現最多次的 pair。8 個名額的去向（Section 1.3 實測）：

```text
merge 1–4：t+o、to+k、tok+e、toke+n   各 21 次  → 全部給 token
merge 5：  token+</w>                 8 次     → token
merge 6：  s+</w>                     8 次     → tokens、contexts 的結尾 s
merge 7：  z+e                        7 次     → tokenize、tokenizer
merge 8：  x+t                        7 次     → context 終於輪到一次
```

- `context` 的 pair 只有 7 次，永遠排在 21 次的 `token` 後面。
- merge 7 和 8 同樣是 7 次，平手時依字典序先挑 `z+e`（Section 1.4）。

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
- 這就是中文在英文為主的 tokenizer 裡比較貴的原因：中文字在訓練語料裡出現得少，沒有被合併成大 token（Section 2）。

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
- **結尾標記 `</w>`** 讓 `token`（整個字）和 `token` 前綴（`tokens` 的前半）可以是不同 token。GPT 系列改成把**前導空白**併進 token：Section 2.3 的輸出裡是 `' engineering'`（前面有空白），HF 的 byte-level 輸出裡空白顯示成 `Ġ`（例如 `Ġreads`，見 [02-attention.md](02-attention.md) Section 3.3）。
- **真實規模**：從 bytes（256 個）開始，學 5 萬到 20 萬個 merge（Section 2.3 的 vocab 欄）。從 bytes 開始的版本叫 **byte-level BPE**，好處見 Section 3。

---
## 2. 同一句話，不同 tokenizer

### 2.1 為什麼要注意

- **估錯成本與上限**：用 tiktoken 數出 15 tokens，換到另一個模型可能是 38。Context window 用量、chunk 大小、費用全部跟著變。
- **中文受影響最大**：英文在主流 tokenizer 間差異很小，中文差好幾倍（Section 2.3）。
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

- 只測了一句中文、一句英文，用來說明差異的方向和量級，不是 benchmark。更大樣本的 tokens/字（`cl100k_base` 約 1.13、`o200k_base` 約 0.72 tokens/字）見 [01-cjk-basics.md](../../rag/concept/advanced/rag_techniques/chunking/01-cjk-basics.md) Section 3。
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

- **單一 byte token 不是合法 UTF-8**：`e9be` 單獨 decode 會失敗。**推論**（依 Section 3.2 的 byte 切法）：streaming 輸出時，一個中文字可能分兩次吐出，client 要把 bytes 累積到湊成完整字元才顯示，否則會看到亂碼 `�`。
- `r50k_base` 的中文句子 38 tokens 也是同一個原因：23 個字裡大多數沒被收進 vocab，全部退回 bytes（Section 2.3 輸出裡滿滿的 hex）。

---
## 4. Pre-tokenization：BPE 之前先用 regex 切塊

### 4.1 為什麼要注意

Section 1 的玩具 BPE 直接對整個字做 merge。真實 tokenizer 在 BPE 之前多一步 **pre-tokenization**：先用一條 regex 把文字切成 chunk，**BPE 的 merge 只在 chunk 內部進行，不會跨 chunk**。所以這條 regex 決定了三件 BPE 本身管不到的事：

- 數字最多幾位一組（影響算術）
- 空白、換行要不要和後面的字黏在一起（影響程式碼的 token 數）
- 大小寫、前導空白要不要分開（影響「數字母」這類任務）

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
- Qwen2.5 的 token 最多，但每個 digit 永遠各自一個 token，位數和位值一眼可見。**推論**：這是為了讓模型做算術時位數對齊。Section 4.3 只觀察到切法，沒有測算術準確率。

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

- **Pre-tokenization 和 BPE 是兩步**：regex 決定 merge 不能跨過哪裡（Section 4.2 的數字），vocab 決定 chunk 內部能合併到多大（Section 4.5 的空白）。看到奇怪的切法時，先看是哪一步造成的。
- **讀 regex 的位置**：tiktoken 是 `enc._pat_str`（底線開頭，是內部屬性，未來版本可能改名）；HF 是 `tokenizer.json` 的 `pre_tokenizer`。
- **Claude 一樣沒有實測**：pre-tokenization 規則沒有公開，本節的數字和切法都不能套用到 Claude。
