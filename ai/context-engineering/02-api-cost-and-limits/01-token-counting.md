---
title: Token Counting（送出前精確計數、context window 與 max_tokens 上限）
aliases: [count_tokens, token counting API, context window 上限, max_tokens, prompt is too long]
tags: [context-engineering, tokens, api, claude, ollama]
created: 2026-10-19
related:
  - "[[01-tokenization]]"
  - "[[02-usage-metadata]]"
  - "[[04-context-window]]"
  - "[[04-long-context-quality]]"
  - "[[02-latency]]"
---
# Token Counting

> [!summary] TL;DR
> - **要數的是整個 request，不是使用者打的字**。Chat template、預設 system prompt、tool 定義都佔 token。實測 `qwen2.5:1.5b`：使用者文字 19 tokens，server 實際計算 48；加一個 tool 定義變 187。
> - **只能用 server 那套規則數**：同一個含 tool 的 request，HF 的 chat template 算出 212、Ollama 實際用的 template 是 187，差 25 tokens（實測）。所以 Claude 的 `count_tokens` 吃的是和 Messages API 一樣的結構化 request（system、tools、messages），不是一段字串。
> - **Claude `POST /v1/messages/count_tokens`**：免費、有獨立的 RPM 限制（Start 5,000 / Build 10,000 / Scale 20,000）、結果是**估計值**、不走 prompt cache；server tools、MCP connector、用 `url` / `file` 來源的圖片與文件會回錯誤（引自官方文件，未實測）。
> - **兩種上限要分開處理**：輸入本身超過 context window → API 回 **400 `prompt is too long`**；輸入加上生成超過 → Claude 4.5 以後的模型會接受，生成到上限時 `stop_reason: "model_context_window_exceeded"`；碰到自己設的 `max_tokens` → `stop_reason: "max_tokens"`（引自官方文件，未實測）。
> - 對照本機 Ollama：輸出碰到 `num_predict` 時回 `done_reason: "length"`，答案停在句子中間（實測）；輸入超過 `num_ctx` 時**不報錯、直接截掉前段**（[04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md) Section 3）。

> [!info] 查證
> - 查證日期：2026-10-19。
> - **實測**部分：Ollama 0.32.4 + `qwen2.5:1.5b`（Q4_K_M），transformers 5.20.1 的 `Qwen/Qwen2.5-1.5B-Instruct` tokenizer 與 chat template，tiktoken 0.14.0；在 scratchpad 的拋棄式 venv 執行。
> - **Claude 的部分全部引自官方文件，未實測**（環境沒有 API key）：Token counting <https://platform.claude.com/docs/en/build-with-claude/token-counting>、Context windows <https://platform.claude.com/docs/en/build-with-claude/context-windows>，2026-10-19 讀取。模型上限表引自 Anthropic 官方 claude-api skill 的模型表（2026-10-06 快取）。
> - 已有筆記不重複：LangChain 的 `usage_metadata` 見 [02-usage-metadata.md](../../rag/code/langchain/tokens-and-context/02-usage-metadata.md)；context window 怎麼運作、LLM 上限 vs application 上限見 [04-context-window.md](../../rag/code/langchain/tokens-and-context/04-context-window.md)；token budget 程式見 [01-context-window-management.md](../../rag/concept/advanced/rag_techniques/production-patterns/01-context-window-management.md) Section 4。

---
## 0. Token counting 在數什麼

### 0.1 運費按整個包裹算，不只是內容物

把一次 request 想成**寄包裹**，運費按總重量算：

- **內容物**：使用者打的字
- **箱子**：chat template 的角色標記（`<|im_start|>user` … `<|im_end|>`）
- **說明書**：system prompt，沒給時有些模型會自動塞一份預設的
- **附件**：tool 定義（name、description、JSON schema）

> Context window 和帳單算的都是整個包裹，不是只算內容物。

---
### 0.2 一步一步看：19 tokens 怎麼變成 187

`qwen2.5:1.5b`，數字都是 server 回報的 `prompt_eval_count`（Section 1.3 實測）：

```text
步驟 1 使用者文字：上下文工程決定每次要把什麼放進 prompt。請用一句話解釋 KV cache。
       → 19 tokens
步驟 2 套 chat template，加上預設 system「You are Qwen, created by Alibaba Cloud. …」
       → 48 tokens
步驟 3 換成自訂 system「你是 context engineering 助教，回答要精簡。」
       → 44 tokens（自訂的比預設的短，總數反而變少）
步驟 4 加 1 個 tool 定義 search_notes
       → 187 tokens
```

- 使用者只寫了 19 tokens，模型實際看到 187。
- 一個小 tool 就 +143 tokens，掛 20 個 tool 可能吃掉幾千 tokens（**推論**）。

> 只數使用者文字，一定會低估。

---
### 0.3 誰的秤才準？

同一個步驟 4 的 request，三種秤法：

- 用別家 tokenizer（tiktoken `o200k_base`）只數文字：38，漏掉 template 和 tool
- 自己套 HF chat template：212，和 server 差 25（tool 的渲染方式不同）
- Server 自己數：187，基準

> 只信 server 的秤。Claude 的對應做法是 `count_tokens` API（Section 2）。

---
### 0.4 兩個上限：紙的總長度 vs 答案最多幾行

- **Context window**：題目 + 答案**合計**能寫多長，模型決定的
- **`max_tokens`**：你規定答案最多寫幾個 token，模型看不到這個數字
- 碰到 `max_tokens` 時答案會停在句子中間：Ollama `num_predict=20` 時停在「是一种用于提高应用程序性能」，`done_reason='length'`（Section 3.4 實測）

> 一定要檢查結束原因，不然會把截斷的答案當成完整答案。

---
## 1. 要數的是整個 request，不是文字 ✅

### 1.1 為什麼要注意

Context window 和帳單算的是**模型實際看到的 token**，包括你沒寫的部分：

- **Chat template**：每個 message 前後的角色標記（Qwen 是 `<|im_start|>user` … `<|im_end|>`）。
- **預設 system prompt**：有些模型的 template 在你沒給 system 時會自動塞一段。
- **Tool 定義**：每個 tool 的 name、description、JSON schema 都會被渲染進 prompt。

只數使用者文字，會系統性低估。Tool 越多、訊息越短，低估得越多。

---
### 1.2 圖解：同一個問題，三種 request

問題固定是「Context Engineering 決定每次要把什麼放進 prompt。請用一句話解釋 KV cache。」（Section 1.3 輸出 ①）：

```mermaid
flowchart LR
    T["使用者文字<br>19 tokens"]
    T -->|"+ 角色標記 + 預設 system<br>You are Qwen, created by…"| A["A：只有 user<br>server 算 48"]
    T -->|"+ 自訂 system 12 tokens<br>取代預設 system"| B["B：+ 自訂 system<br>server 算 44"]
    B -->|"+ 1 個 tool 定義<br>search_notes：+143"| C["C：+ 1 個 tool<br>server 算 187<br>HF template 算 212"]
    classDef warn fill:#fff8e1,stroke:#f9a825
    class C warn
```

- A 的 48 tokens 裡，使用者真正寫的只有 19 個，其餘 29 個是 `template` 和`預設 system`。
- B 多寫了一段 system，總數反而從 48 **降到** 44：`自訂 system` 取代了較長的`預設 system`。
- ⚠️ C 用兩種方法數差了 25 tokens：HF 的 Jinja template 和 Ollama 內建的 template 對 tool 的渲染方式不同。

---
### 1.3 實測

```python
import json, urllib.request
import tiktoken
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")
o200k = tiktoken.get_encoding("o200k_base")

SYS = "你是 context engineering 助教，回答要精簡。"
Q = "上下文工程決定每次要把什麼放進 prompt。請用一句話解釋 KV cache。"
TOOLS = [{"type": "function", "function": {
    "name": "search_notes",
    "description": "Search the user's markdown notes vault and return matching snippets.",
    "parameters": {"type": "object",
                   "properties": {"query": {"type": "string", "description": "Keywords to search for"},
                                  "top_k": {"type": "integer", "description": "How many snippets to return"}},
                   "required": ["query"]}}}]

def chat(messages, tools=None, num_predict=1):
    body = {"model": "qwen2.5:1.5b", "messages": messages, "stream": False,
            "options": {"temperature": 0, "seed": 0, "num_predict": num_predict, "num_ctx": 20480}}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))

ntext = lambda s: len(tok(s, add_special_tokens=False).input_ids)
for name, msgs, tools in cases:   # A / B / C as in Section 1.2
    text = sum(ntext(m["content"]) for m in msgs)                       # ① raw text
    text_o = sum(len(o200k.encode(m["content"])) for m in msgs)          # ② tiktoken estimate
    rendered = tok.apply_chat_template(msgs, tools=tools, add_generation_prompt=True, tokenize=False)
    n_tpl = ntext(rendered)                                              # ③ HF chat template
    server = chat(msgs, tools)["prompt_eval_count"]                      # ④ what the server counted
```

```text
== ① same request, four ways of counting
case                   text(qwen) text(o200k) template(HF)  server
A user only                    19          25           48      48
B + system                     31          38           44      44
C + system + 1 tool            31          38          212     187

== ② what the template adds for case A (HF chat template, rendered)
<|im_start|>system
You are Qwen, created by Alibaba Cloud. You are a helpful assistant.<|im_end|>
<|im_start|>user
上下文工程決定每次要把什麼放進 prompt。請用一句話解釋 KV cache。<|im_end|>
<|im_start|>assistant
```

| 計數方式 | A | B | C | 誤差來源 |
| :-- | --: | --: | --: | :-- |
| 只數文字（模型自己的 tokenizer） | 19 | 31 | 31 | 漏掉 template、預設 system、tool |
| 只數文字（tiktoken `o200k_base`） | 25 | 38 | 38 | 用錯 tokenizer，又漏掉上面全部 |
| 套 HF chat template | 48 | 44 | 212 | tool 的渲染方式和 server 不同 |
| **Server 回報的 `prompt_eval_count`** | **48** | **44** | **187** | 基準 |

---
### 1.4 怎麼讀

- **沒有 tool 時，自己套 template 可以精準算對**（A、B 都和 server 一致）；**有 tool 時就對不上**。
    - **推論**：越複雜的 request（tool、圖片、文件），越只能靠 server 端計數。Claude 的 `count_tokens` 正是收整個結構化 request（Section 2）。
- **一個小 tool 就 +143 tokens**（44 → 187）。
    - Agent 掛 20 個 tool，光 tool 定義就可能吃掉幾千 tokens，而且每次呼叫都要送（**推論**，依單一 tool 的實測量級）。
- **tiktoken 在這裡反而高估**（25 vs 19）：方向取決於兩個 tokenizer 對這段文字誰切得比較細，沒有固定規則。
    - 結論只有一個：不要用別家 tokenizer 估算（[01-tokenization.md](../01-fundamentals/01-tokenization.md) Section 2）。

---
## 2. Claude 的 token counting API ✅

> 本節引自官方文件，未實測。

---
### 2.1 怎麼呼叫

```python
import anthropic

client = anthropic.Anthropic()
response = client.messages.count_tokens(
    model="claude-opus-5-5",              # count under this model's tokenizer
    system="You are a scientist",
    messages=[{"role": "user", "content": "Hello, Claude"}],
)
print(response.json())                     # {"input_tokens": 14}
```

- Endpoint：`POST /v1/messages/count_tokens`，body 和 `POST /v1/messages` 一樣（`model`、`system`、`tools`、`messages`、`thinking`），但不必給 `max_tokens`。
- 回傳只有一個欄位 `input_tokens`。
    - 官方範例的數字：純文字 14、加一個 `get_weather` tool 403、加一張圖 1,028、加一份 PDF 2,188。
- CLI：`ant messages count-tokens --model claude-opus-5-5 --message '{role: user, content: "@./CLAUDE.md"}'`。

---
### 2.2 會算 / 不會算

| 輸入 | 能不能數 | 說明 |
| :-- | :-- | :-- |
| System prompt、messages、client tools | ✅ | |
| Advisor tool | ✅ | 只算 executor 的第一次 sampling |
| 圖片、PDF（base64） | ✅ | 和 Messages API 同樣的檔案規格 |
| 圖片、PDF（`url` 或 `file` 來源） | ❌ 回 `invalid_request_error` | 要`改成 base64 才能數` |
| Server tools（web search、web fetch、code execution、tool search） | ❌ 回 `invalid_request_error` | 實際用量看 Messages API 回應的 `usage` |
| MCP connector | ❌ 回 `invalid_request_error` | 同上 |
| 當前 assistant turn 的 thinking | ✅ 算進 input | |
| 前幾輪的 thinking block | 看模型 | 會保留前幾輪 thinking 的模型（Opus 4.5 以後、Sonnet 4.6 以後、Haiku 5.5 等）會算；會自動剝掉的舊模型不算 |

---
### 2.3 count_tokens 細節

- **是估計值**：實際送出時的 input tokens「可能有少量差異」。
    - 計數可能包含 Anthropic **為系統最佳化自動加入的 token**，`這些不收費`，帳單只算你的內容。
- **免費，但有 RPM 限制**，而且和 Messages API 的 rate limit **分開計算**：

  | Usage tier | Requests per minute |
  | :-- | --: |
  | Start | 5,000 |
  | Build | 10,000 |
  | Scale | 20,000 |

- **不走 prompt cache**：可以帶 `cache_control`，但只有真正建立 message 時才會快取，所以 `count_tokens` 回的是不分 cache 的總數。
- **Token 數綁定模型**：Claude Opus 4.7 以後的模型（含 Fable、Mythos 系列）用新 tokenizer，同樣文字約多 **30%** token。換模型時要用新模型的 `model` ID 重新數，不能沿用舊數字。

---
## 3. 上限：context window 與 `max_tokens` ✅

### 3.1 為什麼要注意

有兩個不同的上限，碰到時的結果也不同：

- **Context window**：輸入 + 這次生成的輸出（含 thinking）**合計**的上限，是模型決定的。
- **`max_tokens`**：你替這次回應設的輸出上限，模型本身看不到這個數字。

把兩者混為一談，就會把「被截斷」誤判成「模型答完了」，或反過來。

---
### 3.2 判斷流程：送出一個 request 會發生什麼

```mermaid
flowchart TD
    R["送出 request"] --> Q1{"輸入本身<br>超過 context window？"}
    Q1 -->|"是"| E["Claude：400 invalid_request_error<br>prompt is too long"]
    Q1 -->|"否"| G["開始生成"]
    G --> Q2{"先碰到哪個？"}
    Q2 -->|"模型自己結束"| S1["stop_reason: end_turn"]
    Q2 -->|"輸出達到 max_tokens"| S2["stop_reason: max_tokens<br>答案被截斷"]
    Q2 -->|"輸入 + 輸出達到 context window"| S3["stop_reason:<br>model_context_window_exceeded"]
    Q1 -.->|"⚠️ 本機 Ollama：輸入超過 num_ctx"| O["不報錯<br>直接截掉 prompt 前段"]
    classDef bad fill:#ffebee,stroke:#e53935
    class O,S2 bad
```

- Claude 對「輸入太長」是**明確報錯**；本機 Ollama 是**靜默截斷**（實測見 [04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md) Section 3）。
    - 後者更危險，因為程式看不出異常。
- `model_context_window_exceeded` 是 Claude 4.5 以後的行為：`輸入 + max_tokens` 超過 window 時 API 仍接受，生成真的撞到 window 才停。
    - 更早的模型在送出時就回 validation error（可用 beta header `model-context-window-exceeded-2025-08-26` 改成新行為）。
- Claude 部分引自官方文件，未實測。

---
### 3.3 目前的上限

| 模型 | Context window | 最大輸出（`max_tokens`） |
| :-- | --: | --: |
| Fable 5.1 / Fable 5、Opus 5.5 / 5 / 4.8 / 4.7 / 4.6、Sonnet 5.5 / 5 / 4.6、Haiku 5.5 | 1M | 128K |
| Haiku 4.5 | 200K | 64K |
| 其他較舊模型（含已 deprecated 的 Sonnet 4.5） | 200K | — |

- 1M 是這些模型的**預設值**，不需要 beta header，也沒有長 context 加價；例外是 Haiku 5.5，prompt 超過 100,000 tokens 時單價變高。
- 單一 request 最多 600 張圖或 PDF 頁（200K 模型是 100）。
    - 大量圖片時，可能先撞到 request 大小上限，而不是 token 上限。
- 上限會隨新模型改變。程式裡要即時查，就用 Models API：`client.models.retrieve(id)` 的 `max_input_tokens`（context window）與 `max_tokens`（輸出上限）。
- 以上引自官方文件，未實測。

---
### 3.4 實測：輸出碰到上限

Ollama 對應 `max_tokens` 的參數是 `num_predict`。同一個問題，上限 20 和 400：

```python
long_q = [{"role": "user", "content": "用大約 200 字解釋 KV cache 為什麼能加速生成。"}]
for n in [20, 400]:
    r = chat(long_q, num_predict=n)
    print(r["done_reason"], r["eval_count"], r["message"]["content"][-30:])
```

```text
num_predict= 20: done_reason='length' eval_count=20 tail='Key-Value Cache），是一种用于提高应用程序性能'
num_predict=400: done_reason='stop' eval_count=231 tail='据提前存储到内存中，显著提高了应用程序的运行效率和用户体验。'
```

- `length` 時正好停在第 20 個 token，句子沒講完；`stop` 時模型用了 231 個 token 自己結束。
- **一定要檢查結束原因**：只看文字，很容易把截斷的答案當成完整答案。對應 Claude 的 `stop_reason == "max_tokens"`。
- 這個 1.5B 模型把 KV cache 解釋成「應用程式的快取」，而且用簡體回答。答案品質不是這裡要測的重點，只看結束原因。

---
### 3.5 回應裡的 `usage`

| 欄位 | 意思 | 算進 context window？ |
| :-- | :-- | :-- |
| `input_tokens` | 沒有命中、也沒有寫入 cache 的輸入 | ✅ |
| `cache_creation_input_tokens` | 這次寫入 cache 的輸入 | ✅ |
| `cache_read_input_tokens` | 從 cache 讀出的輸入 | ✅ |
| `output_tokens` | 輸出，含 thinking（thinking 以 output 計價） | ✅ |

- 用了 prompt caching 時，輸入被拆成三個欄位，**三個都算進 context window**。
    - cache 改變的是價格，不是佔用（引自官方文件，未實測）。
- LangChain 把這些欄位整理成 `usage_metadata` 的 `input_token_details.cache_read` 等，見 [03-advanced-token-architectures.md](../../rag/code/langchain/tokens-and-context/03-advanced-token-architectures.md)。

---
### 3.6 限制

- Section 1 只測了一個本機模型的 template；不同模型的 template 長度差很多，數字不能套到 Claude。重點是方法：用 server 回報的數字當基準。
- Claude 的 `count_tokens` 沒有實測，所以沒有「count_tokens 估計值 vs 實際 `usage.input_tokens`」的對照。有 API key 時要補。
