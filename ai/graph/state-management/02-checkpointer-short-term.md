# Checkpointer (short-term)

## Problems: AI has no memory

- By default, AI models (like Gemini or OpenAI) have zero memory. They are stateless.   
- To have a conversation, you would have to repeat your entire life story every time you called. 

## 

| Solution: Checkpointer saves your data to a hard drive.  LangGraph does it using a Checkpointer (like MemorySaver or a Postgres database). (A) thread\_id  save slot (each conversation)  Example: In video game, (e.g., "Slot 1: Jason's Campaign", "Slot 2: Sarah's Campaign") In LangGraph, this is the `thread_id`. It separates your conversation from my conversation so the AI doesn't mix up our data.  (B) The State  In LangGraph, this is your MessagesState (the list of messages, the data pulled from the ToolNode, etc.). (C) The Checkpointer In LangGraph, every time a Node finishes running, the Checkpointer takes a "snapshot" of your State and files it away in the thread\_id folder.  |
| :---- |

## 

## Checkpoint Flow (Example)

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
app.invoke({"messages": [HumanMessage(content="Hi, my name is Jason.")]},
config_jason)

# Let's peek into the Checkpointer to see what it saved:
saved_state = app.get_state(config_jason)
print(f"Jason's Memory Length: {len(saved_state.values['messages'])}
messages")
# Output: 2 messages (Human: "Hi...", AI: "AI Response...")

print("\n--- SARAH ENTERS THE CHAT ---")
# We create a totally different "Save Slot" for Sarah
config_sarah = {"configurable": {"thread_id": "sarah_thread_999"}}
```

```python
# LangGraph looks for 'sarah_thread_999'. It's empty. It starts fresh.
app.invoke({"messages": [HumanMessage(content="Hello, I am Sarah.")]},
config_sarah)

saved_state_sarah = app.get_state(config_sarah)
print(f"Sarah's Memory Length: {len(saved_state_sarah.values['messages'])}
messages")
# Output: 2 messages (It does NOT contain Jason's messages)


print("\n--- JASON RETURNS LATER ---")
# Jason comes back. We use his original config.
# LangGraph goes to the Checkpointer, pulls out the 2 saved messages,
# and hands them to the graph BEFORE the node runs.
app.invoke({"messages": [HumanMessage(content="What is my name?")]},
config_jason)

final_jason_state = app.get_state(config_jason)
print(f"Jason's Final Memory Length:
{len(final_jason_state.values['messages'])} messages")
# Output: 4 messages! (It appended the new Human/AI messages to the old ones)
```

- **LangGraph** sees the *config\_jason*. It pauses, goes to MemorySaver, and asks, "Do you have data for jason\_thread\_123?"   
- **The Merge**: The Checkpointer hands over the list of 2 messages from earlier. LangGraph takes your new message ("What is my name?") and uses the add\_messages reducer to add it to the list. The list is now 3 messages long.

---

Returning Object 

- **code:** app.getstate(config\_jason)

- **StateSnapshot** Structure (each snapshot in a timeline owns one)

```python
StateSnapshot(
    # 1. The actual data (Your TypedDict)
    values={
        'messages': [HumanMessage(...), AIMessage(...)]
    },

    # 2. What happens next?
    next=('assistant',),

    # 3. The exact ID of this specific snapshot
    config={
        'configurable': {
            'thread_id': 'jason_thread_123',
            'checkpoint_ns': '',
            'checkpoint_id': '1ef0b1a2-3c4d-5e6f-7a8b-9c0d1e2f3a4b'
        }
    },

    # 4. Metadata about how this state was created
    metadata={
        'source': 'loop',
        'step': 2,
        'writes': {'assistant': {'messages': [...]}}
    },

    # 5. The timestamp
    created_at='2024-05-12T14:32:01.123456Z',

    # 6. The ID of the snapshot that came right before this one
    parent_config={
        'configurable': {
            'thread_id': 'jason_thread_123',
            'checkpoint_ns': '',
            'checkpoint_id': '1ef0a9b8-7c6d-5e4f-3a2b-1c0d9e8f7a6b'
        }
    },

    # 7. Pending tasks (used for Human-in-the-Loop)
    tasks=()
)
```

---

## Time Travel

- treat AI execution history like a Git Repository  
- can rewind, fix mistakes

Concept: Timeline. Checkpointer saves a snapshot after every single node. This creates a timeline of `checkpoint_id`s.

**Time Travel Flow**

1. Look at the timeline (the history).
2. Grab the specific `checkpoint_id` of the moment *before* the mistake happened.
3. Pass that ID back into the graph.

## Example: get history, and rewind

```python
# The standard config just points to the thread (the latest moment in time)
config = {"configurable": {"thread_id": "jason_123"}}

# --- STEP 1: Get the History ---
# get_state_history returns a list of all snapshots, from NEWEST to OLDEST
history = list(app.get_state_history(config))

print(f"Total snapshots in history: {len(history)}")

# Let's say history[0] is the mistake.
# history[1] is the state right before the mistake.
past_snapshot = history[1]
past_config = past_snapshot.config  # This contains the magical checkpoint_id!

print(f"Rewinding to Checkpoint: {past_config['configurable']['checkpoint_id']}")

# --- STEP 2: Replay from the Past ---
# By passing the PAST config into invoke, LangGraph ignores the present.
# It loads the old state and runs the graph forward from that exact moment.
app.invoke(None, past_config)
```

### Example: Read-Write Time travel

```python
# 1. Get the config of the exact moment the tool returned $0
tool_crash_config = history[2].config

# 2. Update the state AT THAT EXACT MOMENT
# We use app.update_state to manually inject the correct data
app.update_state(
    tool_crash_config,
    {"messages": [ToolMessage(content="$5,000", tool_call_id="call_abc123")]}
)

# 3. Hit Play!
# The AI wakes up, looks at the new $5,000 tool message, and generates a
correct answer.
app.invoke(None, tool_crash_config)
```

**4. Why this is built for Human-in-the-Loop**

If your Salary Assistant has a tool called `update_database_salary()`, you do **not** want the AI running that automatically.

You can configure LangGraph to automatically pause *before* running that tool.

1. The AI decides to update the salary. The graph pauses and saves the state.
2. A human gets a Slack message: "AI wants to change Jason's salary to $1,000,000."
3. The human uses `app.update_state` to change the value to $100,000.
4. The human hits "Approve" (`app.invoke(None, config)`).
5. The tool runs with the safely edited number.

# basis

## How states are merged?

```
Step 1: Fetch Existing State (from Checkpointer)
        ↓
Step 2: Accept incoming init_state (from user input)
        ↓
Step 3: Map keys and apply Reducer functions (e.g., Operator.add or Overwrite)
        ↓
Step 4: Produce a unified Active State for Graph Execution
```

# External Checkpointer

## SQLite Server Checkpointer (SqliteSaver)

In earlier LangGraph modules, you use an `InMemorySaver` (a simple checkpointer that stores states in RAM). While this is excellent for initial development and testing, any restart wipes out your entire conversation state 

To solve this problem, SqliteSaver replaces the ephemeral storage with a relational SQLite database file on your disk. It stores the execution history, variables, and messages in an organized table structure.

**How It Works Under the Hood:**

- **Thread ID:** Every user interaction or session is identified by a `thread_id`. The checkpointer creates a thread-safe connection to the file and saves the snapshot of the graph (including channel values and versions) at the end of every step.
- **Serialization:** It serializes your data (usually using `msgpack` or a `JsonPlusSerializer`) to convert complex Python/LangChain objects into text/binary fields for storage.
- **Connection:** You instantiate it using a standard Python `sqlite3` connection or by utilizing the connection string.

---

## Steps

### (1) SQLite Connection Setup

```python
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

# Initialize SQLite connection with check_same_thread=False
# (Safe to use because SqliteSaver uses a lock under the hood)
conn = sqlite3.connect("chat_memory.db", check_same_thread=False)

# Create the SqliteSaver
memory = SqliteSaver(conn)
```

`check_same_thread=False` is an argument used when creating a database connection. It disables a safety check that prevents the database connection from being used across different threads. 

- tell the Python SQLite wrapper: *"I take responsibility for thread management; do not throw an error if this connection is accessed by a different thread."* 

### (2) Compiling the Graph with the Checkpointer 

```python
# Pass the checkpointer to the compiled graph
graph = builder.compile(checkpointer=memory)
```

### (3) Invoking with Configuration

```python
config = {"configurable": {"thread_id": "conversation_123"}}

# Run the graph
response = graph.invoke({"messages": [("user", "Hello")]}, config=config)
```

### Notes

When you make a call (a "super-step"), LangGraph stores the state sequentially in the database:

1. **Snapshot Creation:** LangGraph takes a snapshot of all node values and edges.
2. **Persistence:** The `SqliteSaver` stores the values in its database so that even if you close your terminal, the conversation is preserved.
3. **Retrieval:** If you call the graph again with the same `thread_id` but weeks later, `SqliteSaver` retrieves the last checkpoint from the database and initializes the graph state.

---

## For Best Practice

- **Thread-Safety:** Always use `check_same_thread=False` if you are passing a standard `sqlite3.Connection` object, as LangGraph uses internal locks to handle synchronous operations.
- **Asynchronous Alternative:** If you are working in an asynchronous server environment (like a FastAPI application), use `AsyncSqliteSaver` instead of `SqliteSaver`.
- **Security:** Ensure that you restrict deserialization types using environment variables such as `LANGGRAPH_STRICT_MSGPACK=true` or define an `allowed_msgpack_modules` list to prevent malicious code execution.

---

## Persist state (testing)

- restart, and load from sqlite  
- notes: graph is compiled

*\# Create a thread*  
config **\=** {"configurable": {"thread\_id": "1"}}  
graph\_state **\=** graph**.**get\_state(config)  
graph\_state

---

## How checkpointer merge messages?

```
1. graph.invoke(input_state, config) is called
        ↓
2. SqliteSaver loads the last checkpoint for thread_id="1"
   → retrieves previous State from SQLite
        ↓
3. LangGraph merges new input_state WITH checkpointed state
   using the REDUCER defined on each field
        ↓
4. Graph executes with the merged state
        ↓
5. New checkpoint saved back to SQLite
```

{'messages': \[HumanMessage(content='Hi, could you please tell me a joke?', additional\_kwargs={}, response\_metadata={}, id='bfca1740-d4ac-4ab6-a1c9-3a3317d73ac0'), HumanMessage(content='Hi, could you please tell me a joke?', additional\_kwargs={}, response\_metadata={}, id='1dc7cbb9-ac90-4f15-90bb-18a22c3f4b0b'), AIMessage(content='Why did the scarecrow win an award?\\n\\nBecause he was outstanding in his field\!', additional\_kwargs={}, response\_metadata={'finish\_reason': 'STOP', 'model\_name': 'gemini-2.5-flash', 'safety\_ratings': \[\], 'model\_provider': 'google\_genai'}, id='lc\_run--019e0363-04d5-78b1-ad45-89152385f4f9-0', tool\_calls=\[\], invalid\_tool\_calls=\[\], usage\_metadata={'input\_tokens': 22, 'output\_tokens': 53, 'total\_tokens': 75, 'input\_token\_details': {'cache\_read': 0}, 'output\_token\_details': {'reasoning': 35}}), HumanMessage(content='Tell me another one please', additional\_kwargs={}, response\_metadata={}, id='f2f90f96-521a-482c-9cea-2654d5346ee4'), AIMessage(content="Why don't scientists trust atoms?\\n\\nBecause they make up everything\!", additional\_kwargs={}, response\_metadata={'finish\_reason': 'STOP', 'model\_name': 'gemini-2.5-flash', 'safety\_ratings': \[\], 'model\_provider': 'google\_genai'}, id='lc\_run--019e036d-9b0e-7473-95a1-ad04ee49ba1e-0', tool\_calls=\[\], invalid\_tool\_calls=\[\], usage\_metadata={'input\_tokens': 47, 'output\_tokens': 38, 'total\_tokens': 85, 'input\_token\_details': {'cache\_read': 0}, 'output\_token\_details': {'reasoning': 23}})\], 'user\_id': '6b25a050-dd61-49af-8ed8-af06034a5f8f'}  
---

## Postgre Connection

```python
DB_URL = os.getenv("POSTGRES_URL")
connection_pool = ConnectionPool(conninfo=DB_URL, max_size=10)

checkpointer = PostgresSaver(connection_pool)

# setup() runs CREATE INDEX CONCURRENTLY which cannot run inside a transaction block.
# Use a direct autocommit connection just for the one-time schema setup.
with psycopg.connect(DB_URL, autocommit=True) as setup_conn:
    PostgresSaver(setup_conn).setup()
```

from psycopg\_pool import ConnectionPool  
from langgraph.checkpoint.postgres import PostgresSaver

---

## Database URL Format

```
postgresql://[user][:password]@[host][:port]/[dbname][?param1=value1&...]
```

### Example (Local)

postgresql://postgres:password@localhost:5432/my\_db 

### Example (Prod)

postgresql://admin:secret\_key@db-instance.cluster-xyz.us-east-1.rds.amazonaws.com:5432/production\_db?sslmode=verify-full   
---

## Setup()

ensure database is ready to store data

- table creation  
- migration

## Connection Pool

- ConnectionPool is a manager that keeps a cache of open database connections ready to be reused.

### Without Pool (list of actions have to be done)

- The app has to “handshake” with the database to open a new connection in everytime (saving state)

- database has to verify credentials and allocate memory  
    
- the app saves the data and closes the connection

### Why don’t just keep one open connection and reuse it?

- **Single Lane Problem (Concurrency)**  
* only execute one query at a time  
* User A saving state, B also. B has to wait until A’s finish.

  With a Pool, User A takes Connection \#1, and User B takes Connection \#2. They both get served instantly.

- **Thread Safety**  
* If two parts of code use the same connection, DB throw an error like “connection in use.

- **Resilience and “Auto-Healing”**  
* When one connection dies, the whole app crashes.  
* **Connection Pool:** The pool manages this for you. If a connection in the pool dies, the pool silently throws it away and creates a fresh one the next time you ask for a connection.

- **LangGraph's "Asynchronous" Nature**  
* **LangGraph** is often run using asyncio to handle multiple nodes or streaming responses.  
* In an async environment, your code is constantly jumping between tasks. A single connection would become a bottleneck, forcing your high-speed asynchronous code to **stop and wait in a single-file line for the database.**

---

## Managing connections between your application logic and the LangGraph Checkpointer

### (A) Shared Pool Strategy (Recommend)

The most efficient way is to create one ConnectionPool and pass it to both your application code and the PostgresSaver. This prevents your app from competing with itself for database "slots."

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

---
