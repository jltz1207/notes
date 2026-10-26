---
title: 在應用程式裡控制 context window（預算、裁剪、計數、結束原因、壓縮時機）
aliases: [context budget, token budget, trim_messages, 控制 context window, context window good practice]
tags: [context-engineering, tokens, langchain, ollama, claude, prompt-caching]
created: 2026-10-26
related:
  - "[[01-token-counting]]"
  - "[[02-latency]]"
  - "[[04-long-context-quality]]"
  - "[[01-context-window-management]]"
  - "[[04-context-window]]"
  - "[[02-pruning]]"
---
# 在應用程式裡控制 context window

> [!summary] TL;DR
> - **先扣輸出，再分輸入**：`num_ctx 2048` − 輸出保留 256 − 安全邊際 64 = 輸入預算 1,728；扣掉 system 55、這輪問題 17，剩 1,656 給歷史，約 9 輪（實測）。
> - **不控制的話，歷史每輪約 +168 tokens**：ACME 客服例子第 13 輪 1,961 tokens，超過輸入上限 1,792；第 15 輪 2,296，超過 `num_ctx`（實測）。Claude 會回 400，Ollama 會靜默截斷，LangChain 兩邊都不會 raise（讀原始碼確認）。
> - **`trim_messages` 要設 `include_system=True`、`start_on="human"`**：漏掉 `include_system` 時，自訂 system 被裁掉，Qwen template 會自動補上預設的 `You are Qwen…`，規則就悄悄消失了（實測）。第 1 輪的訂單編號 `A-1024` 一定會被裁掉，要另外釘進 system（+22 tokens）。
> - **`token_counter` 用錯，裁剪等於沒做**：同一個 2,296 tokens 的 request，`count_tokens_approximately` 數出 875（低估 62%），裁完仍超過 `num_ctx`；直接傳 `ChatOllama` 物件會用 GPT-2 tokenizer，數出 5,975（高估 160%），裁得太多（實測，見 <u>Section 4.2</u>）。
> - **輸出上限要明確設，並且每次都檢查結束原因**：`ChatAnthropic` 沒設 `max_tokens` 時，會自動填入模型的最大輸出（`claude-opus-5-5` 為 128,000；不認得的模型名稱為 4,096，實測）。
> - **到門檻才 compact，不要每輪都 trim**：每輪 trim 時，request 一直貼著預算，第 11 輪起相鄰 request 只共用 58–62 tokens 的前綴（大約就是 system 55，實測，見 <u>Section 3.6</u>）；到門檻才 compact 的話，只有 compact 那一輪會斷，第 11→12 輪整段 724 tokens 都能重用（實測，見 <u>Section 6.2</u>）。對 TTFT 的影響沒有實測。

> [!info] 查證
> - 查證日期：2026-10-26。
> - **實測**部分：Python 3.14.4，langchain-core 1.7.0、langchain-ollama 1.1.0、langchain-anthropic 1.7.6、transformers 5.20.2、tokenizers 0.23.3、Jinja2 3.1.6。在 scratchpad 的拋棄式 venv 執行。所有 mermaid 用 `mermaid.parse()`（mermaid 11.4.1 + jsdom 25.0.1）驗證過。
> - **這次沒有跑模型**：環境裡沒有 Ollama server，也沒有 Claude API key。
>     - Token 數一律用 `Qwen/Qwen2.5-1.5B-Instruct` 的 tokenizer 和 chat template 計算。
>     - 沒有 tool 時，這樣算出的數字和 Ollama 回報的 `prompt_eval_count` 一致：[01-token-counting.md](01-token-counting.md) <u>Section 1.2</u> 的 A、B 兩個 request，server 在 2026-10-19 回報 48、44；這次用同一個 tokenizer 和 template 重算，也是 48、44。
>     - 所以本篇的 token 數可以當成 server 的數字看待，但這是**推論**。
> - 對話內容是預先寫好的，不是模型生成的；<u>Section 6</u> 的摘要也是寫死的字串。
> - 「模型會忘掉規則 / 答不出訂單編號」沒有用模型實測，標為**推論**。
> - LangChain 的行為（預設值、會不會 raise、欄位名稱）是讀安裝版本的原始碼並建立物件確認的，不需要連 server。
> - 已有筆記不重複：RAG 的 upstream / midstream / downstream 三層策略與 token 分配比例見 [01-context-window-management.md](../../rag/concept/advanced/rag_techniques/production-patterns/01-context-window-management.md)；LLM 上限 vs application 上限見 [04-context-window.md](../../rag/code/langchain/tokens-and-context/04-context-window.md)；LangGraph 的 `RemoveMessage` 與 summary node 見 [02-pruning.md](../../agent/state-schema/02-pruning.md)；tool output 的大小留給 `05-agent/01-tool-output.md`（尚未撰寫）。

---
## 0. 2,048 tokens 要分給誰？

### 0.1 例子：ACME 客服助理

全篇只用這一個例子：

- 模型：`qwen2.5:1.5b`，`num_ctx 2048`（故意設小，讓上限很快被碰到）
- 輸出上限：`num_predict 256`
- System prompt：`你是 ACME 客服助理。一律用繁體中文回答，回答結尾加上「—ACME 助理」。`
- 第 1 輪：使用者說「我叫陳小明，訂單編號 A-1024。」
- 第 2–14 輪：每輪附一段檢索來的政策文件（退貨、運費、保固…），再問一個問題
- 第 15 輪：問「請問我的訂單編號是多少？」

> 第 15 輪的答案只在第 1 輪出現過。這個問題就是用來測歷史有沒有被保留下來。

---
### 0.2 一步一步算

每一步的數字都來自 <u>Section 1.3</u>、<u>Section 3.2</u> 的實測：

```text
步驟 1 context window（num_ctx）                         → 2,048
步驟 2 先扣輸出保留 num_predict 256                      → 2,048 − 256 = 1,792
步驟 3 再扣安全邊際 64                                    → 1,792 − 64 = 1,728（輸入預算）
步驟 4 扣 system prompt（含釘住的客戶資料，見 Section 3.4）→ 1,728 − 55 = 1,673
步驟 5 扣第 15 輪的問題（含 assistant 開頭標記）          → 1,673 − 17 = 1,656（給歷史）
步驟 6 每輪歷史平均 167.9 tokens                          → 1,656 ÷ 167.9 = 9.86，最多放 9 輪
```

- 步驟 2 一定要排在輸入前面。輸出和輸入共用同一個 window，先把輸入塞滿的話，答案就沒有空間了。
- 步驟 3 的 64 是本篇自己選的經驗值，沒有官方建議。
    - 它用來吸收計數誤差。例如有 tool 時，HF template 和 server 會差 25 tokens（[01-token-counting.md](01-token-counting.md) <u>Section 0.3</u>）。
- 步驟 6 的 9 輪，和 <u>Section 3.2</u> 實際用 `trim_messages` 裁剪後留下的輪數一致。

> **LLM 的 response 也佔 context window 嗎？**：會，而且分兩種身份：
>
> - **這一輪正在生成的 response 算 output**：每生成一個 token 就佔一格，用的是步驟 2 預留的 256。
> - **前幾輪的 response 算 input**：它變成 `AIMessage` 留在歷史裡，下一輪跟著一起送出，也照 input 計費。
>     - 步驟 6 的「每輪 167.9 tokens」指的是 **user + assistant 一對**。以第 2 輪為例：一對 168，user 訊息 117，所以 assistant 約 51（168 − 117，含 template token；見 <u>Section 1.3</u>）。
>
> ```text
> 第 15 輪 request（input）：
>   system                      55
>   第 1–14 輪 user + assistant  ← 舊的 response 在這裡，算 input
>   這輪的問題                  17
> 第 15 輪生成中（output）：     ≤ 256  ← 這輪的 response
> ─────────────────────────────────
> 全部加起來 ≤ num_ctx 2,048
> ```
>
> 這一輪的 response 用的是 `num_predict` 那一塊；到了下一輪，它就變成歷史，會被 `trim_messages` 裁剪或壓縮。

<br/>

> 預算的順序是：輸出 → 邊際 → 固定區塊 → 這一輪 → 剩下的才給歷史。

---
## 1. 為什麼 app 要自己控制

### 1.1 為什麼要注意

超過上限時，各層的反應不一樣：

- **Claude API**：輸入本身超過 context window，回 400 `prompt is too long`（[01-token-counting.md](01-token-counting.md) <u>Section 3.2</u>，引自官方文件，未實測）。
- **Ollama**：不報錯，直接截掉前段。
    - `/api/generate` 實測過：7,752 tokens 只有最後 2,050 tokens 進到模型（[04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md) <u>Section 3.3</u>）。
    - `/api/chat`（傳 messages）超過時，會丟掉哪幾則訊息，這次沒有測（未實測）。
- **LangChain 不會替你檢查**：
    - 在 langchain-anthropic 1.7.6 和 langchain-ollama 1.1.0 的 `chat_models.py` 裡，搜不到任何和 `stop_reason`、`done_reason`、截斷相關的 `raise`（讀原始碼）。
    - 所以被截斷的回應，會像正常回應一樣回傳。

> 模型只看單一 request 的上限，對話歷史卻會一直累積。控制長度是 app 的責任（[04-context-window.md](../../rag/code/langchain/tokens-and-context/04-context-window.md) 的「LLM vs Application」）。

---
### 1.2 圖解：每一輪都把全部歷史送出去

```mermaid
flowchart LR
    R2["第 2 輪<br>113 tokens"] -->|"每輪約 +168"| R7["第 7 輪<br>956 tokens"]
    R7 -->|"每輪約 +168"| R12["第 12 輪<br>1,790 tokens<br>已超過輸入預算 1,728"]
    R12 -->|"+171"| R13["第 13 輪<br>1,961 tokens<br>超過 2,048 − 256 = 1,792"]
    R13 -->|"+335（兩輪）"| R15["第 15 輪<br>2,296 tokens<br>超過 num_ctx 2,048"]
    R15 -.->|"推論：前段被截掉"| L["system 規則<br>和 A-1024 一起消失"]
    classDef warn fill:#fff8e1,stroke:#f9a825
    classDef bad fill:#ffebee,stroke:#e53935
    class R12,R13 warn
    class R15,L bad
```

- 第 13 輪起，`留給輸出的空間不到 256 tokens`，答案可能比平常更早被切斷（**推論**）。
- 第 15 輪的 request 比 `num_ctx` 多 248 tokens。最前面剛好是 system 和第 1 輪，也就是這一輪需要的答案（虛線部分是**推論**，依 `/api/generate` 的實測行為）。

---
### 1.3 實測

```python
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, convert_to_openai_messages
from transformers import AutoTokenizer

NUM_CTX, NUM_PREDICT, MARGIN = 2048, 256, 64
tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")
SYSTEM = "你是 ACME 客服助理。一律用繁體中文回答，回答結尾加上「—ACME 助理」。"
FINAL_Q = "請問我的訂單編號是多少？"

def qwen_count(messages, add_generation_prompt=False):
    # 套 Qwen2.5 chat template 後的 token 數；沒有 tool 時和 Ollama 的 prompt_eval_count 一致
    ids = tok.apply_chat_template(convert_to_openai_messages(messages),
                                  add_generation_prompt=add_generation_prompt, tokenize=True)
    return len(ids["input_ids"] if hasattr(ids, "keys") else ids)

for n in range(1, 15):                       # n = 已經結束的輪數
    req = full_history(n) + [HumanMessage(FINAL_Q)]   # system + 前 n 輪 + 新問題
    size = qwen_count(req, add_generation_prompt=True)
```

```text
== E1a component sizes (Qwen2.5 template tokens)
system only: 33
round 1 pair: 63
round 2..14 pairs: [168, 185, 158, 171, 161, 171, 157, 150, 175, 181, 171, 177, 158] avg 167.9
one user msg w/ doc (round 2): 117  doc text only: 102

== E1b request size per round, naive (system + all past rounds + FINAL_Q)
num_ctx=2048 num_predict=256 -> input must stay <= 1792
round  2: past rounds= 1 msgs= 4 input_tokens=  113
round  3: past rounds= 2 msgs= 6 input_tokens=  281
round  4: past rounds= 3 msgs= 8 input_tokens=  466
round  5: past rounds= 4 msgs=10 input_tokens=  624
round  6: past rounds= 5 msgs=12 input_tokens=  795
round  7: past rounds= 6 msgs=14 input_tokens=  956
round  8: past rounds= 7 msgs=16 input_tokens= 1127
round  9: past rounds= 8 msgs=18 input_tokens= 1284
round 10: past rounds= 9 msgs=20 input_tokens= 1434
round 11: past rounds=10 msgs=22 input_tokens= 1609
round 12: past rounds=11 msgs=24 input_tokens= 1790
round 13: past rounds=12 msgs=26 input_tokens= 1961 OVER input budget
round 14: past rounds=13 msgs=28 input_tokens= 2138 OVER num_ctx
round 15: past rounds=14 msgs=30 input_tokens= 2296 OVER num_ctx
```

- `round N` 是第 N 輪的 request，內容是 system、前 N−1 輪，再加 `FINAL_Q`。
- 一輪（使用者 + 助理）約 168 tokens。其中使用者訊息 117 tokens，文件本身佔 102。
    - 歷史長得快，主要是**每輪附的文件**一起留在歷史裡。
- `OVER input budget` 這個旗標是拿 1,792 比的，還沒扣邊際；扣掉邊際後的 1,728，在第 12 輪（1,790）就已經超過了。

---
## 2. Good practice 1：先定預算，每個區塊各有上限

### 2.1 這個設定在決定什麼

Context window 是輸入和輸出共用的。不先切好，就會出現兩種失敗：

- 輸入太長：Claude 回 400，Ollama 靜默截斷（<u>Section 1.1</u>）。
- 輸入剛好塞滿：輸出沒有空間，答案在句子中間被切斷（[01-token-counting.md](01-token-counting.md) <u>Section 3.4</u> 實測）。

> 公式：`輸入預算 = context window − 輸出上限 − 安全邊際`；其中「歷史」只能拿其他區塊用剩的部分。

---
### 2.2 圖解：第 15 輪裁剪後，2,048 怎麼分

```mermaid
pie showData
    title "第 15 輪 request（num_ctx 2048，裁剪後實測）"
    "歷史 9 輪" : 1501
    "輸出保留 num_predict" : 256
    "未用到" : 155
    "安全邊際" : 64
    "system（含釘住的客戶資料）" : 55
    "這輪問題" : 17
```

- 輸入實際是 1,573 tokens（55 + 1,501 + 17），比預算 1,728 少 155。
    - 原因：`trim_messages` 以「整則訊息」為單位，再多放一輪（約 168）就會超過。
- 歷史佔了輸入的 95%。要省 token，先從歷史和它帶著的文件下手。

---
### 2.3 每個區塊的上限

| 區塊 | 本例大小（實測） | 上限怎麼定 | 超過時 |
| :-- | --: | :-- | :-- |
| 輸出 | 256 | `num_predict` / `max_tokens` 明確設定 | 截斷，要檢查結束原因（<u>Section 5</u>） |
| System prompt | 55 | 固定；每加一條規則都要算 | 精簡規則，或改用 tool / 檢索 |
| Tool 定義 | 本例沒有 | 一個小 tool +143（[01-token-counting.md](01-token-counting.md) <u>Section 0.2</u>） | 只掛這次需要的 tool |
| 這輪的檢索文件 | 102 | top-k × chunk 大小（[01-context-window-management.md](../../rag/concept/advanced/rag_techniques/production-patterns/01-context-window-management.md) <u>Section 3.1</u>） | rerank 縮到 top-K |
| 這輪的問題 | 17 | 通常很小，但要防使用者貼長文 | 截斷或拒收 |
| 歷史 | 剩下的（本例 1,501） | 預算減掉以上全部 | 裁剪或壓縮（<u>Section 3</u>、<u>Section 6</u>） |

---
### 2.4 怎麼設定

```python
from langchain_ollama import ChatOllama
from langchain_anthropic import ChatAnthropic

NUM_CTX, NUM_PREDICT, MARGIN = 2048, 256, 64
INPUT_BUDGET = NUM_CTX - NUM_PREDICT - MARGIN        # 1728

local = ChatOllama(model="qwen2.5:1.5b", num_ctx=NUM_CTX, num_predict=NUM_PREDICT)
claude = ChatAnthropic(model="claude-opus-5-5", max_tokens=1024)
```

`ChatAnthropic` 沒設 `max_tokens` 時，會自己填一個值（實測，建立物件後讀 `.max_tokens`）：

```text
claude-opus-5-5 128000
claude-haiku-4-5 64000
claude-foo 4096
```

- 原始碼的 `set_default_max_tokens` 會讀 model profile 的 `max_output_tokens`，找不到時用 fallback `4096`。
    - 結果是：沒設的話，輸出上限就是模型的最大值，預算裡的「輸出保留」沒有作用。
- `ChatOllama` 的 `num_ctx`、`num_predict` 預設都是 `None`，也就是交給 server 決定。
    - docstring 寫 `num_predict` 的預設是 `128`（未實測）。
    - `num_ctx` 沒設時，曾觀察到只有 2,050（[04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md) <u>Section 3.4</u>）。
    - 兩個都要明確設定，預算才算得準。

---
## 3. Good practice 2：裁剪歷史

### 3.1 為什麼要注意

照 <u>Section 1.3</u> 的速度，第 12 輪就超過輸入預算。每次送出前都要把歷史裁到預算內，而裁剪的規則決定了留下什麼、丟掉什麼。

---
### 3.2 實測：`trim_messages` 三種寫法

三種寫法裁的都是同一個 request：第 15 輪、沒有裁剪過的版本。

```python
from langchain_core.messages import trim_messages

req = full_history(14) + [HumanMessage(FINAL_Q)]      # 第 15 輪，30 則訊息，2,296 tokens
```

```text
INPUT_BUDGET = 2048 - 256 - 64 = 1728
round 15 naive request: 30 msgs, 2296 tokens
```

- 30 則 = system 1 則 + 第 1–14 輪各一對（28 則）+ 這輪問題 1 則。
- 要從 2,296 裁到 1,728 以內，至少要丟掉 568 tokens。

---
#### 寫法 A：`include_system=True` + `start_on="human"`（建議）

```python
good = trim_messages(req, max_tokens=INPUT_BUDGET, token_counter=qwen_count,
                     strategy="last", include_system=True, start_on="human")
```

參數說明：
- `max_tokens=INPUT_BUDGET`：裁完的總大小不能超過 1,728（<u>Section 0.2</u> 步驟 3）。
- `token_counter=qwen_count`：用什麼數 token，影響很大，見 <u>Section 4</u>。
- `strategy="last"`：從最新的訊息往回保留。
- `include_system=True`：第一則如果是 `SystemMessage`，一定保留，不計入被裁的範圍。
- `start_on="human"`：裁完後，歷史要從使用者訊息開始，開頭多出來的 AI 訊息丟掉。

結果：
- 留下 20 則 = system 1 則 + 最近 9 輪（18 則）+ 這輪問題 1 則。
    - 9 輪和 <u>Section 0.2</u> 步驟 6 算出來的一致。
- `system kept=True`：自訂的 ACME 規則還在。
- 歷史從使用者訊息「[參考文件：發票政策]…」開始，每一則 AI 回答前面都有它對應的問題。
- 1,551 tokens，比預算少 177，但再往前多放一輪就會超過。
    - 從寫法 C 可以看出來：付款政策那一輪，只有 AI 回答放得進去，附了文件的使用者訊息放不下。

> 三個條件都滿足：在預算內、system 還在、歷史從問題開始。

---
#### 寫法 B：漏掉 `include_system`

```python
no_sys = trim_messages(req, max_tokens=INPUT_BUDGET, token_counter=qwen_count,
                       strategy="last", start_on="human")
```

- `include_system` 的預設是 `False`，所以 system 被當成普通訊息，和歷史一起按位置裁剪。
    - system 是最舊的一則，`strategy="last"` 一定會先把它丟掉。
- 留下 21 則 = 最近 10 輪（20 則）+ 這輪問題 1 則。
    - 比寫法 A 多一輪（付款政策那一輪），因為 system 的空間也被拿來放歷史了。
- **規則不見了，request 看起來卻完全正常**：
    - 把結果套 template 渲染出來，第一段是 `<|im_start|>system` / `You are Qwen, created by Alibaba Cloud. You are a helpful assistant.`（實測）。
    - 沒有 system 時，Qwen template 會自動補上這份預設的 system。
    - 所以「一律用繁體中文、結尾加 —ACME 助理」消失了，也不會有任何錯誤訊息。

> 數字看起來更好（多留一輪、1,710 更接近預算），但換掉的是最重要的那一則。

---
#### 寫法 C：漏掉 `start_on`

```python
no_start = trim_messages(req, max_tokens=INPUT_BUDGET, token_counter=qwen_count,
                         strategy="last", include_system=True)
```

- system 有保留，這部分和寫法 A 一樣。
- 留下 21 則 = system 1 則 + 付款政策那一輪的 **AI 回答** 1 則 + 最近 9 輪（18 則）+ 這輪問題 1 則。
    - Binary search 只看 token 數：AI 回答放得進去，它前面那則附了文件的使用者訊息放不下，於是只留下後半輪。
- 和寫法 A 比，多的就是這則 AI 回答：1,606 − 1,551 = 55，大約是這則回答的大小（兩次實測相減的**推論**；template token 讓數字不一定能直接相加）。
- **歷史從 AI 訊息開始**：
    - 第一則是助理回覆的「關於付款：…」，對應的使用者問題被裁掉了。
    - 對模型來說，這是一個沒有問題的回答；有些 API 對訊息的角色順序也有要求（**推論**，這次沒有送出測試）。

> `start_on="human"` 做的事，就是把這則落單的 AI 回答丟掉，讓結果變回寫法 A。

---
### 3.3 三種寫法對照

| 寫法 | 留下 | Tokens | 自訂 system | 歷史第一則 | 問題 |
| :-- | --: | --: | :-- | :-- | :-- |
| A：`include_system=True` + `start_on="human"` | 20 則 | 1,551 | 保留 | human（發票政策） | 沒有 |
| B：漏掉 `include_system` | 21 則 | 1,710 | **被裁掉**，template 補上 Qwen 預設 | human（付款政策） | 規則靜默消失 |
| C：漏掉 `start_on` | 21 則 | 1,606 | 保留 | **ai**（關於付款） | 回答沒有對應的問題 |

- 三種寫法都把第 1 輪裁掉了（`A-1024 in history=False`），這是下一節要處理的問題。

---
### 3.4 被裁掉的重要資訊要另外保存

`trim_messages` 只看位置，不看內容。最重要的資訊如果出現在最早的那幾輪，一定會先被裁掉。

做法是把事實從對話裡抽出來，釘在 system prompt：

```python
PINNED = SYSTEM + "\n已知客戶資料：姓名 陳小明，訂單編號 A-1024。"
req2 = [SystemMessage(PINNED)] + req[1:]
pinned = trim_messages(req2, max_tokens=INPUT_BUDGET, token_counter=qwen_count,
                       strategy="last", include_system=True, start_on="human")
```

- 第 1 輪還是被裁掉了，但 `A-1024` 留在 system 裡，代價是 +22 tokens（33 → 55）。
- 能不能答對第 15 輪，這次沒有用模型實測（**推論**：答案在 context 裡，至少有機會答對；不在的話一定答不出來）。
- 事實怎麼抽：
    - 用 `with_structured_output` 抽成 schema：[02-schema-structured-output.md](../../agent/memory/02-schema-structured-output.md)
    - 在 LangGraph 裡用 summary node 定期摘要：[02-pruning.md](../../agent/state-schema/02-pruning.md)

---
### 3.5 每輪 trim 的代價：前綴每輪都斷

每一輪送出前都用 `trim_messages`（寫法 A）裁到預算內，就是「每輪 trim」，也叫滑動視窗。它有一個看不到的代價：request 的開頭每一輪都在變。

> Prefix cache 是嚴格的前綴比對，開頭一變 -> 後面全部要重算：

- 開頭多一個字元，Ollama 的 TTFT 就從 0.27 秒回到 48 秒（[02-latency.md](02-latency.md) <u>Section 3.3</u>，7,783 tokens 實測）。
- Claude 的 prompt caching 也是前綴比對（[0_prompt-cache-invalidation.md](../../../claude-code/2_context-and-cost/0_prompt-cache-invalidation.md)）。

**輸入預算 `INPUT_BUDGET` 1,728**

```mermaid
flowchart LR
    S10["第 10 輪<br>1,560 tokens<br>還不用 trim"] -->|"共用 58<br>開始 trim"| S11["第 11 輪<br>1,741 -> 1,678 tokens"]
    S11 -->|"共用 62<br>又 trim 一次"| S12["第 12 輪<br>1,683 tokens"]
    classDef bad fill:#ffebee,stroke:#e53935
    class S11,S12 bad
```

- 「共用」是 shared prefix：把相鄰兩輪的 request 套 Qwen template 轉成 token id，從第一個 token 開始往後比，有幾個完全相同（實測；system 是 <u>Section 3.4</u> 的 `PINNED`）。
- 第 11 輪起每一輪都斷，能重用的只有開頭 58–62 個 token。


> Trim 的目標是「不超過預算」，不是「縮小」：歷史還在累積時，trim 後的大小會一直貼著預算。

<br/>

> **為什麼只共用 58**：
>
> ```text
> 第 10 輪：[system + 釘住的客戶資料] <|im_start|>user\n 我叫陳小明，訂單編號 A-1024。 ...
> 第 11 輪：[system + 釘住的客戶資料] <|im_start|>user\n [參考文件：... ...
>           └────────── 55 ──────────┘└────── 3 ──────┘↑ 從這裡開始不同
> ```
>
> - **前 55**：`PINNED` system（實測 55）。它兩輪都在最前面，是因為 `include_system=True`；漏掉的話，system 是最舊的一則，會最先被裁掉（<u>Section 3.2</u> 寫法 B）。
> - **再多 3**：兩輪的下一則都是 user，`<|im_start|>`、`user`、`\n` 這 3 個 template token 也相同（實測：逐個 decode 第 56–58 個 token；第 59 個第 10 輪是「我」、第 11 輪是 `[`）。
> - **第 59 個開始不同**：第 10 輪的歷史從第 1 輪「我叫陳小明…」開始；第 11 輪丟掉了第 1 輪，改從「[參考文件：…」開始。
> - **第 11→12 輪共用 62**：兩輪的歷史都從「[參考文件：…」開頭，多共用了這幾個字；接下來是哪一份文件就不同了，所以又斷（**推論**）。
>
> 每輪 trim 能重用的只有 system；其餘約 1,620 tokens 每一輪都要重新 prefill。到門檻才 compact 的做法見 <u>Section 6</u>。

<br/>

> [!warning] 易變的內容不要放在前綴
> 把時間戳、request ID、「目前還剩 N tokens」這類每輪都會變的內容放進 system prompt，等於每輪都從第一個 token 開始斷，連這 55 個 token 也保不住（**推論**，依 [02-latency.md](02-latency.md) <u>Section 3.3</u> 第 ④ 筆）。

---
### 3.6 Trim 和 compact 有什麼不同

Compact 是另一種縮短歷史的做法：叫 LLM 把舊的部分寫成一段摘要，用摘要取代原文，最近幾輪保留原文。

| | Trim（`trim_messages`） | Compact（摘要壓縮） |
| :-- | :-- | :-- |
| 怎麼做 | 丟掉最舊的整則訊息（<u>Section 3.5</u>） | LLM 把舊歷史寫成摘要，取代原文 |
| 被丟掉的資訊 | 完全消失 | 留下摘要，細節可能漏掉 |
| 成本 | 只數 token，不呼叫模型 | 多一次 LLM 呼叫：花 tokens，也花時間 |
| 通常什麼時候做 | 每一輪，滑動視窗 | 累積到門檻才做一次 |
| 對 prefix cache | 超過預算後，每一輪前綴都變 | 只在壓縮那一輪變，之後前綴又穩定增長 |

- 前綴差多少：每輪 trim 從第 11 輪起只共用 58–62 tokens（<u>Section 3.6</u>）；到門檻才 compact 只在第 11 輪斷一次（<u>Section 6.2</u>）。
    - 這個比較同時改了「怎麼縮」和「什麼時候縮」兩個變數。前綴穩不穩，主要看是不是每輪都改開頭，不一定是因為用了 compact（**推論**；「到門檻才 trim」沒有測）。
- **兩種都會丟資訊**：第 1 輪的 `A-1024` 被 trim 掉就沒了；摘要沒寫到的話，compact 也一樣會丟。
    - 一定要留的事實，照 <u>Section 3.4</u> 另外釘進 system 或結構化 state，不要只靠歷史。
- 兩者可以一起用：平常往後加，到門檻時 compact；compact 後仍超過預算時，再用 trim 兜底（
- Claude Code 的 `/compact` 屬於 compact，觸發門檻見 [1_compaction-threshold.md](../../../claude-code/2_context-and-cost/1_compaction-threshold.md)。

---
## 4. Good practice 3：`token_counter` 要用模型自己的

### 4.1 為什麼要注意

`trim_messages` 只相信 `token_counter` 給的數字。數字錯了，裁剪就跟著錯，而且不會有任何錯誤訊息。

---
### 4.2 判斷流程：`token_counter` 該用哪個

```mermaid
flowchart TD
    Q{"呼叫哪個模型？"} -->|"本機開源模型<br>例：qwen2.5:1.5b"| T{"request 有 tool 嗎？"}
    T -->|"沒有"| H["自己套 HF chat template<br>qwen_count：2,296 = server"]
    T -->|"有"| H2["HF template 會差<br>例：212 vs 187<br>加大安全邊際"]
    Q -->|"Claude"| C["count_tokens API<br>或 ChatAnthropic 當 counter<br>每次都是一次 API 呼叫"]
    Q -.->|"⚠️ 直接傳 ChatOllama 物件"| G["GPT-2 tokenizer<br>5,975，高估 160%"]
    Q -.->|"⚠️ token_counter='approximate'"| A["875，低估 62%<br>裁完仍超過 num_ctx"]
    classDef bad fill:#ffebee,stroke:#e53935
    classDef good fill:#e8f5e9,stroke:#43a047
    class G,A bad
    class H good
```

- 兩條虛線是本篇實測到的錯誤選法，`trim_messages` 都不會報錯。
    - 875、5,975 是兩個 counter 對 <u>Section 3.2</u> 那個 `req`（實際 2,296 tokens）數出來的值（實測）。
    - 「裁完仍超過」的原因：875 小於預算 1,728，`trim_messages` 判斷完全不用裁，30 則全部送出，實際 2,296 大於 `num_ctx` 2,048。
- 有 tool 時，自己數一定會有誤差，只能靠安全邊際吸收，或改用 server 端計數。

---
## 5. Good practice 4：輸出上限與結束原因

### 5.1 為什麼要注意

- 模型不知道 `max_tokens` 是多少，到了上限就直接停，句子沒講完（[01-token-counting.md](01-token-counting.md) <u>Section 3.4</u>：`num_predict=20` 時 `done_reason='length'`）。
- `LangChain 不會因為截斷 raise`（<u>Section 1.1</u>），所以 app 必須自己看結束原因。

---
### 5.2 各家的欄位

| Integration | 輸出上限參數 | 結束原因欄位 | 被截斷的值 | 輸入 token 數 |
| :-- | :-- | :-- | :-- | :-- |
| `ChatOllama` | `num_predict` | `response_metadata["done_reason"]` | `length` | `usage_metadata["input_tokens"]`，來自 `prompt_eval_count` |
| `ChatAnthropic` | `max_tokens` | `response_metadata["stop_reason"]` | `max_tokens`、`model_context_window_exceeded` | `usage_metadata["input_tokens"]` |

- `ChatOllama` 的欄位是讀 langchain-ollama 1.1.0 原始碼確認的（`done_reason` 的值有 `stop`、`length`、`load`；`input_tokens` 取自 `prompt_eval_count`）。
- `ChatAnthropic` 的 `stop_reason` 是讀 langchain-anthropic 1.7.6 原始碼確認的；兩個截斷值引自 [01-token-counting.md](01-token-counting.md) <u>Section 3.2</u>（官方文件，未實測）。

---
### 5.3 輸出上限被切斷之後，app 接下來可以怎麼處理

**什麼情況算被截斷**：模型還沒講完，就先碰到輸出上限（`num_predict` / `max_tokens`），只好停下來。

- 本例的上限是 `num_predict 256`。
    - 假設模型寫到第 256 個 token 時，回答停在「退貨流程是先登入會員，再到訂單頁…」（示意，未實測）。
    - 這時 `ChatOllama` 的 `done_reason` 是 `length`，Claude 的 `stop_reason` 是 `max_tokens`（欄位見 <u>Section 5.2</u>）。
- LangChain 不會因為截斷 raise，半句話會像正常回答一樣回傳（<u>Section 5.1</u>），所以要由 app 自己檢查。

以下四種處理方式都是**推論**，沒有實測。

---
**1. 提示使用者**

- 照樣把回答顯示出來，但加一句「回答因長度限制被截斷」。

> 最簡單；重點是不要讓使用者把半句話當成完整答案。

---
**2. 要求續寫**

- 把被截斷的回答當成 `AIMessage` 放回歷史，再送一則 `HumanMessage`「請接著寫完」。
- 代價：
    - 多一次 LLM 呼叫。
    - 那段半截的回答變成 input，歷史又變長了（前幾輪的 response 算 input，見 <u>Section 0.2</u> 的補充）。

> 答案能補完，但要付一次呼叫和更長的歷史。

---
**3. 提高上限重試**

- 例如把 `num_predict` 從 256 調高到 512，再送一次。
- 輸出和輸入共用 2,048：輸出多拿 256，輸入預算就從 1,728 降到 1,472（2,048 − 512 − 64）。
    - 只有歷史還沒塞滿時才行；否則要先裁剪或壓縮歷史（<u>Section 3</u>、<u>Section 6</u>），再重試。

> 輸出多一格，輸入就少一格。

---
**4. 事先限制格式**

- 在 system prompt 寫「回答 150 字以內」，讓模型自己控制長度。
- 模型看得到 prompt 裡的文字，但**看不到** `max_tokens` 這個參數。
    - 它不知道自己什麼時候會被切，只能靠 prompt 告訴它。

> 前三種是截斷之後的補救，第四種是預防。

---
## 6. Good practice 5：到門檻才 compact

### 6.1 為什麼要注意

每輪 trim 讓 request 的開頭每一輪都在變，第 11 輪起只能重用 58–62 個 token（<u>Section 3.6</u>）。

Compact 換一種做法：

- 平常只往後加，不動開頭。
- Request 超過預算時，才把最近 3 輪以外的歷史換成一段摘要，之後繼續往後加。

> 開頭只在 compact 那一輪變一次。

---
### 6.2 圖解：第 10–12 輪，相鄰 request 共用多少前綴

**輸入預算 `INPUT_BUDGET` 1,728**

```mermaid
flowchart LR
    T10["第 10 輪<br>1,560 tokens"] -->|"共用 58<br>compact：換成摘要"| T11["第 11 輪<br>724 tokens"]
    T11 ==>|"共用 724<br>整段重用"| T12["第 12 輪<br>897 tokens"]
    classDef good fill:#e8f5e9,stroke:#43a047
    class T12 good
```

> **共用**: 相鄰兩輪的 request，從第一個 token 開始有多少完全一樣。這部分才能被 `prefix cache` 重用。

- 圖中數字是實測，量法和 <u>Section 3.6</u> 一樣；system 是 `PINNED`，compact 保留最近 3 輪，摘要是寫死的字串，不是 LLM 寫的。
- **第 10→11 輪共用 58**：第 11 輪還沒 compact 時是 1,741，超過 1,728，於是 compact。
    - 舊歷史換成摘要後，system 之後的第一則 user 訊息就變了，所以只共用 system（55）加 3 個 template token。

    ```text
    第 10 輪：[system 55] <|im_start|> user \n [第 1 輪：我叫陳小明…] ... [第 7 輪] [第 8 輪] [第 9 輪] [第 10 輪問題]
    第 11 輪：[system 55] <|im_start|> user \n [摘要: 第1-7輪]                    [第 8 輪] [第 9 輪] [第 10 輪] [第 11 輪問題]
              └── 1–55 ─┘ └─── 56 ───┘ └57┘ 58 ↑ 第 59 個 token 開始不同
              └────────── 58，整段相同 ────────┘
    ```


- **第 11→12 輪共用 724**：第 11 輪的 request 就是 724 tokens，整段原封不動出現在第 12 輪開頭。

    ```text
    第 11 輪：[system] [摘要: 第1-7輪] [第 8–10 輪] [第 11 輪問題]
    第 12 輪：[system] [摘要: 第1-7輪] [第 8–10 輪] [第 11 輪問題] [第 11 輪回答] [第 12 輪問題]
              └───────────────── 724，整段相同 ─────────────────┘
    ```

    - 只有新加的 897 − 724 = 173 個 token 要重算。

> 除了 compact 那一輪，每一輪都是「前一輪整段 + 新的一輪」。

---
### 6.3 每次 compact 多少

> **範圍：最近 3 輪以外的歷史全部換掉**

- 觸發時，最近 3 輪保留原文，其餘全部換成一段摘要。
- 第 11 輪觸發時，歷史有第 1–10 輪：
    - 第 1–7 輪 → 換成摘要
    - 第 8–10 輪 → 保留原文

> 換掉的是「輪數」，不是固定的 token 數；歷史越長，一次換掉的越多。

```text
Token 數：1,741 → 724，少了 1,017

- 第 11 輪 compact 前 1,741，compact 後 724（實測）。
- 1,017 是淨減少量 =「第 1–7 輪原文」−「摘要那一對訊息」；兩者各自多大，沒有分開量。
```

**細節留下多少：沒有測**

- 本例的 `SUMMARY` 是寫死的字串，不是 LLM 寫的，所以量不出摘要保留了多少細節。
- 實際應用裡，這取決於寫摘要的 prompt 和模型；摘要沒寫到的細節就沒了（<u>Section 3.7</u>「兩種都會丟資訊」）。
    - 一定要留的事實（例如 `A-1024`），照 <u>Section 3.4</u> 釘進 system，不要指望摘要。

**多久 compact 一次**

- 到第 15 輪為止，只在第 11 輪 compact 過一次（`compactions at rounds: [11]`）；第 15 輪是 1,301，還沒到 1,728（實測）。
- 下一次大約在第 17 輪（**推論**）：
    - 從 724 開始，每輪約加 173（第 12 輪的增量）。
    - (1,728 − 724) ÷ 173 ≈ 5.8，所以約 6 輪後會再超過門檻。
- 第二次 compact 沒有測。照同一條規則推論：「舊摘要 + 第 8 輪起的原文」裡，最近 3 輪以外的部分會再換成一份新摘要。

> [!warning] 摘要的摘要
> 每 compact 一次，越早的對話就多被壓縮一次，細節越容易流失（**推論**）。早期出現、之後還會用到的事實，要另外釘進 system 或結構化 state。

---
## 7. 判斷流程：每一輪送出前後要做什麼

```mermaid
flowchart TD
    B["組 request<br>PINNED system + 歷史 + 這輪問題"] --> C{"qwen_count 大於<br>INPUT_BUDGET 1,728？"}
    C -->|"否：第 10 輪 1,560"| SEND["送出<br>num_predict 256"]
    C -->|"是：第 11 輪"| K["壓縮：最近 3 輪以外換成摘要<br>第 11 輪變 724"]
    K --> SEND
    C -.->|"⚠️ 用 approximate 數：2,296 被當成 875"| SEND
    SEND --> R{"結束原因？"}
    R -->|"stop / end_turn"| OK["回給使用者<br>記錄 input_tokens"]
    R -->|"length / max_tokens"| CUT["截斷：提示或續寫"]
    OK --> W{"input_tokens 大於預算 80%？"}
    W -->|"是：1,560 大於 1,382（1,728 × 80%）"| NEXT["下一輪先壓縮"]
    W -->|"否"| DONE["下一輪照常"]
    classDef bad fill:#ffebee,stroke:#e53935
    class CUT bad
```

- 虛線是這張圖最容易出錯的地方：counter 用錯時，預算檢查一定會通過，request 照樣超過 `num_ctx`。
- 「送出前」用自己算的數字，「送出後」用 server 回報的 `input_tokens`。兩個數字對不上時，代表 counter 或 template 有問題。

Checklist：

- [ ] `num_ctx`（或模型 context window）、`num_predict` / `max_tokens` 都明確設定，沒有交給預設值（<u>Section 2.4</u>）
- [ ] 輸入預算 = window − 輸出 − 邊際，歷史只拿剩下的（<u>Section 0.2</u>）
- [ ] `trim_messages` 設了 `include_system=True`、`start_on="human"`（<u>Section 3.3</u>）
- [ ] 關鍵事實已抽出來，釘在 system 或 state，不靠歷史保存（<u>Section 3.4</u>）
- [ ] `token_counter` 用的是模型自己的 tokenizer 和 template（<u>Section 4.2</u>）
- [ ] 每次回應都檢查結束原因，並記錄 `input_tokens`（<u>Section 5.2</u>）
- [ ] 到門檻才壓縮（<u>Section 6</u>），易變的內容放在 request 最後（<u>Section 3.6</u>）
