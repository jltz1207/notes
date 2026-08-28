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

# RunnableSerializable

- 直接繼承 `Runnable` 和 Pydantic 的 `BaseModel`
- 加上 **Pydantic 驗證與序列化能力**：輸入會被驗證，元件的設定也能轉成 dict／JSON 並還原
- LangChain 大多數核心元件都是 `RunnableSerializable`：`ChatOpenAI`、`ChatPromptTemplate`、`StrOutputParser` 等

輸入型態不符時會直接丟 `ValidationError`：

```python
step.invoke({"question": 12345, "chat_history": "Not a list!"})
```

```
ValidationError: 2 validation errors for ConversationInput
question
  Input should be a valid string [type=string_type, input_value=12345, input_type=int]
chat_history
  Input should be a valid list [type=list_type, input_value='Not a list!', input_type=str]
```
