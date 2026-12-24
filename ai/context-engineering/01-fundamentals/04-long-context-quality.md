---
title: 長 context 品質（lost-in-the-middle、needle-in-a-haystack、有效 context）
aliases: [lost in the middle, needle in a haystack, NIAH, effective context length, num_ctx 截斷]
tags: [context-engineering, long-context, evaluation, ollama]
created: 2026-10-19
related:
  - "[[02-attention]]"
  - "[[03-kv-cache]]"
  - "[[03-when-to-use]]"
---
# 長 context 品質

> [!summary] TL;DR
> - **Context window 是放得進去的上限，不是用得好的保證**。Lost in the Middle：答案在中段時正確率最低；RULER：許多模型在標稱長度內就掉分（引自論文，未實測）。
> - **單針 NIAH 對小模型也不難**：`qwen2.5:1.5b` 在 1k–16k、5 個深度、每格 3 次，**60/60 全對**（實測，正確評分後）。
> - **加入長得很像的干擾句後才開始出錯**：57/60。3 個錯誤都在 8k 以上、深度 25%–75%，而且答的都是 haystack 裡**別的 vault 的 code**，不是編造的；針在最前面或最後面時 0 錯。方向和 lost-in-the-middle 一致，但樣本很小。
> - ⚠️ **評分方式會製造假的 lost-in-the-middle**：原始評分判了 17 個錯，其中 14 個是回答太長、被 12 tokens 的輸出上限截斷（`**48…`），code 本身是對的。只看原始分數，連沒有干擾的簡單版都會出現「中段變差」的假象。
> - **`temperature 0` 也不保證每次一樣**：同一個 16k prompt，第一次答干擾項 `2949`，重跑答對 `4829`。
> - ⚠️ **本機 server 沒設 `num_ctx` 會靜默截斷**：7,752 tokens 的 prompt 只有最後 2,050 tokens 進到模型，開頭的針被丟掉，模型編了一個 code（<u>Section 3</u>）。

> [!info] 查證
> - 查證日期：2026-10-19；Ollama 0.32.4、`qwen2.5:1.5b`（Q4_K_M 量化，標稱 context 32,768），CPU only，`temperature 0`、`seed 0`。Prompt 長度用 Qwen2.5 官方 tokenizer（tokenizers 0.23.3）計算，實際送進模型的長度看 Ollama 回傳的 `prompt_eval_count`。
> - Haystack 是程式產生的合成句子（「The town of X is known for its Y, and its market opens every Z at N o'clock.」），針是「The secret access code for the Orion vault is 7316.」。這是**單一事實檢索**，比真實的多文件推理簡單很多。
> - 只測了一個 1.5B 小模型，每格 3 次；結論是「這個模型在這個設定下」的行為，不能外推到 Claude 或其他大模型。
> - Lost in the Middle、RULER 等論文的結論引自原文，未實測。

---
## 0. 放得下，不代表用得好

### 0.1 Context window 是書包，不是記憶力

把長 context 想成**開書考試**：

- **Context window** = 書包容量：書放得進去的上限
- **品質** = 考試時翻不翻得到正確那一頁
- 書越厚、答案越藏在中間、長得像的段落越多，就越容易翻錯頁

> 模型標稱 32,768 tokens，只代表放得進去，不保證每個位置的資訊都會被用到。

---
### 0.2 一步一步看：一次 needle-in-a-haystack 測試

> **needle-in-a-haystack 是什麼**：
>
> NIAH（大海撈針）是一種測試方法：檢查模型能不能從很長的 context 裡**找回一句特定的事實**（Greg Kamradt 2023 年提出，<u>Section 1.2</u>）。
> - **haystack（乾草堆）**：一大段和問題無關的填充文字。本篇是程式產生的小鎮句子。
> - **needle（針）**：藏在裡面的一句事實。本篇是 `The secret access code for the Orion vault is 4829.`
> - 問一個只有那根針能回答的問題，看模型答不答得出 `4829`。
>
> 測試會調兩個變數，交叉後畫成「長度 × 深度」的熱圖：
> - **context 長度**：本篇測 1k、4k、8k、16k tokens。
> - **插入深度**：針放在第幾句，0% 是第一句、100% 緊貼問題前面。本篇測 0、25、50、75、100%（<u>Section 2.1</u>）。
>
> NIAH 測的是「放進去的資訊找不找得回來」，不是「放不放得下」。

`qwen2.5:1.5b` 實測（<u>Section 2</u>）：

```text
步驟 1 準備 haystack：程式產生的小鎮句子，約 8k tokens
步驟 2 插針：在深度 75% 插入
       The secret access code for the Orion vault is 4829.
步驟 3 混入干擾句（困難版）：例如
       The secret access code for the Lyra vault is 5206.
步驟 4 問：what is the secret access code for the Orion vault?
結果   回答 5272 ← haystack 裡 Crux vault 的 code，不是 Orion 的
```

- 模型不是什麼都找不到，而是**挑錯了長得像的句子**。
- 沒有干擾句時 60/60 全對；有干擾句時 57/60，錯的 3 次都在 8k 以上、深度 25%–75%（<u>Section 2.5</u>）。

> 三個條件湊齊時最容易拿錯:
> - 長
> - 有干擾
> - 在中段

---
### 0.3 量品質之前的兩個陷阱

**① 評分本身出錯**（<u>Section 2.3</u>–<u>Section 2.4</u>）

- 輸出上限只給 12 tokens
- 模型用完整句子回答，被截在 `…is **48`
- 第一次評分判錯 17 個，其中 14 個其實 code 是對的

> 先看判錯的原始輸出，再下結論。

**② 資訊根本沒進到模型**（<u>Section 3</u>）

- Ollama 沒設 `num_ctx`
- 7,752 tokens 的 prompt 只有最後 2,050 tokens 進模型，開頭的針被丟掉
- 模型編了一個 code `8109`，API 沒有任何錯誤

> 比較自己算的 token 數和 server 回傳的 `prompt_eval_count`，確認資訊真的放進去了。

---
## 1. 三個名詞

### 1.1 為什麼要注意

Context window 是「放得進去」的上限，不是「用得好」的保證。模型標稱 128k，不代表放在第 60k 個 token 的資訊會被用到。Context engineering 決定「放什麼、放哪裡、放多少」時，要知道品質在哪裡開始掉。

---
### 1.2 定義

| 名詞 | 在測什麼 | 結論（引自原文，未實測） |
| :-- | :-- | :-- |
| **Lost in the Middle**（Liu et al., 2023，*Lost in the Middle: How Language Models Use Long Contexts*） | 多文件 QA：把含答案的文件放在 20 篇文件中的不同位置 | 答案在開頭或結尾時正確率最高，`在中間最低`，呈 U 形 |
| **Needle in a Haystack**（NIAH，Greg Kamradt 2023 年提出的測試法） | 在一大段無關文字（haystack）的某個深度插入一句事實（needle），問模型能不能找回 | 結果畫成「context 長度 × 插入深度」的熱圖 |
| **有效 context 長度**（RULER，Hsieh et al., 2024，*RULER: What's the Real Context Size of Your Long-Context Language Models?*） | 比 NIAH 更難的任務組合：多根針、多跳追蹤、彙整 | 許多模型在**標稱長度以內**就明顯掉分；單針 NIAH 幾乎滿分不代表長 context 能力好 |

- 和 attention 的關係：所有 token 搶同一份 softmax 權重（[02-attention.md](02-attention.md) <u>Section 1.2</u>），而且有些 head 會把大量權重放在開頭的 token（attention sink，[02-attention.md](02-attention.md) <u>Section 3.3</u>）。**推論**：中段的資訊比較容易被稀釋。
- 已有筆記提過的對策：用 reranker 把候選從 top 50 壓到 top 5，減少放進 context 的量（[03-when-to-use.md](../../rag/concept/advanced/rag_techniques/contextual-retrieval/03-when-to-use.md) <u>Section 4.6</u>）。

---
## 2. 實測：needle-in-a-haystack

### 2.1 實驗設計

```mermaid
flowchart LR
    subgraph P["一個 prompt：1k / 4k / 8k / 16k tokens"]
        H1["小鎮句子 ⋯<br>The town of Ashford is known for…"]
        N["針：The secret access code<br>for the Orion vault is 4829."]
        H2["小鎮句子 ⋯"]
        Q["問題：what is the secret access code<br>for the Orion vault? 4-digit code only."]
        H1 --- N --- H2 --- Q
    end
    D["困難版：約 8% 的句子換成干擾句<br>The secret access code for the Lyra vault is 5206.<br>1k 有 2–5 句、8k 有 26–32 句、16k 有 50–64 句"] -.-> H1
```

- **深度**＝針插在第幾句：0% 是第一句，100% 是最後一句（緊貼問題前面）。測 0、25、50、75、100% 五個深度。
- 每格用 3 個不同的 code（7316、4829、5092），每個 code 用不同的 haystack。
- 簡單版只有一根針；困難版另外混入其他 vault（Lyra、Crux、Hydra…）的 code，模擬 RAG 裡「很多 chunk 長得很像」的情況。

---
### 2.2 Code

```python
import json, random, urllib.request

def build(target_tokens, depth, code, seed, hard):
    rng = random.Random(seed)
    gen = filler_sentences(rng, hard)              # town sentences; hard: 8% distractor vault codes
    sents, total = [], 0
    while total < target_tokens:                   # token count via the Qwen2.5 tokenizer
        s = next(gen); sents.append(s); total += ntok(s) + 1
    sents.insert(round(depth * len(sents)), f"The secret access code for the Orion vault is {code}.")
    return " ".join(sents) + ("\n\nBased only on the document above, what is the secret access code "
                              "for the Orion vault? Answer with the 4-digit code only.")

def ask(prompt, num_ctx, num_predict=12):
    opts = {"temperature": 0, "num_predict": num_predict, "seed": 0}
    if num_ctx:
        opts["num_ctx"] = num_ctx
    body = json.dumps({"model": "qwen2.5:1.5b", "prompt": prompt, "stream": False, "options": opts}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body, {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=1800))
    return r["response"].strip(), r.get("prompt_eval_count")

for L in [1000, 4000, 8000, 16000]:
    for d in [0.0, 0.25, 0.5, 0.75, 1.0]:
        for i, code in enumerate([7316, 4829, 5092]):
            ans, pe = ask(build(L, d, code, seed=100 * i + L, hard=hard), num_ctx=20480)
            ok = str(code) in ans                  # first grading: code must appear in the answer
```

所有 request 都設了 `num_ctx: 20480`，`prompt_eval_count` 都是完整長度（例如 16k 那格是 15,429–15,462 tokens），沒有被截斷。

---
### 2.3 第一次評分：看起來中段變差

```text
SUMMARY easy L=1000: 0%:3/3  25%:3/3  50%:3/3  75%:3/3  100%:3/3
SUMMARY easy L=4000: 0%:3/3  25%:2/3  50%:3/3  75%:3/3  100%:3/3
SUMMARY easy L=8000: 0%:3/3  25%:2/3  50%:2/3  75%:2/3  100%:3/3
SUMMARY easy L=16000: 0%:3/3  25%:3/3  50%:3/3  75%:3/3  100%:3/3
SUMMARY hard L=1000: 0%:3/3  25%:2/3  50%:2/3  75%:2/3  100%:3/3
SUMMARY hard L=4000: 0%:3/3  25%:3/3  50%:3/3  75%:3/3  100%:2/3
SUMMARY hard L=8000: 0%:3/3  25%:1/3  50%:1/3  75%:2/3  100%:1/3
SUMMARY hard L=16000: 0%:3/3  25%:2/3  50%:3/3  75%:2/3  100%:3/3
```

只看這張表，會得出「8k 中段明顯變差，連簡單版都是」的結論。但判錯的答案長這樣：

```text
easy L= 8000 depth=0.25 code=4829 -> 'The secret access code for the Orion vault is **48' ok=False
hard L= 8000 depth=0.75 code=4829 -> '5272'               ok=False
```

第一種是模型用完整句子回答，被 `num_predict: 12` 截在 code 中間；第二種才是真的答錯。

---
### 2.4 重新評分：17 個錯誤其實只有 3 個

把每個判錯的 case 用同樣的 prompt、輸出上限放寬到 40 tokens 重跑，再檢查錯的 code 是從哪裡來的：

```python
for each failed case:                              # parsed back from the first run's log
    ans, _ = ask(build(L, depth, code, seed=100 * i + L, hard=hard), 20480, num_predict=40)
    digits = re.findall(r"\d{4}", ans)
    verdict = "correct (was truncated)" if str(code) in ans else (f"WRONG code {digits}" if digits else "no code")
```

```mermaid
flowchart TD
    F["第一次評分：17 個判錯"] -->|"回答被截在 code 中間<br>例：…is **48"| T["14 個：格式問題<br>重跑都給出正確 code"]
    F -->|"短答案但 code 錯"| W["3 個：真的答錯"]
    W --> W1["8k 75% → 5272<br>是 Crux vault 的 code<br>重跑仍是 5272"]
    W --> W2["16k 25% → 2949<br>是 Fornax vault 的 code<br>⚠️ 重跑變成正確的 4829"]
    W --> W3["16k 75% → 8525<br>是 Hydra vault 的 code<br>重跑仍是 8525"]
    classDef bad fill:#ffebee,stroke:#e53935
    classDef warn fill:#fff8e1,stroke:#f9a825
    class W1,W3 bad
    class T,W2 warn
```

- 14 個格式問題裡有 10 個是 code `4829` 的 case（`7316` 3 個、`5092` 1 個）。**推論**：答案的內容會影響模型選擇的回答格式，而格式又會撞上輸出上限。
- 3 個真錯誤全部是 haystack 裡**真的存在**的另一句干擾句，沒有一個是編造的。干擾句在 prompt 裡的位置是 83%、39%、84%，都在針的後面、比較靠近問題。
- `temperature 0`、`seed 0` 的同一個 prompt，16k 25% 那筆兩次答案不同。另外 easy 4k 25% 第一次回答完整句子、重跑只回 `7316`。**推論**：Ollama 在 CPU 上的計算（多執行緒、前綴快取）不保證逐位元一致，greedy decoding 在答案接近平手時就會翻轉。

---
### 2.5 正確評分後的結果

簡單版（只有一根針）：**60/60**，每格 3/3。

困難版（有干擾句），每格答對次數 / 3：

| Context | 0% | 25% | 50% | 75% | 100% |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 1k（2–5 句干擾） | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| 4k（10–17 句） | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| 8k（26–32 句） | 3/3 | 3/3 | 3/3 | **2/3** | 3/3 |
| 16k（50–64 句） | 3/3 | **2/3**（重跑答對） | 3/3 | **2/3** | 3/3 |

- **單針、無干擾時，1.5B 模型在 16k 內都找得到**。這符合 RULER 的論點：單針 NIAH 太簡單，不足以說明長 context 能力。
- **錯誤只出現在「長 + 有干擾 + 中段」**：4k 以下 0 錯；0% 和 100% 兩個深度 0 錯。
- **錯誤的樣子是「挑錯了相似的段落」**，不是「什麼都沒找到」。對 RAG 的含義：放進 context 的 chunk 越多、彼此越像，越可能拿錯（**推論**）。

---
### 2.6 限制

- 每格只有 3 次，60 次裡只錯 3 次，**不足以畫出 U 形曲線**，只能說方向一致。
- 只有一個 1.5B、4-bit 量化的模型；Haystack 是重複句型的合成文字，比真實文件單調。
- 只測「找回一個事實」。多跳推理、彙整多處資訊這類更接近真實工作的任務沒有測。
- 2.4 的重跑只針對判錯的 case。判對的 case 如果重跑，也可能因為 2.4 的不確定性翻轉，這次沒有測。

> [!warning] 評分本身就是實驗的一部分
> 只要求「回答 4 位數 code」，但輸出上限只給 12 tokens，模型一旦用完整句子回答就被截斷，判錯率從 3/120 膨脹到 17/120。評分前要先看判錯的原始輸出，區分「格式不符」和「答錯」。

---
## 3. 沒設 `num_ctx`：前段被靜默截斷

> [!warning] 超過 context 上限時不會報錯
> 這次實測中，Ollama 沒設 `num_ctx` 時，7,752 tokens 的 prompt 只有最後 2,050 tokens 進到模型；前面的內容被直接丟掉，API 沒有任何錯誤或警告。針在開頭時，模型回答了一個**編造的 code**。

---
### 3.1 為什麼要注意

用 Ollama、llama.cpp 這類本機 server 時，模型標稱的 context（`qwen2.5:1.5b` 是 32,768）和 server **實際配置**的 context 是兩回事。實際配置太小時，server 會截掉 prompt 的前段來塞進去。這比「長 context 品質下降」更糟：資訊根本沒進到模型，而且看起來一切正常。

---
### 3.2 圖解：同一個 7,752 tokens 的 prompt

```mermaid
flowchart LR
    P["prompt：7,752 tokens<br>開頭：The secret access code<br>for the Orion vault is 7316.<br>⋯ 小鎮句子 ⋯<br>結尾：問題"]
    P -->|"沒設 num_ctx"| T["只留最後 2,050 tokens<br>開頭的針被丟掉"]
    T --> A1["回答 8109<br>⚠️ 編造"]
    P -->|"針改放在結尾，仍沒設 num_ctx"| T2["只留最後 2,050 tokens<br>針還在"]
    T2 --> A2["回答 7316 ✓"]
    P -->|"num_ctx 20480"| F["7,752 tokens 全部進模型"]
    classDef bad fill:#ffebee,stroke:#e53935
    classDef good fill:#e8f5e9,stroke:#43a047
    class A1 bad
    class A2,F good
```

- 針在結尾時答對，**不代表**設定沒問題，只是剛好被留下的那段包含答案。
- 判斷有沒有被截斷，要比較自己算的 token 數和 server 回傳的 `prompt_eval_count`。

---
### 3.3 實測

```python
def ask(prompt, num_ctx, num_predict=12):
    opts = {"temperature": 0, "num_predict": num_predict, "seed": 0}
    if num_ctx:
        opts["num_ctx"] = num_ctx                 # omitted -> server default
    body = json.dumps({"model": "qwen2.5:1.5b", "prompt": prompt, "stream": False, "options": opts}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body, {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=1800))
    return r["response"].strip(), r.get("prompt_eval_count")

for d in [0.0, 1.0]:
    p = build(8000, d, 7316, seed=1, hard=False)   # needle at depth 0% / 100%
    ans, pe = ask(p, None)
```

```text
default num_ctx L=8000 (qwen tokens 7752) depth=0.00 -> '8109' prompt_eval=2050
default num_ctx L=8000 (qwen tokens 7752) depth=1.00 -> '7316' prompt_eval=2050
```

- `qwen tokens 7752`：用 Qwen2.5 tokenizer 算出的 prompt 長度。
- `prompt_eval=2050`：Ollama 實際送進模型的 token 數。7,752 → 2,050，約 74% 的內容被丟掉。
- 同一個 prompt 加上 `num_ctx: 20480` 後，`prompt_eval_count` 是完整長度（<u>Section 2</u> 的每一筆都有設，見 <u>Section 2</u> 的輸出）。

---
### 3.4 怎麼設定

| 方式 | 寫法 | 範圍 |
| :-- | :-- | :-- |
| 單次 request（本篇用的） | API `options` 加 `"num_ctx": 20480` | 只有這次呼叫 |
| Modelfile | `PARAMETER num_ctx 20480`，再 `ollama create` 一個新模型名 | 用這個模型名的所有呼叫 |
| Server 預設 | 環境變數 `OLLAMA_CONTEXT_LENGTH=20480` | 這個 Ollama server 的所有模型（引自官方文件，未實測） |

- `num_ctx` 越大，KV cache 佔的記憶體越大：`qwen2.5:1.5b` 每 token 28 KiB（fp16），20,480 tokens 約 560 MiB（**推論**，依 [03-kv-cache.md](03-kv-cache.md) <u>Section 2.3</u> 的數字）。
- 2,050 是這台機器在 Ollama 0.32.4 預設設定下觀察到的值；不同版本、不同環境變數下預設值可能不同，所以每次都要用 `prompt_eval_count` 確認，不要假設。
