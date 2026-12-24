---
title: Dynamic Runtime Injection（執行期動態注入）
aliases: [dynamic runtime injection, runtime context]
tags: [langgraph, agent, python, config, runtime]
created: 2026-08-17
related: ["[[03-execution-guardrails]]", "[[01-config-basics]]"]
updated: 2026-10-29
---
# Dynamic Runtime Injection（執行期動態注入）

`config` 裡的欄位分三個時間點被填進去。

---
## 1. 欄位注入的時間軸

```mermaid
flowchart TD
    subgraph P1["① 執行開始前（使用者）"]
        A["app.invoke(input_data, config=user_config)"]
        A1["thread_id: thread_123<br>user_id: usr_789<br>tags: v2-agent<br>recursion_limit: 30"]
        A --- A1
    end
    subgraph P2["② 每個 step 開始時（Engine）"]
        B["Engine 為 llm_node_a 產生新的 step config"]
        B1["run_id: c8a5a41d-...<br>langgraph_step: 1<br>langgraph_node: llm_node_a<br>langgraph_triggers: __start__"]
        B --- B1
    end
    subgraph P3["③ 在 node / subgraph 裡面（Node）"]
        C["複製 config、改副本"]
        C1["追加 tags、子呼叫的 run_name、覆寫值（示意）"]
        D["傳給下游 tool / LLM"]
        C --- C1
        C1 --> D
    end
    P1 ==>|"使用者給的欄位原樣保留"| P2
    P2 ==>|"node 收到注入後的 config"| P3
```

- 三個階段由三個不同角色寫入：①使用者、②Engine、③你在 node 裡的 code。
- ①、② 的值取自本篇 <u>Section 2</u> 的 `user_config` 和 <u>Section 3.2</u> 的實際輸出；③ 是示意，沒有對應的輸出。
- ③ 改的是**副本**，不會影響其他 node 收到的 config。

- 第 3 階段（在 node 裡改 config 副本再往下傳）見 [03-execution-guardrails.md](03-execution-guardrails.md) <u>Section 2</u>。

---
## 2. 階段 1：執行開始前

```python
# 階段 1：使用者在啟動 graph 之前填好初始欄位
user_config = {
    "configurable": {"thread_id": "thread_123", "user_id": "usr_789"},
    "tags": ["v2-agent"],
    "recursion_limit": 30
}

app.invoke(input_data, config=user_config)
```

使用者在這個階段填的欄位：
- **自訂 `configurable` key**：`user_id`、`tenant_id`、`model_name`。
- **`tags`**（例如 `["production", "support-bot"]`）：
  - 直接傳給 LangSmith 這類 observability（可觀測性）平台。
  - 讓你能在上千次 graph run 之間過濾、分組、分析 telemetry 資料。
- **`recursion_limit`**（例如 `50`）：
  - 一次 graph run 在被強制停止前，最多能執行幾個 node step 的硬上限。
  - 預設：25。

<br/>

> **`recursion_limit` 怎麼計數**：把它想成 state 變化的 step counter。
> - **Node 執行**：每個 node 執行並回傳新的 state / update，就消耗 counter 的 1 step。
> - **重複的 node（loop）**：Node A route 到 Node B、B 又 route 回 A，每次造訪 A 或 B 都 +1。
> - **平行執行（superstep）**：graph 在同一個 step 裡平行執行多個 node（一個 superstep），整批通常只算 1 step。

---
## 3. 階段 2：進入每個 step 時（Engine 自動注入）

```mermaid
flowchart TD
    A["llm_node_a 執行完畢（superstep 1）<br>寫入 messages: Calling search tool..."]
    subgraph E["Engine 攔截（兩個 step 之間）"]
        E1["① 查看下一個要執行的 node：tool_node"]
        E2["② 更新 metadata"]
        E3["langgraph_step: 1 → 2"]
        E4["langgraph_node: llm_node_a → tool_node"]
        E5["langgraph_triggers: __start__ → llm_node_a"]
        E1 --> E2
        E2 --> E3
        E2 --> E4
        E2 --> E5
    end
    R["run_id: c8a5a41d-...<br>不變"]
    N["③ 進入 tool_node（superstep 2）<br>config 參數就是更新後的版本"]
    A ==> E1
    E3 ==> N
    E4 ==> N
    E5 ==> N
    R -.->|"整次 run 共用"| N
```

- 每個箭頭左邊是 superstep 1 的值、右邊是 superstep 2 的值，都和 <u>Section 3.2</u> 的實際輸出一致。
- `run_id` 是唯一不變的欄位：它在 `.invoke()` 開始時就建立，整次執行共用。

---
### 3.1 config dict 實際長相

```python
# 在 node 裡印出來：pprint(config)
{
    # ------------------------------------------------
    # 1. 使用者自訂（階段 1：你的業務參數與控制項）
    # ------------------------------------------------
    'configurable': {
        'thread_id': 'chat_session_2026_07_21',
        'user_id': 'usr_98765',
        'org_id': 'tenant_acme_corp',
        'model_name': 'gpt-4o',
        'temperature': 0.2,
        'language': 'Japanese',
        'system_persona': 'technical_support_agent',
        # Engine 在 configurable 裡加上 step 指標，讓 checkpointer 讀取
        'checkpoint_ns': '',
        'checkpoint_id': '1ef4f797-8335-6428-8001-8a1503f9b075'
    },
    'tags': ['tenant:acme_corp', 'env:production', 'agent:v2'],
    'recursion_limit': 30,
    'run_name': 'CustomerSupportDynamicRun',

    # ------------------------------------------------
    # 2. Engine 自動注入（階段 2：在 step 開始時注入）
    # ------------------------------------------------
    'run_id': UUID('a1b2c3d4-e5f6-7890-abcd-1234567890ab'),

    'metadata': {
        # 你在階段 1 自訂的 metadata
        'user_role': 'enterprise_admin',
        'client_app': 'mobile_ios',

        # Engine 注入的執行追蹤欄位
        'langgraph_step': 2,
        'langgraph_node': 'support_agent_node',
        'langgraph_triggers': ['router_node'],
        'langgraph_path': ('__start__', 'router_node', 'support_agent_node'),
        'checkpoint_ns': ''
    },

    # Engine 把使用者的 callbacks 和內部的 tracing / streaming manager 合併
    'callbacks': <langchain_core.callbacks.manager.CallbackManager object at 0x7f9a12bc4f10>
}
```

---
### 3.2 在 code 裡看欄位怎麼變

```python
# 2. Node A（模擬 LLM 產生 tool request）
def llm_node_a(state: GraphState, config: RunnableConfig):
    print("\n================ [ SUPERSTEP 1: Executing llm_node_a ] ================")
    metadata = config.get("metadata", {})

    # 看看 engine 在這個 step 往 config 注入了什麼
    print(f"Step Number (langgraph_step):      {metadata.get('langgraph_step')}")
    print(f"Active Node (langgraph_node):       {metadata.get('langgraph_node')}")
    print(f"Triggered By (langgraph_triggers): {metadata.get('langgraph_triggers')}")
    print(f"Unique Run ID (run_id):             {config.get('run_id')}")

    return {"messages": ["Calling search tool..."]}

# 3. Node B（模擬 tool 執行這個 request）
def tool_node(state: GraphState, config: RunnableConfig):
    print("\n================ [ SUPERSTEP 2: Executing tool_node ] ================")
    metadata = config.get("metadata", {})

    # 注意 engine 在 superstep 2 自動更新了 metadata 欄位
    print(f"Step Number (langgraph_step):      {metadata.get('langgraph_step')}")
    print(f"Active Node (langgraph_node):       {metadata.get('langgraph_node')}")
    print(f"Triggered By (langgraph_triggers): {metadata.get('langgraph_triggers')}")
    print(f"Unique Run ID (run_id):             {config.get('run_id')}")

    return {"messages": ["Tool returned result."]}
```

```text
================ [ SUPERSTEP 1: Executing llm_node_a ] ================
Step Number (langgraph_step):      1
Active Node (langgraph_node):       llm_node_a
Triggered By (langgraph_triggers): ['__start__']
Unique Run ID (run_id):             c8a5a41d-3b2e-4123-9f81-5d612e4f0a92

================ [ SUPERSTEP 2: Executing tool_node ] ================
Step Number (langgraph_step):      2
Active Node (langgraph_node):       tool_node
Triggered By (langgraph_triggers): ['llm_node_a']
Unique Run ID (run_id):             c8a5a41d-3b2e-4123-9f81-5d612e4f0a92
```

- 上面是程式的輸出，`print` 裡的字串照原樣保留英文。

---
### 3.3 每個注入欄位的意義

**`run_id`**
- 用標準系統產生方式建立的全新 `UUIDv4`。
- 在 `.invoke()` 呼叫的最一開始就建立，整次 graph 執行期間保持不變。

> 上面輸出裡兩個 superstep 的 `run_id` 都是 `c8a5a41d-...`。

**`langgraph_step`**
- 整數 counter，從 `0` 開始（或從 checkpoint 還原的 step 開始），每完成一個 superstep 就 +1。
- 不管執行的是哪個 node 都會加。
- Engine 機制：
  - **Step 0**：初始 state 驗證，執行入口 node（`START`）。
  - **Step 1**：執行被 Step 0 輸出觸發的下游 node。
  - **Step N**：持續遞增，直到碰到 `END` 或 `recursion_limit`。

**`metadata.langgraph_node`**
- 設成目前正在執行的目標 node。
- 平行分支裡，多個 node 在同一個 superstep 同時跑時，每個並行的 node task 都會收到一份 `config` 副本，`langgraph_node` 明確綁成**它自己的名字**。

> 兩個 node 平行執行時，不會共用或汙染彼此的執行 context。

**`metadata.langgraph_triggers`**
- 一個 string list，裝的是在*前一個* superstep 寫入 graph state、導致目前 node 被執行的 node 名稱（或 channel event）。
- Engine 機制：Pregel 用 channel-based 的 publish-subscribe 模型。
  1. `llm_node_a` 完成，寫入一則新的 `AIMessage` 到 state。
  2. 系統記下寫入者是 `llm_node_a`。
  3. route 到下一個 node（`tools`）時，Pregel 注入 `"langgraph_triggers": ["llm_node_a"]`。

**`callbacks`**
- **在你的 code 裡（階段 1）**：你傳的是 handler instance 的 `list`（`[HandlerA(), HandlerB()]`）。
- **在 node 執行時（階段 2）**：LangGraph 已經把這個 list 處理、包成一個活的 **`CallbackManager`** instance。

在 node 裡 print 或檢查 `config["callbacks"]`，會同時包含：
1. **你明確傳進** `config["callbacks"]` 的自訂 handler（使用者自訂）。
2. LangGraph 為了自己的功能**自動注入**的內部 handler（Engine 注入，例如 LangSmith）。

```mermaid
flowchart TD
    U["① 使用者呼叫<br>app.stream(..., config=callbacks: MyUserHandler)"]
    subgraph M["② Pregel 準備 step（階段 2）：合併成一個 list"]
        H1["MyUserHandler<br>使用者自訂"]
        H2["LangChainTracer<br>自動注入：tracing"]
        H3["StreamMessagesHandler<br>自動注入：streaming"]
    end
    N["③ 你的 node function<br>model.invoke(state['messages'], config=config)"]
    L["LLM 執行"]
    U ==>|"只傳了 1 個 handler"| M
    M ==>|"node 收到 3 個 handler"| N
    N --> L
    L -->|"觸發"| H1
    L -->|"觸發"| H2
    L -->|"觸發"| H3
```

- 你只傳了 1 個 handler，node 拿到的 `config["callbacks"]` 卻有 3 個：另外 2 個是 LangGraph 自動加的。
- `model.invoke` 有傳 `config=config`，LLM 才會觸發這 3 個 handler；沒傳的話，tracing 和 streaming 都收不到這次呼叫（見 [01-config-basics.md](01-config-basics.md) <u>Section 5</u>）。
