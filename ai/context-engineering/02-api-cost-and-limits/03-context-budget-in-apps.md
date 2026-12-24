---
title: 在應用程式裡控制 context window（預算、裁剪、計數、結束原因、壓縮時機）
aliases: [context budget, token budget, trim_messages, SummarizationMiddleware, 控制 context window, context window good practice]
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
> - **不控制的話，歷史每輪約 +175 tokens**：ACME 客服例子第 12 輪 1,882 tokens，超過輸入上限 1,792；第 13 輪 2,054，超過 `num_ctx`（實測）。Claude 會回 400，`ChatAnthropic` 把它轉成 `ContextOverflowError` raise；Ollama 會靜默截斷，`ChatOllama` 不會 raise；輸出被截斷時兩邊都不 raise（讀原始碼確認）。
> - **`trim_messages` 要設 `include_system=True`、`start_on="human"`**：漏掉 `include_system` 時，自訂 system 被裁掉，Qwen template 會自動補上預設的 `You are Qwen…`，規則就悄悄消失了（實測）。第 1 輪的訂單編號 `A-1024` 一定會被裁掉，要另外釘進 system（+22 tokens）。
> - **`token_counter` 用錯，裁剪等於沒做**：同一個 2,380 tokens 的 request，`count_tokens_approximately` 數出 848（低估 64%），裁完仍超過 `num_ctx`；直接傳 `ChatOllama` 物件會用 GPT-2 tokenizer，數出 5,654（高估 138%），裁得太多（實測，見 <u>Section 4.2</u>）。
> - **輸出上限要明確設，並且每次都檢查結束原因**：`ChatAnthropic` 沒設 `max_tokens` 時，會自動填入模型的最大輸出（`claude-opus-5-5` 為 128,000；不認得的模型名稱為 4,096，實測）。
> - **到門檻才 compact，用 LangChain 的 `SummarizationMiddleware`，但預設值不能直接用**（實測，見 <u>Section 6</u>）：
>     - 只設 `trigger` 時，預設的 approximate counter 把第 11 輪的 1,837 數成 628，一次都沒觸發，第 13 輪起超過 `num_ctx`。
>     - 預設 `keep` 保留 20 則，在 2,048 的 window 裡等於沒壓縮：第 11–15 輪每輪都 compact，request 仍有 1,835–1,890 tokens，前綴只共用 58–125，比每輪 trim 還差。
>     - 改成 `token_counter` 含 system、`keep=("messages", 7)` 後，只在第 11 輪 compact 一次（1,837 → 736），第 11→12 輪整段 736 tokens 都能重用。
>     - 每輪 trim 時，第 11–14 輪相鄰 request 只共用 58–62 tokens（<u>Section 3.5</u>）。對 TTFT 的影響沒有實測。

> [!info] 查證
> - 查證日期：2026-10-28（對話內容在這天重建，全篇數字重新實測；2026-10-26 的初版數字已全部取代）。
> - **實測**部分：Python 3.14.4，langchain 1.4.7、langchain-core 1.7.0、langgraph 1.2.18、langchain-ollama 1.1.0、langchain-anthropic 1.7.6、transformers 5.21.0、tokenizers 0.23.3、Jinja2 3.1.6。在 scratchpad 的拋棄式 venv 執行；腳本放在 [scripts/03-context-budget/](scripts/03-context-budget/)。所有 mermaid 用 `mermaid.parse()`（mermaid 11.4.1 + jsdom 25.0.1）驗證過。
> - **這次沒有跑模型**：環境裡沒有 Ollama server，也沒有 Claude API key。
>     - Token 數一律用 `Qwen/Qwen2.5-1.5B-Instruct` 的 tokenizer 和 chat template 計算。
>     - 沒有 tool 時，這樣算出的數字和 Ollama 回報的 `prompt_eval_count` 一致：[01-token-counting.md](01-token-counting.md) <u>Section 1.2</u> 的 A、B 兩個 request，server 在 2026-10-19 回報 48、44；用同一個 tokenizer 和 template 重算，也是 48、44。
>     - 所以本篇的 token 數可以當成 server 的數字看待，但這是**推論**。
> - 對話內容是預先寫好的，不是模型生成的。
>     - <u>Section 6</u> 的 agent 是真的 `create_agent` + `SummarizationMiddleware` + `InMemorySaver`，只有兩處換掉：chat model 換成「記錄 request、回放預寫答案」的 fake model；摘要用 `summarizer=` 參數回傳寫死的字串。觸發判斷、切點、state 改寫都是 langchain 1.4.7 的原始碼在跑。
> - 「模型會忘掉規則 / 答不出訂單編號」沒有用模型實測，標為**推論**。
> - LangChain 的行為（預設值、會不會 raise、欄位名稱）是讀安裝版本的原始碼並建立物件確認的，不需要連 server。
> - 已有筆記不重複：RAG 的 upstream / midstream / downstream 三層策略與 token 分配比例見 [01-context-window-management.md](../../rag/concept/advanced/rag_techniques/production-patterns/01-context-window-management.md)；LLM 上限 vs application 上限見 [04-context-window.md](../../rag/code/langchain/tokens-and-context/04-context-window.md)；LangGraph 的 `RemoveMessage` 與 summary node 見 [01-message-pruning.md](../../agent/05-memory/01-message-pruning.md)；tool output 的大小留給 `05-agent/01-tool-output.md`（尚未撰寫）。

---
## 0. 2,048 tokens 要分給誰？

### 0.1 例子：ACME 客服助理

全篇只用這一個例子：

- 模型：`qwen2.5:1.5b`，`num_ctx 2048`（故意設小，讓上限很快被碰到）
- 輸出上限：`num_predict 256`
- System prompt：`你是 ACME 客服助理。一律用繁體中文回答，回答結尾加上「—ACME 助理」。`
- 第 1 輪：使用者說「我叫陳小明，訂單編號 A-1024。」
- 第 2–14 輪：每輪附一段檢索來的政策文件（退貨、運費、保固、付款、發票…），再問一個問題
- 第 15 輪：問「請問我的訂單編號是多少？」

> 第 15 輪的答案只在第 1 輪出現過。這個問題就是用來測歷史有沒有被保留下來。

---
### 0.2 Context window 的組成

```mermaid
flowchart LR
    subgraph W["num_ctx 2,048"]
        direction LR
        subgraph IN["輸入預算 1,728（送出的 request）"]
            direction LR
            S["system（PINNED）<br>55"] -->|"接著"| H["歷史<br>最多 1,656<br>約 9 輪"]
            H -->|"接著"| Q["這輪問題<br>17"]
        end
        M["安全邊際<br>64"]
        O["輸出保留<br>num_predict 256"]
        IN --> M
        M --> O
    end
    classDef out fill:#e3f2fd,stroke:#1e88e5
    classDef hist fill:#fff8e1,stroke:#f9a825
    class O out
    class H hist
```

- 外框 2,048 分成三塊：輸入預算 1,728、安全邊際 64、輸出保留 256。
- 輸入預算裡，system 和這輪問題的大小是固定的；只有黃色的歷史是「剩下多少給多少」。
- 箭頭是 token 在 request 裡的順序：system 永遠在最前面，這輪問題在最後面。

同樣的組成，加上每一塊的來源：

```text
num_ctx 2,048
├─ 輸入預算 1,728 ──────────────────── 送出的 request
│   ├─ system（PINNED）         55    ← 固定，每輪都在最前面
│   ├─ 歷史                ≤ 1,656    ← 剩下的才給它；第 15 輪裁剪後實測 1,525（9 輪）
│   └─ 這輪問題                 17    ← 含 assistant 開頭標記
├─ 安全邊際                      64    ← 吸收計數誤差
└─ 輸出保留 num_predict         256    ← 這一輪的回答
```

<br/>

> **LLM 的 response 也佔 context window 嗎？**：會，而且分兩種身份：
>
> - **這一輪正在生成的 response 算 output**：每生成一個 token 就佔一格，用的是步驟 2 預留的 256。
> - **前幾輪的 response 算 input**：它變成 `AIMessage` 留在歷史裡，下一輪跟著一起送出，也照 input 計費。
>     - 步驟 6 的「每輪 174.5 tokens」指的是 **user + assistant 一對**。以第 2 輪為例：一對 195，user 訊息 132，所以 assistant 約 63（195 − 132，含 template token；見 <u>Section 1.3</u>）。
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
### 0.3 爲什麽需要 "安全邊際" ?

> 邊際是給「同一個 tokenizer、不同 template / 估計誤差」用的，不是給錯誤的 counter 用的。

輸入預算是送出前 **app 自己數** 的，真正佔掉多少 window，是 **server 數** 的。兩邊的數字不一定一樣：

- **Template 不同**：有 tool 時，HF chat template 算出 212，Ollama 實際用的 template 是 187，差 25（實測，[01-token-counting.md](01-token-counting.md) <u>Section 0.3</u>）。
    - 這一次是自己多估，偏安全；反過來少估時，邊際才派上用場（**推論**）。
- **計數 API 本身是估計值**：Claude 的 `count_tokens` 回傳的是估計值，實際送出時「可能有少量差異」，也可能包含系統自動加入的 token（引自官方文件，未實測，見 [01-token-counting.md](01-token-counting.md) <u>Section 2.3</u>）。

少估的話，被吃掉的是輸出那一塊。用 <u>Section 3.5</u> 的每輪 trim 比較有沒有邊際（實測，`PINNED` system）：

```text
                 沒有邊際（預算 1,792）   有邊際（預算 1,728）
第 12 輪送出           1,761                  1,574
留給輸出               287                    474
比 num_predict 多       31                    218
```

- 沒有邊際時，第 12 輪只比 1,792 少 31。
    - Server 實際數出來只要比 app 多 32 以上，留給輸出的就不到 256，答案可能在 `num_predict` 之前就被切斷（**推論**，沒有用 server 測）。
- 有邊際時，同一輪還有 218 的餘裕，25 這種大小的誤差吸收得了。

- **吸收不了用錯 counter**：`count_tokens_approximately` 把 2,380 數成 848，差了 1,532，64 遠遠不夠（<u>Section 4.2</u>）。
- **64 是本篇自己選的經驗值**，沒有官方建議。
    - 有 tool 時差距已經有 25，要再加大（<u>Section 4.2</u>）。
- **本例的代價是 0 輪**：第 15 輪用 1,792 或 1,728 裁剪，結果都是 9 輪、1,597 tokens（實測）。
    - 原因：一輪約 175 tokens，比 64 大得多；`trim_messages` 以整則訊息為單位，多出的 64 通常放不下一輪。

---
## 1. 為什麼 app 要自己控制

### 1.1 為什麼要注意

**Context window** 超過上限時，各層的反應不一樣：

- **Claude API**：輸入本身超過 context window，回 400 `prompt is too long`（[01-token-counting.md](01-token-counting.md) <u>Section 3.2</u>，引自官方文件，未實測）。
    - **400 `prompt is too long`**：來自 Messages API（`POST /v1/messages`），也就是真正要模型回答的那個 request。
        - Server 收到後先數輸入有多少 token，數字超過 context window 就直接拒絕，不會開始生成。
        - 這個檢查是 server 內部自己做的，不用你另外呼叫任何 API。
    - **`count_tokens` API**（`POST /v1/messages/count_tokens`）：只負責回答「這個 request 的輸入大約有幾個 token」。
        - 它不生成內容，也不需要給 `max_tokens`。
        - 回傳的是估計值，跟實際送出時的數字可能有少量差異。
- **Ollama**：不報錯，直接截掉前段。
    - `/api/generate` 實測過：7,752 tokens 只有最後 2,050 tokens 進到模型（[04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md) <u>Section 3.3</u>）。
    - `/api/chat`（傳 messages）超過時，會丟掉哪幾則訊息，這次沒有測（未實測）。
- **LangChain**：輸入超過和輸出被截斷，處理方式不一樣（讀 langchain-anthropic 1.7.6、langchain-ollama 1.1.0 的 `chat_models.py` 原始碼）。
    - **輸入超過**：
        - `ChatAnthropic` 會 raise：錯誤訊息含 `prompt is too long` 時，轉成 `AnthropicContextOverflowError`，它同時繼承 `anthropic.BadRequestError` 和 langchain-core 的 `ContextOverflowError`。
        - `ChatOllama` 不會：搜不到類似的處理；Ollama 本身也不報錯，prompt 前段直接被截掉（見上一條）。
    - **輸出被截斷**：兩邊都不 raise。
        - 停下來的是模型 / server，結束原因只放進 `response_metadata`（`done_reason` / `stop_reason`，見 <u>Section 5.2</u>）。
        - 所以被截斷的回應，會像正常回應一樣回傳。

> 模型只看單一 request 的上限，對話歷史卻會一直累積。控制長度是 app 的責任（[04-context-window.md](../../rag/code/langchain/tokens-and-context/04-context-window.md) 的「LLM vs Application」）。

---
### 1.2 圖解：每一輪都把全部歷史送出去

```mermaid
flowchart LR
    R2["第 2 輪<br>112 tokens"] -->|"每輪約 +175"| R7["第 7 輪<br>1,043 tokens"]
    R7 -->|"每輪約 +175"| R11["第 11 輪<br>1,714 tokens<br>離輸入預算 1,728 只差 14"]
    R11 -->|"+168"| R12["第 12 輪<br>1,882 tokens<br>超過 2,048 − 256 = 1,792"]
    R12 -->|"+172"| R13["第 13 輪<br>2,054 tokens<br>超過 num_ctx 2,048"]
    R13 -->|"+326（兩輪）"| R15["第 15 輪<br>2,380 tokens"]
    R15 -.->|"推論：前段被截掉"| L["system 規則<br>和 A-1024 一起消失"]
    classDef warn fill:#fff8e1,stroke:#f9a825
    classDef bad fill:#ffebee,stroke:#e53935
    class R11,R12 warn
    class R13,R15,L bad
```

- 第 12 輪起，`留給輸出的空間不到 256 tokens`，答案可能比平常更早被切斷（**推論**）。
- 第 15 輪的 request 比 `num_ctx` 多 332 tokens。最前面剛好是 system 和第 1 輪，也就是這一輪需要的答案（虛線部分是**推論**，依 `/api/generate` 的實測行為）。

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
pinned system only: 55
round 1 pair: 62
round 2..14 pairs: [195, 187, 184, 177, 188, 174, 170, 163, 164, 168, 172, 156, 170] avg 174.5
one user msg w/ doc (round 2): 132  doc text only: 104
FINAL_Q incl. generation prompt: 17

== E1b request size per round, naive (system + all past rounds + FINAL_Q)
num_ctx=2048 num_predict=256 -> input must stay <= 1792
round  2: past rounds= 1 msgs= 4 input_tokens=  112
round  3: past rounds= 2 msgs= 6 input_tokens=  307
round  4: past rounds= 3 msgs= 8 input_tokens=  494
round  5: past rounds= 4 msgs=10 input_tokens=  678
round  6: past rounds= 5 msgs=12 input_tokens=  855
round  7: past rounds= 6 msgs=14 input_tokens= 1043
round  8: past rounds= 7 msgs=16 input_tokens= 1217
round  9: past rounds= 8 msgs=18 input_tokens= 1387
round 10: past rounds= 9 msgs=20 input_tokens= 1550
round 11: past rounds=10 msgs=22 input_tokens= 1714
round 12: past rounds=11 msgs=24 input_tokens= 1882 OVER input budget
round 13: past rounds=12 msgs=26 input_tokens= 2054 OVER num_ctx
round 14: past rounds=13 msgs=28 input_tokens= 2210 OVER num_ctx
round 15: past rounds=14 msgs=30 input_tokens= 2380 OVER num_ctx
```

- `round N` 是第 N 輪的 request，內容是 system、前 N−1 輪，再加 `FINAL_Q`。
- 一輪（使用者 + 助理）約 175 tokens。其中使用者訊息 132 tokens，文件本身佔 104。
    - 歷史長得快，主要是**每輪附的文件**一起留在歷史裡。
- `OVER input budget` 這個旗標是拿 1,792 比的，還沒扣邊際；扣掉邊際後的 1,728，第 11 輪（1,714）還在預算內，第一個超過的同樣是第 12 輪。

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
    "歷史 9 輪" : 1525
    "輸出保留 num_predict" : 256
    "未用到" : 131
    "安全邊際" : 64
    "system（含釘住的客戶資料）" : 55
    "這輪問題" : 17
```

- 輸入實際是 1,597 tokens（55 + 1,525 + 17），比預算 1,728 少 131。
    - 原因：`trim_messages` 以「整則訊息」為單位，再多放一輪（約 175）就會超過。
- 歷史佔了輸入的 95%。要省 token，先從歷史和它帶著的文件下手。

---
### 2.3 每個區塊的上限

| 區塊 | 本例大小（實測） | 上限怎麼定 | 超過時 |
| :-- | --: | :-- | :-- |
| 輸出 | 256 | `num_predict` / `max_tokens` 明確設定 | 截斷，要檢查結束原因（<u>Section 5</u>） |
| System prompt | 55 | 固定；每加一條規則都要算 | 精簡規則，或改用 tool / 檢索 |
| Tool 定義 | 本例沒有 | 一個小 tool +143（[01-token-counting.md](01-token-counting.md) <u>Section 0.2</u>） | 只掛這次需要的 tool |
| 這輪的檢索文件 | 104 | top-k × chunk 大小（[01-context-window-management.md](../../rag/concept/advanced/rag_techniques/production-patterns/01-context-window-management.md) <u>Section 3.1</u>） | rerank 縮到 top-K |
| 這輪的問題 | 17 | 通常很小，但要防使用者貼長文 | 截斷或拒收 |
| 歷史 | 剩下的（本例 1,525） | 預算減掉以上全部 | 裁剪或壓縮（<u>Section 3</u>、<u>Section 6</u>） |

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
### 3.2 實測：`trim_messages` 怎麼用

裁的是第 15 輪、還沒裁剪過的 request。

完整的 demo（[scripts/03-context-budget/trim_demo.py](scripts/03-context-budget/trim_demo.py)，對話內容從同資料夾的 `acme.py` 匯入）：

```python
from langchain_core.messages import (AIMessage, HumanMessage, SystemMessage,
                                     convert_to_openai_messages, trim_messages)
from transformers import AutoTokenizer

from acme import ROUNDS  # 第 1–14 輪預寫好的 (user, assistant) 對話

# ① 預算：window − 輸出 − 邊際
NUM_CTX, NUM_PREDICT, MARGIN = 2048, 256, 64
INPUT_BUDGET = NUM_CTX - NUM_PREDICT - MARGIN  # 1728

SYSTEM = "你是 ACME 客服助理。一律用繁體中文回答，回答結尾加上「—ACME 助理」。"
FINAL_Q = "請問我的訂單編號是多少？"

# ② token_counter：用模型自己的 tokenizer + chat template 數
tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")


def qwen_count(messages):
    # add_generation_prompt=True：連 assistant 開頭標記一起算，等於實際送出的 request
    ids = tok.apply_chat_template(convert_to_openai_messages(messages),
                                  add_generation_prompt=True, tokenize=True)
    return len(ids["input_ids"] if hasattr(ids, "keys") else ids)


# ③ 第 15 輪、還沒裁剪的 request：system + 第 1–14 輪 + 這輪問題
req = [SystemMessage(SYSTEM)]
for user, assistant in ROUNDS:
    req += [HumanMessage(user), AIMessage(assistant)]
req.append(HumanMessage(FINAL_Q))
print(f"INPUT_BUDGET = {NUM_CTX} - {NUM_PREDICT} - {MARGIN} = {INPUT_BUDGET}")
print(f"before trim: {len(req)} msgs, {qwen_count(req)} tokens")


# ④ 裁剪：保留 system，從最新往回放，歷史從使用者訊息開始
trimmed = trim_messages(
    req,
    max_tokens=INPUT_BUDGET,
    token_counter=qwen_count,
    strategy="last",
    include_system=True,
    start_on="human",
)

# 看四件事：大小、system 還在不在、歷史從誰開始、第 1 輪還在不在
first = trimmed[1]
print(f"after trim : {len(trimmed)} msgs, {qwen_count(trimmed)} tokens")
print(f"system kept: {isinstance(trimmed[0], SystemMessage)}")
print(f"first history: {first.type} | {first.content[:20]!r}")
print(f"A-1024 in history: {any('A-1024' in m.content for m in trimmed[1:])}")
```

輸出（實測）：

```text
INPUT_BUDGET = 2048 - 256 - 64 = 1728
before trim: 30 msgs, 2380 tokens
after trim : 20 msgs, 1575 tokens
system kept: True
first history: human | '[參考文件：發票政策]\nACME 一律開'
A-1024 in history: False
```

程式的四步：
- **① 預算**：`max_tokens` 傳的是輸入預算 1,728，不是 `num_ctx` 2,048。
- **② `token_counter`**：`trim_messages` 會對「候選的訊息子集」反覆呼叫它，所以它要能吃一個 message list、回傳整數。
    - 實測呼叫了 7 次，傳入的則數依序是 1、29、15、22、18、20、21（看起來是 binary search 找能放進預算的最多則數，**推論**，依呼叫順序）。
    - 這裡數的是套完 chat template 的大小，和 server 看到的一致（<u>Section 4</u>）。
- **③ request**：30 則 = system 1 則 + 第 1–14 輪各一對（28 則）+ 這輪問題 1 則。
    - 要從 2,380 裁到 1,728 以內，至少要丟掉 652 tokens。
- **④ 裁剪**：`trim_messages` 回傳新的 list，不會改動 `req` 本身；要送出的是回傳值（實測）。

參數說明：
- `max_tokens=INPUT_BUDGET`：裁完的總大小不能超過 1,728。
- `token_counter=qwen_count`：用什麼數 token，影響很大，見 <u>Section 4</u>。
- `strategy="last"`：從最新的訊息往回保留。
- `include_system=True`：第一則如果是 `SystemMessage`，一定保留，不計入被裁的範圍。
    - 預設是 `False`：system 會被當成最舊的一則，最先被裁掉。
- `start_on="human"`：裁完後，歷史要從使用者訊息開始，開頭多出來的 AI 訊息丟掉。

結果：
- 留下 20 則 = system 1 則 + 最近 9 輪（18 則）+ 這輪問題 1 則。
    - 9 輪和 <u>Section 0.2</u> 估的「約 9 輪」一致。
- `system kept: True`：自訂的 ACME 規則還在。
- 歷史從使用者訊息「[參考文件：發票政策]…」開始，每一則 AI 回答前面都有它對應的問題。
- 1,575 tokens，比預算少 153，但再往前多放一輪（付款政策，約 177）就會超過。
- `A-1024 in history: False`：第 1 輪被裁掉了，這是 <u>Section 3.4</u> 要處理的問題。

> 三個條件都滿足：在預算內、system 還在、歷史從問題開始。

---
### 3.3 三種寫法對照

| 寫法 | 留下 | Tokens | 自訂 system | 歷史第一則 | 問題 |
| :-- | --: | --: | :-- | :-- | :-- |
| A：`include_system=True` + `start_on="human"` | 20 則 | 1,575 | 保留 | human（發票政策） | 沒有 |
| B：漏掉 `include_system` | 19 則 | 1,563 | **被裁掉**，template 補上 Qwen 預設 | human（發票政策） | 規則靜默消失 |
| C：漏掉 `start_on` | 21 則 | 1,617 | 保留 | **ai**（關於付款） | 回答沒有對應的問題 |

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
    - 裁完是 20 則、1,597 tokens，仍然留 9 輪（<u>Section 2.2</u> 的圓餅圖就是這個結果）。
- 能不能答對第 15 輪，這次沒有用模型實測（**推論**：答案在 context 裡，至少有機會答對；不在的話一定答不出來）。
- 事實怎麼抽：
    - 用 `with_structured_output` 抽成 schema：[04-schema-structured-output.md](../../agent/05-memory/04-schema-structured-output.md)
    - 在 LangGraph 裡用 summary node 定期摘要：[01-message-pruning.md](../../agent/05-memory/01-message-pruning.md)

---
### 3.5 每輪 trim 的代價：前綴每輪都斷

每一輪送出前都用 `trim_messages`（寫法 A）裁到預算內，就是「每輪 trim」，也叫滑動視窗。它有一個看不到的代價：request 的開頭一直在變。

> Prefix cache 是嚴格的前綴比對，開頭一變 -> 後面全部要重算：

- 開頭多一個字元，Ollama 的 TTFT 就從 0.27 秒回到 48 秒（[02-latency.md](02-latency.md) <u>Section 3.3</u>，7,783 tokens 實測）。
- Claude 的 prompt caching 也是前綴比對（[0_prompt-cache-invalidation.md](../../../claude-code/2_context-and-cost/0_prompt-cache-invalidation.md)）。

**輸入預算 `INPUT_BUDGET` 1,728**

```mermaid
flowchart LR
    S10["第 10 輪<br>1,681 tokens<br>還不用 trim"] -->|"共用 58<br>開始 trim"| S11["第 11 輪<br>1,837 → 1,580 tokens"]
    S11 -->|"共用 62<br>又 trim 一次"| S12["第 12 輪<br>2,018 → 1,574 tokens"]
    classDef bad fill:#ffebee,stroke:#e53935
    class S11,S12 bad
```

- 「共用」是 shared prefix：把相鄰兩輪的 request 套 Qwen template 轉成 token id，從第一個 token 開始往後比，有幾個完全相同（實測；system 是 <u>Section 3.4</u> 的 `PINNED`）。
- 第 11–14 輪每一輪都斷，能重用的只有開頭 58–62 個 token。

```text
round 10: before= 1681 sent= 1681 trimmed=False shared_with_prev=1523
round 11: before= 1837 sent= 1580 trimmed=True shared_with_prev=58
round 12: before= 2018 sent= 1574 trimmed=True shared_with_prev=62
round 13: before= 2173 sent= 1545 trimmed=True shared_with_prev=62
round 14: before= 2335 sent= 1530 trimmed=True shared_with_prev=62
round 15: before= 2402 sent= 1597 trimmed=True shared_with_prev=1530
```

- 第 15 輪是例外：問題只有 17 tokens，裁剪的起點沒有往後移，所以第 14 輪整段 1,530 都共用（實測）。
    - 前綴斷不斷，看的是「裁剪起點有沒有移動」；每輪都附一份文件時，起點幾乎每輪都會移動。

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
> 每輪 trim 能重用的只有 system；其餘約 1,500 tokens 每一輪都要重新 prefill。到門檻才 compact 的做法見 <u>Section 6</u>。

<br/>

> [!warning] 易變的內容不要放在前綴
> 把時間戳、request ID、「目前還剩 N tokens」這類每輪都會變的內容放進 system prompt，等於每輪都從第一個 token 開始斷，連這 55 個 token 也保不住（**推論**，依 [02-latency.md](02-latency.md) <u>Section 3.3</u> 第 ④ 筆）。

---
### 3.6 Trim 和 compact 有什麼不同

Compact 是另一種縮短歷史的做法：叫 LLM 把舊的部分寫成一段摘要，用摘要取代原文，最近幾輪保留原文。

| | Trim（`trim_messages`） | Compact（`SummarizationMiddleware`） |
| :-- | :-- | :-- |
| 怎麼做 | 丟掉最舊的整則訊息（<u>Section 3.5</u>） | LLM 把舊歷史寫成摘要，取代原文（<u>Section 6.2</u>） |
| 被丟掉的資訊 | 完全消失 | 留下摘要，細節可能漏掉 |
| 成本 | 只數 token，不呼叫模型 | 多一次 LLM 呼叫：本例的摘要 prompt 有 1,731 tokens（<u>Section 6.6</u>） |
| 通常什麼時候做 | 每一輪，滑動視窗 | 累積到門檻才做一次 |
| 對 prefix cache | 超過預算後，裁剪起點一移動前綴就斷 | 只在壓縮那一輪變，之後前綴又穩定增長 |

- 前綴差多少：每輪 trim 從第 11 輪起大多只共用 58–62 tokens（<u>Section 3.5</u>）；設定正確的 `SummarizationMiddleware` 只在第 11 輪斷一次（<u>Section 6.4</u>）。
    - 這個比較同時改了「怎麼縮」和「什麼時候縮」兩個變數。前綴穩不穩，主要看是不是每輪都改開頭，不一定是因為用了 compact（**推論**；「到門檻才 trim」沒有測）。
    - 反例：`SummarizationMiddleware` 用預設的 `keep` 時，每一輪都 compact，前綴一樣每輪斷（<u>Section 6.3</u>）。
- **兩種都會丟資訊**：第 1 輪的 `A-1024` 被 trim 掉就沒了；摘要沒寫到的話，compact 也一樣會丟。
    - 一定要留的事實，照 <u>Section 3.4</u> 另外釘進 system 或結構化 state，不要只靠歷史。
- 兩者可以一起用：平常往後加，到門檻時 compact；compact 後仍超過預算時，再用 trim 兜底（**推論**，沒有實測組合後的行為）。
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
    T -->|"沒有"| H["自己套 HF chat template<br>qwen_count：2,380 = server"]
    T -->|"有"| H2["HF template 會差<br>例：212 vs 187<br>加大安全邊際"]
    Q -->|"Claude"| C["count_tokens API<br>或 ChatAnthropic 當 counter<br>每次都是一次 API 呼叫"]
    Q -.->|"⚠️ 直接傳 ChatOllama 物件"| G["GPT-2 tokenizer<br>5,654，高估 138%"]
    Q -.->|"⚠️ token_counter='approximate'"| A["848，低估 64%<br>裁完仍超過 num_ctx"]
    classDef bad fill:#ffebee,stroke:#e53935
    classDef good fill:#e8f5e9,stroke:#43a047
    class G,A bad
    class H good
```

- 兩條虛線是本篇實測到的錯誤選法，`trim_messages` 都不會報錯。
    - 848、5,654 是兩個 counter 對 <u>Section 3.2</u> 那個 `req`（實際 2,380 tokens）數出來的值（實測）。
    - 「裁完仍超過」的原因：848 小於預算 1,728，`trim_messages` 判斷完全不用裁，30 則全部送出，實際 2,380 大於 `num_ctx` 2,048。
- 有 tool 時，自己數一定會有誤差，只能靠安全邊際吸收，或改用 server 端計數。
- `SummarizationMiddleware` 的預設 counter 也是 approximate，同樣的問題會讓它不觸發（<u>Section 6.3</u>）。

---
### 4.3 什麼時候會用到 `token_counter`？

`token_counter` 只用在 **送出之前**：
- 那時 server 還沒看到 request，app 只能自己數。
- 送出之後，server 回報的 `usage_metadata["input_tokens"]` 才是準的，不用再數。

以第 11 輪為例（`SummarizationMiddleware`，<u>Section 6.4</u> 的設定）：

```mermaid
flowchart TD
    subgraph BEFORE["送出前：用 token_counter 數"]
        S["第 11 輪 before_model<br>state 21 則"] -->|"① token_counter 數 21 則"| T{"1,837 大於等於<br>trigger 1,728？"}
        T -->|"是"| P["② token_counter 數要摘要的 14 則<br>小於 4,000，不用裁"]
        P --> SUM["寫摘要（第 1–7 輪）<br>state 換成摘要 + 7 則"]
        T -->|"否：例如第 10 輪"| SEND
        SUM --> SEND["③ 送出第 11 輪 request<br>736 tokens"]
    end
    subgraph AFTER["送出後：看 server 的數字"]
        U["④ usage_metadata input_tokens<br>不再呼叫 token_counter"]
    end
    SEND ==>|"Ollama 回答"| U
    U -.->|"和 ① 自己數的比，對不上就查 counter"| T
    classDef counter fill:#fff8e1,stroke:#f9a825
    classDef server fill:#e8f5e9,stroke:#43a047
    class T,P counter
    class U server
```

- ①② 是 `token_counter` 被呼叫的地方，都在 ③ 送出之前。
- ④ 送出之後，拿 server 回報的數字和 ① 自己數的比；對不上，代表 counter 或 template 有問題（<u>Section 7</u>）。
- 圖中的 1,837、736 是實測；「寫摘要」在本例是寫死的字串，沒有真的呼叫模型。

每一輪會呼叫幾次（實測，用一個會記錄呼叫次數的 counter 包起來數）：

```text
== trim_messages per round (PINNED, budget 1728)
round 1: counter calls=2
round 10: counter calls=2
round 11: counter calls=7
round 12: counter calls=6
round 15: counter calls=7
== SummarizationMiddleware keep=('messages',7)
round 1: counter calls=1 sizes=[1]
round 10: counter calls=1 sizes=[19]
round 11: counter calls=2 sizes=[21, 14]
round 12: counter calls=1 sizes=[10]
round 15: counter calls=1 sizes=[16]
```

- **`trim_messages`**：每輪送出前都會呼叫。
    - 不用裁的輪（第 1、10 輪）呼叫 2 次；要裁的輪（第 11、12、15 輪）呼叫 6–7 次，因為要反覆試不同的訊息子集（<u>Section 3.2</u>）。
- **`SummarizationMiddleware`**：每輪只在 `before_model` 呼叫 1 次，用來判斷要不要觸發。
    - 觸發的那一輪多 1 次（第 11 輪的 14 則），是送去摘要前的裁剪。

> 呼叫次數在 counter 便宜時無所謂；counter 是一次 API 呼叫時就要算進成本。

- **Counter 是 API 時**：用 `ChatAnthropic` 當 counter，每次呼叫都是一次 `count_tokens` 請求（<u>Section 4.2</u>）。
    - 照上面的次數，每輪 trim 在要裁的輪會打 6–7 次 API；改成 middleware 只在門檻檢查打 1 次（**推論**，用的是 Qwen counter 的呼叫次數，沒有用 Claude 實測）。
    - `count_tokens` 有獨立的 RPM 限制（[01-token-counting.md](01-token-counting.md) TL;DR，引自官方文件，未實測）。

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
## 6. Good practice 5：到門檻才 compact（`SummarizationMiddleware`）

### 6.1 為什麼要注意

每輪 trim 讓 request 的開頭一直在變，第 11–14 輪只能重用 58–62 個 token（<u>Section 3.5</u>）。

Compact 換一種做法：

- 平常只往後加，不動開頭。
- Request 到了門檻，才把較舊的歷史換成一段摘要，之後繼續往後加。

---
這個做法不用自己寫。LangChain v1 的 agent（`create_agent`）內建 `SummarizationMiddleware`，每次呼叫模型前（`before_model`）做四件事（讀 langchain 1.4.7 原始碼）：

1. 用 `token_counter` 數 state 裡的 messages，達到 `trigger` 就觸發；沒達到就直接呼叫模型，2–4 都不做。

觸發後才做：

2. 切點 = 則數 − `keep`；切點之前的訊息拿去摘要。
3. 呼叫摘要模型（預設 prompt 是 `DEFAULT_SUMMARY_PROMPT`），得到一段摘要。
4. 用 `RemoveMessage(id=REMOVE_ALL_MESSAGES)` 清空 state，換成「摘要 + 切點之後的訊息」。

<br/>

> **切點 = 縂則數 − `keep` 是什麼意思？**
>
>- **以「則」（message）為單位**
>- 切點是一個 index，`messages[:切點]` 拿去摘要，`messages[切點:]` 保留原文。
>
> 第 11 輪，state 21 則（不含 system），`keep=("messages", 7)`：
>
> ```text
> index:  0   1  ...  12  13 | 14  15  16  17  18  19  20
>         H1  A1 ...  H7  A7 | H8  A8  H9  A9  H10 A10 H11
>         └─ 第 1–7 輪：摘要 ─┘ └─ 第 8–10 輪 + 第 11 輪問題：保留 ─┘
>                            ↑ 切點 = 21 − (3*2+1) = 14
> ```
>
> - 則數不超過 `keep` 時，切點是 0，不摘要。
> - 只看則數、不看角色：`keep` 是偶數時會切在一輪中間（<u>Section 6.5</u>）。
> - `keep=("tokens", N)` 不用這條公式，改用 binary search 找切點。

<br/>

> **State 裡的 messages 不含 system**：`create_agent(system_prompt=...)` 的 system 不存在 state 裡，是呼叫模型時才加在最前面（讀 `langchain/agents/factory.py` 原始碼）。
>
> - 所以 middleware 的 `token_counter` 數到的，比實際送出的 request 少了 system 這一段。
> - 本例的 system 是 55 tokens；system 很長（或有 tool 定義）時，差距會更大。<u>Section 6.4</u> 的 `with_system` 就是把它補回來。

---
### 6.2 圖解：第 11 輪觸發時，state 怎麼被改寫

用 <u>Section 6.4</u> 的建議設定（`trigger=("tokens", 1728)`、`keep=("messages", 7)`）：

```mermaid
flowchart TD
    S["第 11 輪 before_model<br>state 21 則：第 1–10 輪 + 第 11 輪問題<br>連 system 共 1,837 tokens"] -->|"大於等於 trigger 1,728"| C["切點 = 21 − 7 = 14"]
    C -->|"前 14 則：第 1–7 輪"| M["摘要模型<br>prompt 1,731 tokens"]
    C -->|"後 7 則：第 8–10 輪 + 第 11 輪問題"| K["保留原文"]
    M --> N["新 state 8 則<br>摘要 HumanMessage + 7 則原文"]
    K --> N
    N -->|"加上 system 送出"| R["第 11 輪 request<br>736 tokens"]
    classDef good fill:#e8f5e9,stroke:#43a047
    class R good
```

- 摘要存成 state 裡的第一則訊息，沒有另外的欄位（實測，讀最終 state）：

    ```text
    type              : HumanMessage
    content           : "Here is a summary of the conversation to date:\n\n" + 摘要內容
    additional_kwargs : {'lc_source': 'summarization'}
    ```

    - **`HumanMessage`**：對模型來說，它就是一則普通的使用者訊息。
    - **開頭那句英文是固定的**：寫死在原始碼，後面才接真正的摘要內容。
    - **`lc_source`**：用來認出「這則是摘要」，和一般的使用者訊息區分。
    - **大小**：本例的摘要內容是寫死的字串，整則 66 tokens。
- 「prompt 1,731 tokens」是摘要那一次 LLM 呼叫的 input，見 <u>Section 6.6</u>。

---
### 6.3 實測：只設 `trigger`，其他用預設

最直覺的寫法是只給 `trigger`：

```python
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langgraph.checkpoint.memory import InMemorySaver

mw = SummarizationMiddleware(model=local, trigger=("tokens", INPUT_BUDGET))
agent = create_agent(model=local, system_prompt=PINNED, middleware=[mw],
                     checkpointer=InMemorySaver())
for r in range(1, 16):
    agent.invoke({"messages": [question_of(r)]}, {"configurable": {"thread_id": "acme"}})
```

- 這時 `token_counter` 是 `count_tokens_approximately`，`keep` 是 `("messages", 20)`（原始碼預設值）。
- 「實際 request」是 fake model 收到的 messages（含 system）套 Qwen template 的 token 數。

以下第 10–15 輪，四種設定各送出多少 tokens（C = 這一輪 compact 了）：

| 輪 | ① 全用預設 | ② 預設 + 回報 usage | ③ counter 含 system，`keep` 20 則 | ④ 建議設定（<u>Section 6.4</u>） |
| --: | --: | --: | --: | --: |
| 10 | 1,681 | 1,681 | 1,681 | 1,681 |
| 11 | 1,837 | 1,837 | 1,881 C | 736 C |
| 12 | 2,018 | 1,890 C | 1,890 C | 917 |
| 13 | **2,173** | 1,844 C | 1,844 C | 1,072 |
| 14 | **2,335** | 1,835 C | 1,835 C | 1,234 |
| 15 | **2,402** | 1,705 C | 1,705 C | 1,301 |

- 粗體是超過 `num_ctx` 2,048 的 request。
- ②、③ 的第 11–14 輪都還超過輸入預算 1,728。

---
**問題 1：預設的 approximate counter，一次都沒觸發（①）**

- Middleware 在第 11–15 輪數到的 state 大小（實測）：

    ```text
    round 11: approx(state)=628 real request=1837
    round 12: approx(state)=688 real request=2018
    round 15: approx(state)=833 real request=2402
    ```

- 628 遠低於 1,728，所以 `compactions at rounds: []`，第 13 輪起超過 `num_ctx`。
    - 和 <u>Section 4.2</u> 的 approximate 是同一個低估，只是這次發生在 middleware 裡。

> 只設 `trigger` 不夠，`token_counter` 也要換。

---
**問題 2：回報的 usage 晚一輪（②）**

- 原始碼裡還有第二條觸發路徑：看最後一則 `AIMessage` 的 `usage_metadata["total_tokens"]`，達到門檻也觸發。
    - 條件是這則訊息的 `response_metadata["model_provider"]` 和 model 的 `ls_provider` 一致；`ChatOllama` 兩邊都是 `"ollama"`（讀 langchain-ollama 原始碼）。
- 真的 `ChatOllama` 會回報 usage，所以 ② 讓 fake model 也回報：`input_tokens` 用 Qwen template 數 request，`output_tokens` 用回答的 token 數（模擬，不是 server 回報的值）。
- 結果第 12 輪才觸發，晚了一輪：
    - 第 11 輪 before_model 時，最後一則 AI 是第 10 輪的回答，它的 `total_tokens` 是第 10 輪的大小，還沒到 1,728。
    - 所以第 11 輪的 1,837 已經照樣送出去了。

> 回報的數字是「上一輪」的，只能當備援，不能取代送出前的計數。

---
**問題 3：預設 `keep` 20 則，壓了等於沒壓（②、③）**

- ③ 把 counter 換成含 system 的 Qwen 計數，第 11 輪準時觸發，但：
    - 第 11 輪：state 21 則 − 保留 20 則 = 只摘要 1 則（第 1 輪的使用者訊息），送出 1,881，比 compact 前的 1,837 還多 44（多了 66 tokens 的摘要）。
    - 第 12–15 輪：每輪都還在門檻以上，每輪都再 compact 一次，每次只摘要 3 則。
- 前綴每一輪都斷（③ 的 `shared_with_prev`，實測）：

    ```text
    round 11: sent= 1881 shared_with_prev=   58 COMPACT(summarized 1 msgs) OVER budget
    round 12: sent= 1890 shared_with_prev=  124 COMPACT(summarized 3 msgs) OVER budget
    round 13: sent= 1844 shared_with_prev=  125 COMPACT(summarized 3 msgs) OVER budget
    ```

    - 每輪的摘要都是同一個寫死的字串，所以多共用了摘要那幾十個 token（124–125）；真的 LLM 每次寫出的摘要不同，應該只剩 system 那一段（**推論**）。
- 20 則在本例大約是 10 輪、1,700 tokens，幾乎就是整個預算。

> `keep` 的預設值是為大 window 設計的；`keep` 留下的量必須明顯小於 `trigger`，否則每輪都 compact，比每輪 trim 還糟（多一次 LLM 呼叫、前綴一樣斷）。

---
### 6.4 怎麼設定

```python
def with_system(messages):
    # 把 system 和 generation prompt 一起算進去，數字才等於實際送出的 request
    return qwen_count([SystemMessage(PINNED), *messages], add_generation_prompt=True)

mw = SummarizationMiddleware(
    model=local,
    trigger=("tokens", INPUT_BUDGET),   # 1,728
    keep=("messages", 7),               # 最近 3 輪 + 這輪問題
    token_counter=with_system,
)
agent = create_agent(model=local, system_prompt=PINNED, middleware=[mw],
                     checkpointer=InMemorySaver())
```

參數說明：
- `trigger=("tokens", INPUT_BUDGET)`：數到 1,728 以上就觸發（原始碼是「大於等於」）。
    - 也可以寫 `("fraction", 0.8)`，但要 model 的 profile 有 `max_input_tokens`，否則建立時就 raise `ValueError`（讀原始碼）。
- `keep=("messages", 7)`：為什麼是 7 而不是 6，見 <u>Section 6.5</u>。
- `token_counter=with_system`：補上 state 裡沒有的 system（<u>Section 6.1</u>）。
- 本例另外傳了 `summarizer=fixed_summary`，讓摘要回傳寫死的字串，不呼叫模型；實際使用時不傳，就由 `model` 寫摘要。
- `summary_prompt`：寫摘要用的 prompt，不傳就用內建的 `DEFAULT_SUMMARY_PROMPT`（讀原始碼）。
    - 預設是英文、本身 523 tokens（<u>Section 6.6</u>），要求分成 `SESSION INTENT`、`SUMMARY`、`ARTIFACTS`、`NEXT STEPS` 四段；`ARTIFACTS` 要列改過的檔案路徑，看得出是為 coding / 工具型 agent 寫的。
    - 本例傳了 `summarizer=` 函式，`summary_prompt` 不會被使用，所以預設 prompt 沒有實際跑過。

ACME 這種客服情境，通常值得換掉預設 prompt（**推論**，沒有用模型實測）：

```python
mw = SummarizationMiddleware(
    ...,
    summary_prompt="用繁體中文摘要以下客服對話，務必保留客戶姓名、訂單編號與尚未處理的申請：\n{messages}",
)
```

- 一定要有 `{messages}`：原始碼用 `summary_prompt.format(messages=...)` 把要摘要的對話填進去。
- 預設 prompt 沒要求保留姓名、訂單編號；而且是英文，摘要很可能也寫成英文，和 system 的「一律用繁體中文」不一致。
- 換不掉的部分：摘要訊息開頭固定是英文的 `Here is a summary of the conversation to date:`，寫死在 `_build_new_messages`，沒有參數可改。
- 就算自訂了，`A-1024` 這種一定要留的事實，還是照 <u>Section 3.4</u> 釘進 system 比較保險。

結果（實測）：

```text
round 10: sent= 1681 msgs=20 shared_with_prev= 1523
round 11: sent=  736 msgs= 9 shared_with_prev=   58 COMPACT(summarized 14 msgs)
round 12: sent=  917 msgs=11 shared_with_prev=  736
round 13: sent= 1072 msgs=13 shared_with_prev=  917
round 14: sent= 1234 msgs=15 shared_with_prev= 1072
round 15: sent= 1301 msgs=17 shared_with_prev= 1234
compactions at rounds: [11]
```

**輸入預算 `INPUT_BUDGET` 1,728**

```mermaid
flowchart LR
    T10["第 10 輪<br>1,681 tokens"] -->|"共用 58<br>compact：第 1–7 輪換成摘要"| T11["第 11 輪<br>1,837 → 736 tokens"]
    T11 ==>|"共用 736<br>整段重用"| T12["第 12 輪<br>917 tokens"]
    classDef good fill:#e8f5e9,stroke:#43a047
    class T12 good
```

> **共用**: 相鄰兩輪的 request，從第一個 token 開始有多少完全一樣。這部分才能被 `prefix cache` 重用。

- **第 10→11 輪共用 58**：舊歷史換成摘要後，system 之後的第一則 user 訊息就變了，所以只共用 system（55）加 3 個 template token。

    ```text
    第 10 輪：[system 55] <|im_start|> user \n [第 1 輪：我叫陳小明…] ... [第 8 輪] [第 9 輪] [第 10 輪問題]
    第 11 輪：[system 55] <|im_start|> user \n [Here is a summary…]   [第 8 輪] [第 9 輪] [第 10 輪] [第 11 輪問題]
              └── 1–55 ─┘ └─── 56 ───┘ └57┘ 58 ↑ 第 59 個 token 開始不同
              └────────── 58，整段相同 ────────┘
    ```

- **第 11→12 輪共用 736**：第 11 輪的 request 就是 736 tokens，整段原封不動出現在第 12 輪開頭。

    ```text
    第 11 輪：[system] [摘要] [第 8–10 輪] [第 11 輪問題]
    第 12 輪：[system] [摘要] [第 8–10 輪] [第 11 輪問題] [第 11 輪回答] [第 12 輪問題]
              └──────────── 736，整段相同 ────────────┘
    ```

    - 只有新加的 917 − 736 = 181 個 token 要重算。

> 除了 compact 那一輪，每一輪都是「前一輪整段 + 新的一輪」。

---
### 6.5 `keep` 的則數要是奇數

`before_model` 執行時，state 最後一則是這一輪的問題，所以：

- State 的則數 = 2 × 已結束的輪數 + 1（第 11 輪是 2 × 10 + 1 = 21）。
- `keep` 是偶數時，切點會落在某一輪的中間，留下的第一則是 AI 回答。

三種 `keep` 在第 11 輪的結果（實測，`request roles` 是送出的訊息角色）：

**`keep=("messages", 6)`：切在第 8 輪中間**

```text
round 11: sent=  609 msgs= 8 COMPACT(summarized 15 msgs)
   request roles: ['system', 'human', 'ai', 'human', 'ai', 'human', 'ai', 'human']
```

- 摘要後面直接接第 8 輪的 AI 回答「關於點數：點數自取得日起 1 年內有效…」，它的問題（第 8 輪附了會員點數文件的使用者訊息）被摘要掉了。
- 和 <u>Section 3.2</u> 寫法 C 是同一個問題，但 middleware 沒有 `start_on` 參數可以修。

> 角色順序看起來正常（摘要本身是 human），但這則回答的問題只剩摘要裡的一句話，而且要看摘要有沒有寫到。

**`keep=("tokens", 600)`：結果和 6 則一樣**

- 一樣是 609 tokens、摘要 15 則、留下的第一則是 AI。
- Token 版的切點用 binary search 找，之後只會避免拆開 AI 和 `ToolMessage` 的配對（`_find_safe_cutoff_point`），不管 human / AI 的配對（讀原始碼）。

**`keep=("messages", 7)`：切在輪與輪之間（建議）**

```text
round 11: sent=  736 msgs= 9 COMPACT(summarized 14 msgs)
   request roles: ['system', 'human', 'human', 'ai', 'human', 'ai', 'human', 'ai', 'human']
```

- 第 8–10 輪完整保留，每則回答前面都有它的問題。
- 代價是連續兩則 human（摘要 + 第 8 輪問題）。
    - Qwen template 照樣渲染成兩段 `<|im_start|>user`，不會報錯（實測）。
    - 其他 provider 怎麼處理連續的 user 訊息，這次沒有測（未實測）。

> 用則數時，`keep` 設成 2k + 1，剛好保留最近 k 輪加這一輪的問題。

---
### 6.6 摘要那一次呼叫要多少 tokens

Compact 不是免費的：觸發那一輪，要先多呼叫一次模型寫摘要。

- 預設的 `DEFAULT_SUMMARY_PROMPT`（SESSION INTENT / SUMMARY / ARTIFACTS / NEXT STEPS 四段）本身就有 523 tokens。
- 第 11 輪要摘要第 1–7 輪（14 則），整個 prompt 套 Qwen template 是 1,731 tokens（實測）。
    - 用同一個 `qwen2.5:1.5b`、`num_ctx 2048` 寫摘要的話，留給摘要輸出的只剩 317（2,048 − 1,731；**推論**，沒有送出）。
- `trim_tokens_to_summarize` 是送去摘要前的裁剪上限，預設 4,000，比本例整個 window 還大，所以等於沒裁。

把它設成 1,000 會怎樣（實測）：

```text
M6 summarized msgs: 10 first: [參考文件：運費政策]
 | prompt tokens: 1463
```

- Prompt 從 1,731 降到 1,463。
- 但它內部是 `trim_messages(strategy="last")`，丟掉的是最舊的第 1–2 輪，也就是 `A-1024` 所在的那一輪。
    - 摘要模型根本看不到訂單編號，摘要也就不可能寫到它。

> 摘要呼叫本身也有 context 上限；壓縮它的輸入時，最先丟的又是最早的事實。`A-1024` 這類事實還是要照 <u>Section 3.4</u> 釘進 system。

- 原始碼另有 `summarizer=` 參數，可以改用另一個 window 較大的模型寫摘要（docstring 範例，未實測）。

---
### 6.7 限制與細節

> [!warning] State 裡的原文被永久換掉
> Compact 後，最終 state 裡已經找不到第 1 輪的原文（`round-1 text in state: False`，實測）。
> - 用 `InMemorySaver` 時，舊的 checkpoint 還留著原文：15 輪共 60 個 checkpoint，其中有的還有「我叫陳小明…」（`any checkpoint still holds round-1 text: True`，實測）。
> - 但 agent 下一輪只讀最新 state；要找回原文，得自己去翻 checkpoint history。

**多久 compact 一次**

- 建議設定下，15 輪內只在第 11 輪 compact 過一次；第 15 輪是 1,301，離 1,728 還有 427（實測）。
- 下一次大約在第 17–18 輪（**推論**）：
    - 第 12–14 輪每輪增加 181、155、162。
    - 427 ÷ 約 166 ≈ 2.6 輪。
- 第二次 compact 沒有測。照原始碼推論：那時 state 開頭的舊摘要會被當成一般訊息，和第 8 輪起的原文一起，再寫成一份新摘要。

> [!warning] 摘要的摘要
> 每 compact 一次，越早的對話就多被壓縮一次，細節越容易流失（**推論**）。早期出現、之後還會用到的事實，要另外釘進 system 或結構化 state。

**細節留下多少：沒有測**

- 本例的摘要是寫死的字串，量不出 LLM 寫的摘要保留了多少細節。
- 實際應用裡，這取決於 `summary_prompt` 和寫摘要的模型；摘要沒寫到的細節就沒了（<u>Section 3.6</u>「兩種都會丟資訊」）。

---
## 7. 判斷流程：每一輪送出前後要做什麼

```mermaid
flowchart TD
    B["組 request<br>PINNED system + 歷史 + 這輪問題"] --> C{"with_system 數到<br>大於等於 INPUT_BUDGET 1,728？"}
    C -->|"否：第 10 輪 1,681"| SEND["送出<br>num_predict 256"]
    C -->|"是：第 11 輪 1,837"| K["SummarizationMiddleware<br>最近 7 則以外換成摘要<br>第 11 輪變 736"]
    K --> SEND
    C -.->|"⚠️ 預設 approximate：1,837 被當成 628"| SEND
    SEND --> R{"結束原因？"}
    R -->|"stop / end_turn"| OK["回給使用者<br>記錄 input_tokens"]
    R -->|"length / max_tokens"| CUT["截斷：提示或續寫"]
    OK --> W{"input_tokens 大於預算 80%？"}
    W -->|"是：1,681 大於 1,382（1,728 × 80%）"| NEXT["下一輪很可能 compact"]
    W -->|"否"| DONE["下一輪照常"]
    classDef bad fill:#ffebee,stroke:#e53935
    class CUT bad
```

- 虛線是這張圖最容易出錯的地方：counter 用錯時，預算檢查一定會通過，request 照樣超過 `num_ctx`。
- 「送出前」用自己算的數字，「送出後」用 server 回報的 `input_tokens`。兩個數字對不上時，代表 counter 或 template 有問題。
- 「大於預算 80%」這一步不是必要的：80% 是本篇自選的值，middleware 送出前已經會檢查 `trigger`，這一步只是提早預告。
    - 套到本例會誤報：第 9 輪 1,523 就超過 1,382，但實際 compact 在第 11 輪。
    - 每輪約 +175，較準的門檻是「預算 − 一輪」≈ 1,553：第 9 輪不觸發、第 10 輪 1,681 觸發（**推論**，用實測數字代回去算）。

Checklist：

- [ ] `num_ctx`（或模型 context window）、`num_predict` / `max_tokens` 都明確設定，沒有交給預設值（<u>Section 2.4</u>）
- [ ] 輸入預算 = window − 輸出 − 邊際，歷史只拿剩下的（<u>Section 0.2</u>）
- [ ] `trim_messages` 設了 `include_system=True`、`start_on="human"`（<u>Section 3.3</u>）
- [ ] 關鍵事實已抽出來，釘在 system 或 state，不靠歷史保存（<u>Section 3.4</u>）
- [ ] `token_counter` 用的是模型自己的 tokenizer 和 template（<u>Section 4.2</u>）
- [ ] 每次回應都檢查結束原因，並記錄 `input_tokens`（<u>Section 5.2</u>）
- [ ] `SummarizationMiddleware` 的 `token_counter` 含 system，`keep` 明顯小於 `trigger` 且是 2k + 1 則（<u>Section 6.3</u>、<u>Section 6.5</u>）
- [ ] 易變的內容放在 request 最後，不要放進 system（<u>Section 3.5</u>）
