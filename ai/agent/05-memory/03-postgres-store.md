---
title: PostgresStore（把 long-term memory 存進 Postgres）
aliases: [PostgresStore, AsyncPostgresStore, Postgres memory store]
tags: [langgraph, agent, python, memory, store, long-term-memory, postgres]
created: 2026-11-06
related:
  - "[[02-memory-store]]"
  - "[[01-checkpointer-and-thread-id]]"
  - "[[04-async-checkpointer]]"
---
# PostgresStore（把 long-term memory 存進 Postgres）

## TL;DR

- `InMemoryStore` 只活在 RAM：換一個 Python process，`get()` 回 `None`；`PostgresStore` 在新 process 讀得回同一筆 memory（<u>Section 1</u>）。
- `setup()` 建出 `store`、`store_migrations` 兩張 table；namespace tuple `("memory", "1")` 存成 `prefix` 欄位的字串 `memory.1`，value 存成 `jsonb`（<u>Section 2</u>）。
    - 沒呼叫 `setup()` 就 `put()`：`UndefinedTable: relation "store" does not exist`。
- `put` / `get` / `search` / `delete` 和 `InMemoryStore` 同一套 API；覆寫同一個 key 時 `created_at` 不變、`updated_at` 更新（<u>Section 3</u>）。
- 自己建 `ConnectionPool` 時要給 `kwargs={"autocommit": True, ...}`，否則在**全新的 database** 上 `setup()` 會失敗；已經 migrate 過的 database 不會報錯，所以本地測不出來（<u>Section 4</u>）。
- 同一個 pool 可以同時給 `PostgresSaver` 和 `PostgresStore`：thread 1 寫進的 memory，thread 2 讀得到（<u>Section 5</u>）。
- async 版是 `AsyncPostgresStore`，method 前面加 `a`（`aget`、`asearch`）（<u>Section 6</u>）。

> [!note] 查證
> - 查證日期：2026-11-06
> - 版本：Python 3.14.4、`langgraph` 1.2.20、`langgraph-checkpoint-postgres` 3.2.0、`psycopg` 3.3.8、`psycopg-pool` 3.3.3
> - Database：PostgreSQL 16.15（用 `pixeltable-pgserver` 0.7.2 在本機起的 embedded Postgres）
> - 下文的 `<pg-uri>` 代表實測時的 connection string（`postgresql://postgres:@/postgres?host=<socket-dir>`）。
> - 沒有呼叫 LLM：<u>Section 5</u> 的 `call_model` 用一行固定回覆代替 `model.invoke()`，只為了看 node 讀到什麼 memory。

---
## 1. 為什麼要換掉 InMemoryStore

### 1.1 問題：process 結束，memory 就沒了

[02-memory-store.md](02-memory-store.md) 的範例用 `InMemoryStore`：

- 資料放在 Python process 的記憶體裡。
- FastAPI 重啟、container 重新部署、開第二個 worker，都是**新的 process**，之前存的 memory 全部看不到。

> long-term memory 的重點是「跨 thread、跨天」都在，所以 production 一定要放到外部 database。

---
### 1.2 圖解

同一筆 memory，分別用兩種 store 寫入，再從另一個 process 讀：

```mermaid
flowchart LR
    subgraph P1["process 1：demo1_write.py"]
        W["put(('memory','1'), 'user_memory', {'memory': '- Name: Lance ...'})"]
    end
    subgraph P2["process 2：demo2_read.py"]
        R1["InMemoryStore().get(...)"]
        R2["PostgresStore.get(...)"]
    end
    W -->|"InMemoryStore：存在 process 1 的 RAM"| RAM["RAM（process 1 結束就消失）"]
    W ==>|"PostgresStore：INSERT"| T["table store：prefix='memory.1'，key='user_memory'"]
    RAM -.->|"讀不到"| R1
    T ==>|"SELECT"| R2
    R1 --> N1["None"]
    R2 --> N2["{'memory': '- Name: Lance ...'}"]
```

- 粗線是 `PostgresStore` 的路徑：資料在 database 裡，和哪個 process 寫的無關。
- `InMemoryStore` 在 process 2 拿到 `None`，不是報錯——bug 會安靜地發生（agent 只是「忘了」使用者）。

---
### 1.3 實測

Process 1：寫入後結束。

```python
# demo1_write.py
import sys
from langgraph.store.postgres import PostgresStore
from langgraph.store.memory import InMemoryStore

DB_URL = sys.argv[1]
namespace = ("memory", "1")
value = {"memory": "- Name: Lance\n- Likes: pizza"}

mem = InMemoryStore()
mem.put(namespace, "user_memory", value)
print("InMemoryStore get in same process:", mem.get(namespace, "user_memory").value)

with PostgresStore.from_conn_string(DB_URL) as store:
    store.setup()  # 建 table，見 Section 2
    store.put(namespace, "user_memory", value)
    print("PostgresStore get in same process:", store.get(namespace, "user_memory").value)
```

```text
InMemoryStore get in same process: {'memory': '- Name: Lance\n- Likes: pizza'}
PostgresStore get in same process: {'memory': '- Name: Lance\n- Likes: pizza'}
```

Process 2：全新的 Python process，只讀不寫。

```python
# demo2_read.py
import sys
from langgraph.store.postgres import PostgresStore
from langgraph.store.memory import InMemoryStore

DB_URL = sys.argv[1]
namespace = ("memory", "1")

print("InMemoryStore get in new process:", InMemoryStore().get(namespace, "user_memory"))
with PostgresStore.from_conn_string(DB_URL) as store:
    item = store.get(namespace, "user_memory")
    print("PostgresStore get in new process:", item.dict())
    print("search:", [i.key for i in store.search(("memory",))])
```

```text
InMemoryStore get in new process: None
PostgresStore get in new process: {'namespace': ['memory', '1'], 'key': 'user_memory', 'value': {'memory': '- Name: Lance\n- Likes: pizza'}, 'created_at': '2026-11-06T12:14:10.849313+08:00', 'updated_at': '2026-11-06T12:14:10.849313+08:00'}
search: ['user_memory']
```

- `item.dict()` 的欄位和 [02-memory-store.md](02-memory-store.md) <u>Section 2</u> 的 `InMemoryStore` 輸出一樣：`namespace`、`key`、`value`、`created_at`、`updated_at`。
- `search(("memory",))` 只給 namespace 的前綴，也找得到 `("memory", "1")` 底下的 key。

---
## 2. 建立 PostgresStore 與 setup()

### 2.1 這一步在決定什麼

`PostgresStore.from_conn_string(DB_URL)` 是 context manager，做兩件事：

1. 開一條 `psycopg` 連線，固定帶三個參數（引自 `langgraph-checkpoint-postgres` 3.2.0 原始碼 `store/postgres/base.py`）：
    - `autocommit=True`：每個 SQL 執行完立刻 commit。
    - `prepare_threshold=0`：不用 server-side prepared statement。
    - `row_factory=dict_row`：查詢結果回傳 dict，而不是 tuple。
2. 離開 `with` 時關掉連線。

> 等價的手寫版：`with psycopg.connect(DB_URL, autocommit=True, prepare_threshold=0, row_factory=dict_row) as conn: store = PostgresStore(conn)`。

`store.setup()` 則是建 table、跑 migration。

- 第一次部署時一定要跑一次。
- 對已經 migrate 過的 database 再跑一次不會報錯（<u>Section 4.3</u> 的實測），所以可以放在 app 啟動流程裡每次都跑。

---
### 2.2 實測：setup() 建了什麼

<u>Section 1.3</u> 跑完後，直接查 database：

```python
# demo3_tables.py
import sys, psycopg
with psycopg.connect(sys.argv[1]) as conn:
    print(conn.execute("select version()").fetchone()[0].split(",")[0])
    for (t,) in conn.execute("select tablename from pg_tables where schemaname='public' order by 1"):
        print("table:", t)
    for row in conn.execute("select column_name, data_type from information_schema.columns where table_name='store' order by ordinal_position"):
        print("  col:", row)
    for row in conn.execute("select prefix, key, value from store"):
        print("row:", row)
    print("migrations:", conn.execute("select max(v) from store_migrations").fetchone())
```

```text
PostgreSQL 16.15 on x86_64-pc-linux-gnu
table: store
table: store_migrations
  col: ('prefix', 'text')
  col: ('key', 'text')
  col: ('value', 'jsonb')
  col: ('created_at', 'timestamp with time zone')
  col: ('updated_at', 'timestamp with time zone')
  col: ('expires_at', 'timestamp with time zone')
  col: ('ttl_minutes', 'integer')
row: ('memory.1', 'user_memory', {'memory': '- Name: Lance\n- Likes: pizza'})
migrations: (3,)
```

- `store`：每一筆 memory 一個 row。
- `store_migrations`：記錄套用過的 migration 版本，`setup()` 靠它判斷哪些 migration 已經跑過。
- `expires_at`、`ttl_minutes`：給 TTL（過期自動刪除）用，本篇沒有啟用，見 <u>Section 7</u>。

---
### 2.3 圖解：namespace 怎麼變成 row

```mermaid
flowchart LR
    A["put(('memory', '1'), 'user_memory', {'memory': '- Name: Lance ...'})"]
    A -->|"namespace tuple 用 '.' 串起來"| P["prefix = 'memory.1'"]
    A -->|"原樣"| K["key = 'user_memory'"]
    A -->|"dict 轉 jsonb"| V["value = {'memory': '- Name: Lance ...'}"]
    P --> ROW["table store 的一個 row"]
    K --> ROW
    V --> ROW
```

- `prefix` 是 `".".join(namespace)`（引自原始碼 `_namespace_to_text`）。
- 這就是 `search(("memory",))` 能用前綴找到 `("memory", "1")` 的原因：查的是 `prefix` 字串的開頭。

**實際的 record**

清空 table 後寫入 3 筆，再查出來：

```python
with PostgresStore.from_conn_string(DB_URL) as store:
    store.put(("memory", "1"), "user_memory", {"memory": "- Name: Lance\n- Likes: pizza"})
    store.put(("memory", "2"), "user_memory", {"memory": "- Name: Amy\n- Likes: sushi"})
    store.put(("profile", "1"), "settings", {"language": "zh-Hant"})

with psycopg.connect(DB_URL) as conn:
    rows = conn.execute("""
        select prefix, key, value::text, created_at::text, updated_at::text, expires_at::text, ttl_minutes
        from store order by created_at
    """).fetchall()
```

table `store` 的內容，一行一個 row：

| `prefix` | `key` | `value` | `created_at` | `updated_at` | `expires_at` | `ttl_minutes` |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| `memory.1` | `user_memory` | `{"memory": "- Name: Lance\n- Likes: pizza"}` | `2026-11-10 15:34:44.601222+08` | `2026-11-10 15:34:44.601222+08` | `NULL` | `NULL` |
| `memory.2` | `user_memory` | `{"memory": "- Name: Amy\n- Likes: sushi"}` | `2026-11-10 15:34:44.601958+08` | `2026-11-10 15:34:44.601958+08` | `NULL` | `NULL` |
| `profile.1` | `settings` | `{"language": "zh-Hant"}` | `2026-11-10 15:34:44.602349+08` | `2026-11-10 15:34:44.602349+08` | `NULL` | `NULL` |

- table 裡沒有 tuple 形式的 namespace，只有 `prefix` 這個字串。
- 第 1、2 行的 `key` 都是 `user_memory`，但 `prefix` 不同，所以是兩個 row：primary key 是 `(prefix, key)`（實測 `store_pkey` 的定義）。
- 第一次寫入時，`created_at` 和 `updated_at` 相同；覆寫後的變化見 <u>Section 3.2</u>。
- `expires_at`、`ttl_minutes` 是 `NULL`，因為沒有啟用 TTL。
- 這 3 筆是 2026-11-10 用相同版本重跑的，所以時間和 <u>Section 1.3</u> 不同。

> **namespace 裡的字串可以有 `.` 嗎？**
>
> 推論：`("a.b", "c")` 和 `("a", "b.c")` 串起來都是 `a.b.c`，存進 table 後無法分辨。本篇未實測 `PostgresStore` 是否會擋下含 `.` 的 label；保險做法是 `user_id` 用 UUID 或數字，不要用 email 之類含 `.` 的字串。

---
### 2.4 被擋了怎麼辦：沒呼叫 setup()

對一個全新的 database 直接 `put()`：

```python
with PostgresStore.from_conn_string(FRESH) as store:
    store.put(("memory", "1"), "user_memory", {"memory": "x"})
```

```text
UndefinedTable : relation "store" does not exist
```

- 修法：在 `put()` 之前跑一次 `store.setup()`。

---
## 3. 同一套 API：put / get / search / delete

### 3.1 為什麼要注意

`PostgresStore` 和 `InMemoryStore` 都實作 `BaseStore`（見 [02-memory-store.md](02-memory-store.md) <u>Section 3</u>），所以 node 的 code 不用改。

但 Postgres 版多了「資料會留下來」這件事，要知道覆寫和刪除時 database 裡實際發生什麼。

---
### 3.2 實測：覆寫、刪除、列出 namespace

接著 <u>Section 1.3</u> 的資料（`- Likes: pizza`），把同一個 key 改成 `pasta`：

```python
ns = ("memory", "1")
with PostgresStore.from_conn_string(DB_URL) as store:
    before = store.get(ns, "user_memory")
    time.sleep(1)
    store.put(ns, "user_memory", {"memory": "- Name: Lance\n- Likes: pasta"})
    after = store.get(ns, "user_memory")
    print("value:", after.value)
    print("created_at same:", before.created_at == after.created_at)
    print("updated_at changed:", before.updated_at, "->", after.updated_at)
    store.put(ns, "tmp", {"x": 1})
    store.delete(ns, "tmp")
    print("after delete:", store.get(ns, "tmp"))
    print("list_namespaces:", store.list_namespaces())
```

```text
value: {'memory': '- Name: Lance\n- Likes: pasta'}
created_at same: True
updated_at changed: 2026-11-06 12:14:10.849313+08:00 -> 2026-11-06 12:14:47.389214+08:00
after delete: None
list_namespaces: [('memory', '1')]
```

- **`put()` 同一個 key 是覆寫（upsert）**：舊的 `pizza` 不見了，不會留歷史版本。
    - `created_at` 保留第一次寫入的時間，只有 `updated_at` 更新。
- **`delete()` 之後 `get()` 回 `None`**，和從來沒存過一樣。
- **`list_namespaces()`** 回傳 tuple 的 list，`tmp` 刪掉後只剩 `('memory', '1')`。

> [!warning] 覆寫不留歷史
> [02-memory-store.md](02-memory-store.md) <u>Section 3</u> 的 `write_memory` 每次都 `put` 同一個 key `"user_memory"`。LLM 摘要時漏掉一條事實，那條事實就從 database 消失，沒有 undo。要保留歷史，就每次用新的 key（例如 `uuid4()`），或改用 [05-trustcall.md](05-trustcall.md) 的 collection 做法。

---
## 4. 用 connection pool 共用連線

### 4.1 為什麼要注意

`from_conn_string` 只開**一條**連線，多個 request 同時讀寫 memory 時要排隊（原因見 [01-checkpointer-and-thread-id.md](../04-persistence/01-checkpointer-and-thread-id.md) <u>Section 6.3</u>）。

production 通常自己建一個 `ConnectionPool`，同時給 app、`PostgresSaver`、`PostgresStore` 用。

問題是：自己建的 pool，**不會**自動帶 `from_conn_string` 那三個參數（<u>Section 2.1</u>）。

---
### 4.2 實測

四種組合，各在「已經 migrate 過」和「全新」的 database 上試：

```python
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from langgraph.store.postgres import PostgresStore

# plain pool
with ConnectionPool(url, max_size=5, open=True) as pool:
    PostgresStore(pool).setup()

# pool + kwargs
kwargs = {"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row}
with ConnectionPool(url, max_size=5, kwargs=kwargs, open=True) as pool:
    PostgresStore(pool).setup()

# single connection without autocommit
with psycopg.connect(url, row_factory=dict_row, prepare_threshold=0) as conn:
    PostgresStore(conn).setup()
```

| 連線方式 | `put` / `get`（已 migrate） | `setup()`（已 migrate） | `setup()`（全新 database） |
| :---- | :---- | :---- | :---- |
| plain `ConnectionPool` | 成功，另一條連線也讀得到 | 成功 | `ActiveSqlTransaction` |
| `ConnectionPool` + `kwargs` | 成功 | 成功 | 成功 |
| 單一連線，沒有 `autocommit` | 未測 | 未測 | `ActiveSqlTransaction` |
| `from_conn_string` | 成功 | 成功 | 成功 |

全新 database 上的 error：

```text
Failed to apply migration 1.
Sql=
-- For faster lookups by prefix
CREATE INDEX CONCURRENTLY IF NOT EXISTS store_prefix_idx ON store USING btree (prefix text_pattern_ops);

Error=CREATE INDEX CONCURRENTLY cannot run inside a transaction block
ActiveSqlTransaction : CREATE INDEX CONCURRENTLY cannot run inside a transaction block
```

- 卡住的是 migration 1 的 `CREATE INDEX CONCURRENTLY`：Postgres 規定它不能在 transaction 裡跑，而沒有 `autocommit` 的連線一定在 transaction 裡。
- plain pool 做 `put` / `get` 沒問題：pool 在你歸還連線時會 commit（推論，依據是另一條連線讀得到 `{'v': 1}`）。

> [!warning] 本地測不出來
> 本地 database 早就 migrate 過，`setup()` 直接跳過所有 migration，plain pool 看起來完全正常。第一次部署到全新的 database 才會在啟動時失敗。

---
### 4.3 判斷流程

```mermaid
flowchart TD
    Q["要給 PostgresStore 什麼連線？"]
    Q -->|"script、notebook、單一 request"| A["from_conn_string(DB_URL)"]
    Q -->|"FastAPI 等多 request 的 app"| B{"自己建 ConnectionPool"}
    B -->|"kwargs 有 autocommit=True"| OK["setup() 和 put / get 都正常"]
    B -->|"沒給 kwargs"| C{"database 已經 migrate 過？"}
    C -->|"是：本地開發機"| D["⚠️ 看起來正常"]
    C -->|"否：全新部署"| E["❌ setup() 報 ActiveSqlTransaction"]
```

- 只要自己建 pool，就一律帶 `kwargs`，不用去判斷 database 狀態。
- 另一個做法（[01-checkpointer-and-thread-id.md](../04-persistence/01-checkpointer-and-thread-id.md) <u>Section 6.1</u>）：pool 不帶 kwargs，`setup()` 另外用一條 `autocommit=True` 的連線跑。

---
### 4.4 怎麼設定

自己建 pool（和 checkpointer 共用時用這個）：

```python
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from langgraph.store.postgres import PostgresStore

kwargs = {"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row}
pool = ConnectionPool(DB_URL, max_size=10, kwargs=kwargs, open=True)

store = PostgresStore(pool)
store.setup()
```

只要 store 自己用 pool（不和別人共用），可以讓 `from_conn_string` 幫你建：

```python
with PostgresStore.from_conn_string(DB_URL, pool_config={"max_size": 10}) as store:
    store.setup()
```

- `pool_config` 有給時，`from_conn_string` 會建 `ConnectionPool`，並自動帶上三個參數（引自原始碼，未實測）。

---
## 5. 放進 graph：跨 thread 讀到同一份 memory

### 5.1 圖解

同一個 `user_id = "42"`，兩個不同的 `thread_id`：

```mermaid
sequenceDiagram
    participant U as user 42
    participant G as graph
    participant S as table store
    participant C as table checkpoints
    U->>G: "thread 1：Hi, my name is Lance"
    G->>S: "call_model：get(('memory','42'))"
    S-->>G: None
    Note over G: "memory seen：No existing memory found."
    G->>S: "write_memory：put prefix='memory.42' {'memory': '- Name: Lance'}"
    G->>C: "thread_id='1' 的 checkpoint（2 則 message）"
    U->>G: "thread 2：What's my name?"
    G->>S: "call_model：get(('memory','42'))"
    S-->>G: "{'memory': '- Name: Lance'}"
    Note over G: "memory seen：- Name: Lance"
    G->>C: "thread_id='2' 的 checkpoint（2 則 message，看不到 thread 1 的對話）"
```

- thread 2 的 checkpoint 只有自己的 2 則 message（short-term 分開），但 `call_model` 從 store 讀到 thread 1 寫的名字（long-term 共用）。
- `checkpoints` 和 `store` 在同一個 database，由同一個 pool 存取。

---
### 5.2 Code

node 和 [02-memory-store.md](02-memory-store.md) <u>Section 3</u> 一樣，type hint 寫 `BaseStore`；只換 compile 時給的 checkpointer 和 store。

```python
import sys
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables.config import RunnableConfig
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.store.base import BaseStore
from langgraph.store.postgres import PostgresStore
from langgraph.checkpoint.postgres import PostgresSaver

DB_URL = sys.argv[1]

def call_model(state: MessagesState, config: RunnableConfig, store: BaseStore):
    user_id = config["configurable"]["user_id"]
    item = store.get(("memory", user_id), "user_memory")
    memory = item.value["memory"] if item else "No existing memory found."
    # 代替 LLM：直接回覆 node 讀到的 memory
    return {"messages": AIMessage(content=f"[memory seen] {memory!r}")}

def write_memory(state: MessagesState, config: RunnableConfig, store: BaseStore):
    user_id = config["configurable"]["user_id"]
    last_human = [m for m in state["messages"] if isinstance(m, HumanMessage)][-1].content
    # 代替 LLM 萃取事實：看到 "my name is" 才寫入
    if "my name is" in last_human:
        store.put(("memory", user_id), "user_memory", {"memory": "- Name: Lance"})

builder = StateGraph(MessagesState)
builder.add_node("call_model", call_model)
builder.add_node("write_memory", write_memory)
builder.add_edge(START, "call_model")
builder.add_edge("call_model", "write_memory")
builder.add_edge("write_memory", END)

kwargs = {"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row}
with ConnectionPool(DB_URL, max_size=10, kwargs=kwargs, open=True) as pool:
    # 同一個 pool 給 checkpointer（short-term）和 store（long-term）
    checkpointer = PostgresSaver(pool)
    store = PostgresStore(pool)
    checkpointer.setup()
    store.setup()

    graph = builder.compile(checkpointer=checkpointer, store=store)
    for thread_id, text in [("1", "Hi, my name is Lance"), ("2", "What's my name?")]:
        config = {"configurable": {"thread_id": thread_id, "user_id": "42"}}
        out = graph.invoke({"messages": [HumanMessage(content=text)]}, config)
        print(f"thread {thread_id} | {text!r} -> {out['messages'][-1].content}")
        print(f"  messages in thread {thread_id}: {len(out['messages'])}")
    with pool.connection() as conn:
        print("store rows for user 42:", conn.execute("select prefix, key, value from store where prefix='memory.42'").fetchall())
        print("checkpoint threads:", conn.execute("select distinct thread_id from checkpoints order by 1").fetchall())
```

---
### 5.3 實測

```text
thread 1 | 'Hi, my name is Lance' -> [memory seen] 'No existing memory found.'
  messages in thread 1: 2
thread 2 | "What's my name?" -> [memory seen] '- Name: Lance'
  messages in thread 2: 2
store rows for user 42: [{'prefix': 'memory.42', 'key': 'user_memory', 'value': {'memory': '- Name: Lance'}}]
checkpoint threads: [{'thread_id': '1'}, {'thread_id': '2'}]
```

跑完後 database 裡的 table：

```text
['checkpoint_blobs', 'checkpoint_migrations', 'checkpoint_writes', 'checkpoints', 'store', 'store_migrations']
```

- 前 4 張是 `PostgresSaver.setup()` 建的，後 2 張是 `PostgresStore.setup()` 建的；兩者各自管自己的 migration，互不影響。
- 因為 pool 帶了 `row_factory=dict_row`，自己的 query 拿到的也是 dict（`{'prefix': ...}`），不是 <u>Section 2.2</u> 那種 tuple。

---
## 6. Async 版：AsyncPostgresStore

FastAPI 的 async endpoint 裡要用 async 版，理由和 [04-async-checkpointer.md](../04-persistence/04-async-checkpointer.md) 一樣：等 database 時不要擋住 event loop。

```python
import sys, asyncio
from langgraph.store.postgres import AsyncPostgresStore

DB_URL = sys.argv[1]

async def main():
    async with AsyncPostgresStore.from_conn_string(DB_URL) as store:
        await store.setup()
        item = await store.aget(("memory", "1"), "user_memory")
        print("aget:", item.value)
        # filter：只回傳 value 裡欄位完全相等的 item
        res = await store.asearch(("memory",), filter={"memory": "- Name: Lance\n- Likes: pasta"})
        print("asearch with filter:", [(tuple(i.namespace), i.key) for i in res])

asyncio.run(main())
```

```text
aget: {'memory': '- Name: Lance\n- Likes: pasta'}
asearch with filter: [(('memory', '1'), 'user_memory')]
```

- 讀到的是 <u>Section 3.2</u> 覆寫後的 `pasta` 版本：sync 和 async 版共用同一張 `store` table。
- method 名稱：`aget` / `aput` / `asearch` / `adelete`；`setup()` 也要 `await`。
- 自己建 pool 時用 `psycopg_pool.AsyncConnectionPool`，`kwargs` 的規則和 <u>Section 4</u> 相同（推論，未實測 async pool）。

---
## 7. 限制與未實測的部分

- **Semantic search（`index=`）**：`PostgresStore` 可以傳 `index={"dims": ..., "embed": ..., "fields": [...]}`，讓 `search(query=...)` 依 embedding 相似度排序；需要 Postgres 裝 `pgvector` extension。
    - 實測結果不確定：embedded Postgres 在 `setup()` 建 vector 相關 table 時 server crash（`server closed the connection unexpectedly`），是測試環境的問題還是設定問題無法判斷，所以本篇不下結論。
- **TTL（`ttl=`）**：`store` table 有 `expires_at`、`ttl_minutes` 欄位（<u>Section 2.2</u> 實測），`PostgresStore` 也有 `sweep_ttl()` method；過期刪除的實際行為未實測。
- **`pipeline=True`**：`from_conn_string` 的參數，用 psycopg pipeline mode 批次送 SQL；未實測。
- **在 deployment 環境**（`langgraph dev` / LangGraph Platform）：platform 自己提供 Postgres store，不用自己建，見 [06-host-stores.md](../09-deployment/06-host-stores.md)。
