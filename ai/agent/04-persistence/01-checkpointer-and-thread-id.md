---
title: Checkpointer 與 thread_id（short-term memory）
aliases: [checkpointer, thread_id, short-term memory, PostgresSaver]
tags: [langgraph, agent, python, checkpointer, persistence, postgres, sqlite]
created: 2026-08-17
related: ["[[02-get-state]]", "[[04-reducers]]", "[[04-async-checkpointer]]"]
updated: 2026-10-28
---
# Checkpointer 與 thread_id（short-term memory）

## 1. 問題：AI 沒有記憶

- AI model（例如 Gemini、OpenAI）預設完全沒有記憶，是 stateless 的。
- 要進行對話，每次呼叫都得把你的整段人生故事重講一遍。

---
## 2. 解法：Checkpointer 把 state 存起來

LangGraph 用 Checkpointer（例如 `MemorySaver` 或 Postgres database）做到這件事，涉及三樣東西：

- **(A) `thread_id`**：存檔欄位（每段對話一個）。
  - 像電玩的存檔欄位：「Slot 1: Jason's Campaign」、「Slot 2: Sarah's Campaign」。
  - 它把你的對話和我的對話分開，AI 就不會把兩人的資料混在一起。
- **(B) State**：在 LangGraph 裡就是你的 `MessagesState`（message list、從 ToolNode 拿回的資料等）。
- **(C) Checkpointer**：每個 Node 執行完，Checkpointer 就替 State 拍一張「snapshot」，歸檔到該 `thread_id` 的資料夾裡。

---
### 2.1 Checkpointer 怎麼存、怎麼讀 snapshot

Checkpointer（本地測試用 `MemorySaver`、production 用 `PostgresSaver`）會在 graph 執行的每一個 step（superstep）存一份完整的 state snapshot（一個 **Checkpoint**）。

- `config["configurable"]` 裡傳的 `thread_id`，會被 checkpointer 當成 database 的 primary / partition key，把同一段對話的所有 state 歷史歸在一起。

```text
Database / Memory Checkpoint Store

 THREAD: "session_101"
 ├── Checkpoint 1 (Step 0): {"messages": [HumanMessage("Hello")]}
 ├── Checkpoint 2 (Step 1): {"messages": [..., AIMessage("Hi!")]}
 └── Checkpoint 3 (Step 2): {"messages": [..., AIMessage("How help?")]}

 THREAD: "session_102"
 └── Checkpoint 1 (Step 0): {"messages": [HumanMessage("Order status")]}
```

最簡版的用法：

```python
checkpointer = MemorySaver()
app = workflow.compile(checkpointer=checkpointer)

# Turn 1: Start thread "user_chat_001"
config_a = {"configurable": {"thread_id": "user_chat_001"}}
app.invoke({"messages": [("human", "My name is Alice.")]}, config=config_a)

# Turn 2: Resume thread "user_chat_001"
# The checkpointer reads thread_id="user_chat_001", loads the latest state,
# and the agent remembers Alice's name.
response = app.invoke({"messages": [("human", "what is my name?")]}, config=config_a)
```

---
## 3. Checkpoint 流程範例

```python
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage

# --- STEP 1: The Node ---
# This simulates our AI. In reality, you would pass the messages to
# Gemini/OpenAI here.
def dummy_ai_node(state: MessagesState):
    user_text = state["messages"][-1].content
    # The AI generates a simple response
    response = AIMessage(content=f"AI Response to: '{user_text}'")

    # We return the new message. The 'add_messages' reducer will append it.
    return {"messages": [response]}

# --- STEP 2: The Graph ---
builder = StateGraph(MessagesState)
builder.add_node("assistant", dummy_ai_node)
builder.add_edge(START, "assistant")
builder.add_edge("assistant", END)

# --- STEP 3: The Checkpointer (The Auto-Save) ---
# We initialize our "Hard Drive"
memory = MemorySaver()

# We plug the Hard Drive into the graph.
# NOW the graph has Long-Term Memory.
app = builder.compile(checkpointer=memory)
```

```python
# ==========================================
# --- STEP 4: PROVING THE MEMORY FLOW ---
# ==========================================

# 1. We create a "Save Slot" for Jason
config_jason = {"configurable": {"thread_id": "jason_thread_123"}}

print("--- JASON'S FIRST MESSAGE ---")
# When we run invoke(), LangGraph looks for 'jason_thread_123'. It's empty.
# It runs the AI response, and SAVES the state to the checkpointer.
app.invoke({"messages": [HumanMessage(content="Hi, my name is Jason.")]}, config_jason)

# Let's peek into the Checkpointer to see what it saved:
saved_state = app.get_state(config_jason)
print(f"Jason's Memory Length: {len(saved_state.values['messages'])} messages")
# Output: 2 messages (Human: "Hi...", AI: "AI Response...")

print("\n--- SARAH ENTERS THE CHAT ---")
# We create a totally different "Save Slot" for Sarah
config_sarah = {"configurable": {"thread_id": "sarah_thread_999"}}
```

```python
# LangGraph looks for 'sarah_thread_999'. It's empty. It starts fresh.
app.invoke({"messages": [HumanMessage(content="Hello, I am Sarah.")]}, config_sarah)

saved_state_sarah = app.get_state(config_sarah)
print(f"Sarah's Memory Length: {len(saved_state_sarah.values['messages'])} messages")
# Output: 2 messages (It does NOT contain Jason's messages)


print("\n--- JASON RETURNS LATER ---")
# Jason comes back. We use his original config.
# LangGraph goes to the Checkpointer, pulls out the 2 saved messages,
# and hands them to the graph BEFORE the node runs.
app.invoke({"messages": [HumanMessage(content="What is my name?")]}, config_jason)

final_jason_state = app.get_state(config_jason)
print(f"Jason's Final Memory Length: {len(final_jason_state.values['messages'])} messages")
# Output: 4 messages! (It appended the new Human/AI messages to the old ones)
```

Jason 回來時發生的事：
- **LangGraph** 看到 `config_jason`，先暫停，去問 `MemorySaver`：「你有 `jason_thread_123` 的資料嗎？」
- **合併**：Checkpointer 交出先前的 2 則 message。
  - LangGraph 拿你的新 message（"What is my name?"），用 `add_messages` reducer 加進 list，list 變成 3 則。
  - AI 回覆後再加 1 則，最後是 4 則。

- `app.get_state(config)` 回傳的 `StateSnapshot` 結構見 [02-get-state.md](02-get-state.md) <u>Section 1</u>。

---
## 4. State 怎麼合併

每次 `invoke` 時，新的 input 和 checkpoint 裡的舊 state 這樣合併：

```text
1. graph.invoke(input_state, config) is called
        ↓
2. SqliteSaver loads the last checkpoint for thread_id="1"
   → retrieves previous State from SQLite
        ↓
3. LangGraph merges new input_state WITH checkpointed state
   using the REDUCER defined on each field (e.g., operator.add or Overwrite)
        ↓
4. Graph executes with the merged (unified Active) state
        ↓
5. New checkpoint saved back to SQLite
```

- reducer 怎麼決定合併方式見 [04-reducers.md](../01-graph-basics/04-reducers.md)。

---
## 5. External Checkpointer：SQLite（SqliteSaver）

### 5.1 為什麼要換掉 InMemorySaver

- 前面用的 `InMemorySaver`（把 state 存在 RAM 的簡單 checkpointer）很適合初期開發和測試。
- 但任何重啟都會清掉全部對話 state。

`SqliteSaver` 用硬碟上的 SQLite database 檔取代這種短暫的儲存，把執行歷史、變數、message 存成有組織的 table 結構。

底層運作：
- **Thread ID**：每次 user 互動或 session 都用 `thread_id` 識別。
  - checkpointer 建立一個 thread-safe 的檔案連線，在每個 step 結束時存下 graph 的 snapshot（包括 channel values 和 versions）。
- **Serialization**：把資料 serialize（通常用 `msgpack` 或 `JsonPlusSerializer`），把複雜的 Python / LangChain object 轉成 text / binary 欄位儲存。
- **Connection**：用標準 Python `sqlite3` connection，或用 connection string 建立。

---
### 5.2 步驟

**① SQLite 連線設定**

```python
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

# Initialize SQLite connection with check_same_thread=False
# (Safe to use because SqliteSaver uses a lock under the hood)
conn = sqlite3.connect("chat_memory.db", check_same_thread=False)

# Create the SqliteSaver
memory = SqliteSaver(conn)
```

> **`check_same_thread=False` 是什麼**：建立 database 連線時用的 argument，關掉「禁止同一個連線跨 thread 使用」的安全檢查。
> - 等於告訴 Python 的 SQLite wrapper：*「thread 管理我自己負責，這個連線被別的 thread 存取時不要丟 error。」*

**② 用 checkpointer compile graph**

```python
# Pass the checkpointer to the compiled graph
graph = builder.compile(checkpointer=memory)
```

**③ 帶 configuration 呼叫**

```python
config = {"configurable": {"thread_id": "conversation_123"}}

# Run the graph
response = graph.invoke({"messages": [("user", "Hello")]}, config=config)
```

每次呼叫（一個「super-step」），LangGraph 依序把 state 存進 database：
1. **建立 snapshot**：拍下所有 node values 和 edges。
2. **持久化**：`SqliteSaver` 把值存進 database，就算關掉 terminal，對話也還在。
3. **讀回**：幾週後用同一個 `thread_id` 再呼叫 graph，`SqliteSaver` 會從 database 取出最後一個 checkpoint，初始化 graph state。

---
### 5.3 Best practice

- **Thread-safety**：傳標準 `sqlite3.Connection` object 時，一律用 `check_same_thread=False`，因為 LangGraph 用內部 lock 處理同步操作。
- **Async 替代品**：在 async server 環境（例如 FastAPI）裡，用 `AsyncSqliteSaver` 而不是 `SqliteSaver`。
- **Security**：用環境變數 `LANGGRAPH_STRICT_MSGPACK=true` 限制 deserialization 的型別，或定義 `allowed_msgpack_modules` list，防止惡意 code 被執行。

---
### 5.4 實測：重啟後從 SQLite 讀回 state

- 重啟之後從 SQLite 載入。
- 前提：graph 已經 compile 好。

```python
# Create a thread
config = {"configurable": {"thread_id": "1"}}
graph_state = graph.get_state(config)
graph_state
```

輸出：

```text
{'messages': [HumanMessage(content='Hi, could you please tell me a joke?', additional_kwargs={}, response_metadata={}, id='bfca1740-d4ac-4ab6-a1c9-3a3317d73ac0'), HumanMessage(content='Hi, could you please tell me a joke?', additional_kwargs={}, response_metadata={}, id='1dc7cbb9-ac90-4f15-90bb-18a22c3f4b0b'), AIMessage(content='Why did the scarecrow win an award?\n\nBecause he was outstanding in his field!', additional_kwargs={}, response_metadata={'finish_reason': 'STOP', 'model_name': 'gemini-2.5-flash', 'safety_ratings': [], 'model_provider': 'google_genai'}, id='lc_run--019e0363-04d5-78b1-ad45-89152385f4f9-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 22, 'output_tokens': 53, 'total_tokens': 75, 'input_token_details': {'cache_read': 0}, 'output_token_details': {'reasoning': 35}}), HumanMessage(content='Tell me another one please', additional_kwargs={}, response_metadata={}, id='f2f90f96-521a-482c-9cea-2654d5346ee4'), AIMessage(content="Why don't scientists trust atoms?\n\nBecause they make up everything!", additional_kwargs={}, response_metadata={'finish_reason': 'STOP', 'model_name': 'gemini-2.5-flash', 'safety_ratings': [], 'model_provider': 'google_genai'}, id='lc_run--019e036d-9b0e-7473-95a1-ad04ee49ba1e-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 47, 'output_tokens': 38, 'total_tokens': 85, 'input_token_details': {'cache_read': 0}, 'output_token_details': {'reasoning': 23}})], 'user_id': '6b25a050-dd61-49af-8ed8-af06034a5f8f'}
```

---
## 6. External Checkpointer：Postgres

### 6.1 連線

```python
from psycopg_pool import ConnectionPool
from langgraph.checkpoint.postgres import PostgresSaver

DB_URL = os.getenv("POSTGRES_URL")
connection_pool = ConnectionPool(conninfo=DB_URL, max_size=10)

checkpointer = PostgresSaver(connection_pool)

# setup() runs CREATE INDEX CONCURRENTLY which cannot run inside a transaction block.
# Use a direct autocommit connection just for the one-time schema setup.
with psycopg.connect(DB_URL, autocommit=True) as setup_conn:
    PostgresSaver(setup_conn).setup()
```

- **`setup()`**：確保 database 準備好存資料。
  - 建立 table
  - 執行 migration

---
### 6.2 Database URL 格式

```text
postgresql://[user][:password]@[host][:port]/[dbname][?param1=value1&...]
```

- 本地範例：`postgresql://postgres:password@localhost:5432/my_db`
- Production 範例：`postgresql://admin:secret_key@db-instance.cluster-xyz.us-east-1.rds.amazonaws.com:5432/production_db?sslmode=verify-full`

---
### 6.3 Connection Pool

`ConnectionPool` 是一個管理者，保留一批開著的 database 連線，隨時可以重複使用。

沒有 pool 時，每次存 state 都要做這些事：
- app 要和 database「握手」，開一條新連線。
- database 要驗證 credential、分配記憶體。
- app 存完資料，關掉連線。

為什麼不乾脆一直開著一條連線重複用？

- **單線道問題（concurrency）**：
  - 一條連線一次只能執行一個 query。
  - User A 在存 state、B 也要存，B 就得等 A 做完。
  - 有 pool 的話，User A 拿 Connection #1、User B 拿 Connection #2，兩個都立刻被服務。
- **Thread safety**：
  - 兩段 code 用同一條連線時，DB 會丟「connection in use」之類的 error。
- **韌性與「自動修復」**：
  - 單一連線死掉，整個 app 就 crash。
  - Connection pool 會幫你處理：pool 裡某條連線死了，它會默默丟掉，下次你要連線時再建一條新的。
- **LangGraph 的「非同步」本質**：
  - LangGraph 常用 asyncio 執行，處理多個 node 或 streaming response。
  - async 環境裡 code 不斷在 task 之間切換，單一連線會變成瓶頸，強迫高速的 async code **排成一列等 database**。

---
### 6.4 App 邏輯和 Checkpointer 怎麼共用連線

**(A) 共用 Pool 策略（推薦）**

最有效率的做法：建一個 `ConnectionPool`，同時給 app code 和 `PostgresSaver` 用。

- 避免 app 自己跟自己搶 database 的「名額」。

```python
from psycopg_pool import ConnectionPool
from langgraph.checkpoint.postgres import PostgresSaver

# 1. Create a single pool for the whole app
pool = ConnectionPool(conninfo=DB_URL, max_size=20)

# 2. Give the pool to the checkpointer
checkpointer = PostgresSaver(pool)

# 3. Use the same pool for your application queries
def get_user_data(user_id):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
            return cur.fetchone()
```

- async 版本（`AsyncPostgresSaver`）的好處見 [04-async-checkpointer.md](04-async-checkpointer.md)。
