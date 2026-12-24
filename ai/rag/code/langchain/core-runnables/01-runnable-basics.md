---
title: Runnable 介面
aliases: [Runnable, invoke, batch]
tags: [rag, langchain, runnable]
created: 2026-08-03
related: ["[[12-runnable-binding]]", "[[04-runnable-sequence]]", "[[07-runnable-lambda-and-tools]]", "[[02-runnable-serializable]]"]
---

# Runnable

## 什麼是 Runnable

- Prompt、LLM、Output Parser、Retriever 等元件都繼承自 `Runnable`
- LangGraph 的 `StateGraph` compile 後的 graph 也是 `Runnable`

```python
builder = StateGraph(MyStateClass)
# builder.add_node(...) / builder.add_edge(...) — 這階段還只是 Builder，不是 Runnable

graph = builder.compile()  # compile 後才是 Runnable，node function 也會被自動轉成 RunnableLambda
```

因為 graph 是 Runnable，可以直接放進 LCEL：

```python
mega_chain = (
    preprocess_user_input  # 普通函數，自動變 RunnableLambda
    | graph                # LangGraph 元件
    | post_process_output
)
```

`StateGraph` 在 `.compile()` 之前只是配置器（Configurator），可以任意增刪節點；`.compile()` 之後變成不可變的 `CompiledStateGraph`，此時才把 registered 的 node function 打包轉成 `RunnableLambda`。

---
## 為什麼要全面 Runnable 化

### 1. 統一的輸入輸出契約

以前每個元件呼叫方式都不同（`.generate()`、`.predict()`...），傳入的參數型態也不一致。繼承 `Runnable` 後全部統一支援 `.invoke()` / `.stream()` / `.batch()` —— 就像插座的國家標準，只要符合規格就能插進同一個介面。

---
### 2. LCEL 的簡潔語法

```python
chain = prompt | model | output_parser
```

背後：`prompt`（Runnable）接收 dict 輸出 `PromptValue` → `model` 接收 `PromptValue` 輸出 `ChatMessage` → `output_parser` 接收 `ChatMessage` 輸出字串。沒有 Runnable 的話得寫成：

```python
formatted_prompt = prompt.format_prompt(topic="AI")
model_output = model.generate_chat_completion(formatted_prompt)
final_result = output_parser.parse_model_response(model_output)
```

---
### 3. 「一處宣告，全隨從」

整條 chain 本身也是一個 Runnable，因此：

- **Async**：呼叫 `chain.ainvoke()`，內部元件自動切換成各自的 async 版本
- **Streaming**：`chain.stream()` 建立內部管道，model 吐出第一個 token 就立刻流經 parser 傳給用戶（端到端串流）
- **Batch**：`chain.batch()` 自動用多執行緒／async 併發處理，不用手寫 `threading` / `asyncio.gather`

---
## 核心方法

| 方法 | 用途 | 使用場景 |
|---|---|---|
| `.invoke()` / `.ainvoke()` | 等待完整結果一次回傳 | 簡單問答、後台腳本 |
| `.stream()` / `.astream()` | 邊生成邊吐出 token | Chat UI，降低等待焦慮 |
| `.batch()` / `.abatch()` | 自動平行處理多個獨立輸入 | 批次翻譯、評測多組 prompt |

Async 之所以重要：LLM API 呼叫是 I/O-bound（大部分時間在等待回應），用 async 讓伺服器能在等待期間處理其他請求，提升併發能力。

```python
# ainvoke：一次性拿到完整回應（要手寫 await）
response = await model.ainvoke("講個冷笑話")
print(response.content)

# astream：逐字拿到 chunk（await 已內建在 async for 裡）
async for chunk in model.astream("講個冷笑話"):
    print(chunk.content, end="", flush=True)
```

```python
model = ChatOpenAI(model="gpt-4o-mini")

# invoke
response = model.invoke("請用一句話形容什麼是寫程式。")
print(response.content)

# stream（像打字機一樣逐字輸出）
for chunk in model.stream("請寫一首關於貓咪的短詩。"):
    print(chunk.content, end="", flush=True)

# batch（平行處理多個任務）
inputs = ["將 'Hello' 翻譯成中文", "將 'Thank you' 翻譯成中文", "將 'Goodbye' 翻譯成中文"]
responses = model.batch(inputs)
for resp in responses:
    print(resp.content)
```

---
## 完整介面一覽

上面三組只是最常用的。所有 Runnable 共有的介面：

| 群組 | 方法 |
|---|---|
| 執行 | `invoke` / `ainvoke` / `batch` / `abatch` / `stream` / `astream` / `astream_events` |
| 組合 | `\|`（`__or__`）、`.pipe()`、`.map()` |
| 修飾 | `.bind()` / `.with_config()` / `.with_retry()` / `.with_fallbacks()` / `.with_types()` / `.with_listeners()` |
| 內省 | `.get_graph()` / `.input_schema` / `.output_schema` |

「修飾」那一列全部回傳**新的 Runnable**（原物件不變），所以可以無限串下去 —— 詳見 [12-runnable-binding.md](12-runnable-binding.md)。

---
## `Runnable[In, Out]` 的型別參數

`Runnable` 是 **generic（泛型）class**，兩個型別參數描述這個 Runnable 的資料契約：

```python
Runnable[In, Out]
#         │   └── invoke() 的回傳型別
#         └────── invoke() 的參數型別
```

| 寫法 | 意思 |
|---|---|
| `Runnable[str, str]` | 吃 `str`，回 `str` |
| `Runnable[dict, GradeSource]` | 吃 `dict`，回 Pydantic model `GradeSource` |
| `Runnable[str, list[Document]]` | 吃 query string，回 documents（= `BaseRetriever`） |
| `Runnable`（不帶參數） | 等同 `Runnable[Any, Any]` — **型別資訊全丟失** |

```python
r: Runnable[str, int] = RunnableLambda(len)
n = r.invoke("hello")     # mypy 知道 n: int
r.invoke(123)             # mypy 報錯：期望 str
```

---
### 對回傳型別標註的影響

```python
# ❌ 太寬：呼叫端拿到 Any，GradeSource 的欄位沒有補全
def create_chain(llm) -> RunnableSerializable: ...

# ✅ 窄且資訊完整
def create_chain(llm) -> Runnable[dict, GradeSource]: ...
```

**原則：取「呼叫端真正用到的最窄介面」**。呼叫端只 `invoke`，就寫 `Runnable[In, Out]`，不要寫 `RunnableSequence`、`RunnableSerializable` 這類實作類別 —— 過寬的標註會綁死實作，哪天想改成 `RunnableLambda` 包一層後處理，簽名就得跟著改。

> 串接時 In/Out 如何對齊、以及為什麼靜態檢查其實抓不到，見 [04-runnable-sequence.md](04-runnable-sequence.md)。

---
## 自訂 Runnable — 只需實作 `invoke`

```python
from langchain_core.runnables import Runnable, RunnableConfig

class Truncate(Runnable[str, str]):          # [IN=str, OUT=str]
    def __init__(self, n: int):
        self.n = n

    def invoke(self, input: str, config: RunnableConfig | None = None) -> str:
        return input[: self.n]

t = Truncate(5)
t.invoke("hello world")        # 'hello'
t.batch(["abcdefg", "xy"])     # ['abcde', 'xy']   ← 免費繼承
(t | t).invoke("hello world")  # 'hello'           ← | 免費繼承
```

`batch` / `stream` / `|` / `.with_retry()` 全部由基底類別依 `invoke` 推導出來，不用自己寫。

> 大多數情況根本不需要自訂類別 —— 一個普通 function 用 `RunnableLambda` lift 起來就夠了，見 [07-runnable-lambda-and-tools.md](07-runnable-lambda-and-tools.md)。

---
## 兩個基底類別

| 類別 | 定位 | 是 Pydantic model? | 可序列化 |
|---|---|---|---|
| `Runnable[In, Out]` | 純 ABC，定義介面 | ❌ | ❌ |
| `RunnableSerializable[In, Out]` | `Serializable + Runnable` | ✅ | ✅（需覆寫 `is_lc_serializable()`） |

LangChain 大多數核心元件（`ChatOpenAI`、`ChatPromptTemplate`、`StrOutputParser`）都是 `RunnableSerializable`，所以輸入型態不符時會直接丟 `ValidationError`：

```python
step.invoke({"question": 12345, "chat_history": "Not a list!"})
```

```text
ValidationError: 2 validation errors for ConversationInput
question
  Input should be a valid string [type=string_type, input_value=12345, input_type=int]
chat_history
  Input should be a valid list [type=list_type, input_value='Not a list!', input_type=str]
```

> `RunnableSerializable` 的繼承鏈、Pydantic 帶來的限制、序列化 API 與「該不該繼承」的判準，見 [02-runnable-serializable.md](02-runnable-serializable.md)。
