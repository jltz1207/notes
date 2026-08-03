# Runnable

## Runnable Object

- Inherit **Runnable**   
* Prompt, LLM, Output Parser, Retriever等  
* 解決現代 LLM 應用開發中的四大痛點

LangGraph Module: Graph 也是 Runnable

```python
# 步驟 1：建立藍圖（這時候它還不是 Runnable，只是個 Builder）
builder = StateGraph(MyStateClass)

# ... 在這裡定義節點 (Nodes) 和邊 (Edges)
# builder.add_node("agent", agent_node)
# builder.add_edge(START, "agent")

# 步驟 2：🔥 編譯 (Compile)
# 這一步會把所有的節點和邊鎖定，並正式打包成一個標準的 Runnable 物件！
graph = builder.compile()  # <-- 這是 Runnable
```

Graph 能裝進LCEL

```python
# 打造一條包含 LangGraph 的複合管線
mega_chain = (
    preprocess_user_input  # 1. 普通函數 (自動變 RunnableLambda)
    | graph                # 2. 🔥 你的 LangGraph 元件！
    | post_process_output  # 3. 另一個處理函數
)
```

\- \- \- \- \- \- \-  
Node 是 Runnable `builder.add_node("my_node", function node)`  在 graph \= builder.compile() 裏，背後會把function\_node，轉成 `RunnableLambda`  
\- \- \- \- \- \- \-  
StateGraph的角色 `StateGraph` 的角色非常純粹，它在被compile 之前就是一個 單純的配置器（Configurator）。你要怎麼增刪查改節點都可以，直到按下 `.compile()` 的按鈕，它才正式化身為一個不可變的（Immutable）高效率執行引擎。  `在 .compile() 時`：真正把那些register的function\_node全部打包、轉換成 `RunnableLambda`，並黏合成最終的 `CompiledStateGraph`。

---

## 全面 Runnable 化  的 三個原因

### 1\. 統一的輸入與輸出契約 

在沒有 Runnable 之前，每個元件、每個模型的呼叫方式都長得不一樣。有的叫 `.generate()`，有的叫 `.predict()`，得入的參數有些是字串（String），有些是字典（Dictionary）。

當所有元件都繼承了 Runnable，它們就必須遵守一套統一的契約：

- 它們都接受一個輸入 (Input)，並產生一個輸出 (Output)。
- 它們都一定支援 `.invoke()`、`.stream()`、`.batch()`。

這就像是插座的國家標準。不論你是吹風機、筆電充電器還是電視機，只要你的插頭符合標準，就能插進同一個插座。

\- \- \- \- \- \- \-

### 2\. Clean Syntax with LCEL

- 每個都是 `Runnable`，LangChain 重新定義了 Python 的 chain

```python
chain = prompt | model | output_parser
```

背後的運作邏輯是：

1. `prompt` 是一個 `Runnable`，它接收用戶輸入（Dict），輸出一個 PromptValue。  
2. `model` 也是一個 `Runnable`，它發現前面的輸出剛好符合它的輸入需求（PromptValue），於是接收它，並輸出一個 ChatMessage。  
3. `output_parser` 同樣是 `Runnable`，它接收 ChatMessage，並將其解析成乾淨的字串。

如果元件們沒有統一繼承 `Runnable`，你就必須寫成極其臃腫的巢狀程式碼：

```python
# 沒有 Runnable 的痛苦寫法
formatted_prompt = prompt.format_prompt(topic="AI")
model_output = model.generate_chat_completion(formatted_prompt)
final_result = output_parser.parse_model_response(model_output)
```

\- \- \- \- \- \- \-

### 3\. 「一處宣告，全隨從」的自動化能力

當你把多個 `Runnable` 串成一條 `chain` 時，**這條 `chain` 本身也會自動變成一個巨大的 `Runnable`** 

- 自動非同步轉換： 如果你對 chain 呼叫 .ainvoke()，LangChain 會在幕後自動把 prompt、model、parser 全都切換成它們各自的非同步版本（.ainvoke()），完全不用你手動去改底層。

- Streaming： 當你呼叫 chain.stream() 時，LangChain 會建立一個內部管道。只要最下游的 model 開始吐出第一個 Token，這個 Token 就會立刻流經 output\_parser 並直接外曝給用戶，實現「端到端（End-to-End）的即時流式傳輸」。  
    
- 自動批次優化： 呼叫 `chain.batch()` 時，它會自動開啟多執行緒或非同步併發，同時把多個請求送給 Prompt 和 LLM，而不需要你寫複雜的 `threading` 或 `asyncio.gather`。

---

## Core methods

### 1\. 基本 .invoke() & .ainvoke()

- 你給它一個輸入，它乖乖等模型處理完後，一次性回傳完整的輸出  
- **使用場景：** 簡單的問答、背後執行的自動化腳本、不需要即時回應給使用者的後台任務。

\- \- \- \- \- 

### 2\. 流式傳輸：`.stream()` & `.astream()`

LLM 生成文本是一個字一個字跳出來的。`.stream()` 允許你**在模型生成的同時，即時獲取這些 Token（字詞碎片）**，而不用傻傻地等整句話生完。

* **使用場景：** 聊天機器人介面（Chat UI）。這能大幅提升使用者體驗，讓使用者覺得系統「正在即時回應」，消除等待的焦慮感。

\- \- \- \- \- 

### **3\. 批量處理：`.batch()` & `.abatch()`**

當你有好幾個獨立的輸入（例如：同時要翻譯 5 篇不同的文章），你不需要用 `for` 迴圈慢慢跑。`.batch()` 會**自動在幕後幫你開啟平行處理（Parallelism）**，大幅縮短總執行時間。

* **使用場景：** 資料批次處理、評測多組提示詞的效果。

\- \- \- \- \- 

為什麼 Async 方法這麼重要？ 因為 LLM 的 API 呼叫屬於 I/O 密集型任務（你的伺服器大部分時間都在「等」OpenAI 或其他提供商回傳資料）。使用非同步方法可以讓你的伺服器在等待的過程中，先去處理其他使用者的請求，這對提升系統的併發高負載能力（Concurrency）至關重要。

```python
# 情況 A：使用 ainvoke（一次性獲取）
# 必須手寫 await，因為要等整句話生完
response = await model.ainvoke("講個冷笑話")
print(response.content)

# 情況 B：使用 astream（串流逐字獲取）
# 不用手寫 await，因為 await 的功能被內建在 async for 裡面了
async for chunk in model.astream("講個冷笑話"):
    print(chunk.content, end="", flush=True)
```

```python
import asyncio
from langchain_openai import ChatOpenAI

# 初始化模型
model = ChatOpenAI(model="gpt-4o-mini")

# 1. Invoke 範例：一次性獲取答案
response = model.invoke("請用一句話形容什麼是寫程式。")
print("--- Invoke 結果 ---")
print(response.content)

# 2. Stream 範例：像打字機一樣逐字輸出
print("\n--- Stream 結果 ---")
for chunk in model.stream("請寫一首關於貓咪的短詩。"):
    # chunk.content 包含每次吐出來的新字詞
    print(chunk.content, end="", flush=True)
print()

# 3. Batch 範例：平行處理多個任務
inputs = [
    "將 'Hello' 翻譯成中文",
    "將 'Thank you' 翻譯成中文",
    "將 'Goodbye' 翻譯成中文"
]
print("\n--- Batch 結果 ---")
responses = model.batch(inputs)
for resp in responses:
    print(resp.content)
```

---

# RunnableSerializable

## `RunnableSerializable (Type)` 

- inherits directly from `Runnable and` Pydantic’s `BaseModel`  
- adds **Pydantic validation and serializability**. It guarantees that the component behaves like a clean, data-validated blueprint  
- knows exactly how to convert its internal configurations into a dictionary (`.dict()`) or a JSON string, and can re-hydrate itself from that JSON later on.


Most of LangChain's built-in core components are `RunnableSerializable`:

* `ChatOpenAI` (The model wrapper)  
* `ChatPromptTemplate` (The prompt configuration)  
* `StrOutputParser` (The text parser)

---

## Showing Pydantic Error

\# CRASH: 'question' is an integer, and 'chat\_history' is a single string instead of a List step.invoke({"question": 12345, "chat\_history": "Not a list\!"}) 

ValidationError: 2 validation errors for ConversationInput  
question  
  Input should be a valid string \[type=string\_type, input\_value=12345, input\_type=int\]  
    For further information visit https://errors.pydantic.dev/2.6/v/string\_type  
chat\_history  
  Input should be a valid list \[type=list\_type, input\_value='Not a list\!', input\_type=str\]  
    For further information visit https://errors.pydantic.dev/2.6/v/list\_type

