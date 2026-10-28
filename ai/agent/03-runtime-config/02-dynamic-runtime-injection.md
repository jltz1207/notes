---
tags: [langgraph, agent, python, config, runtime]
created: 2026-08-17
updated: 2026-10-28
---
# Dynamic Runtime Injection

`config` 裡的欄位分三個時間點被填進去。

---
## 1. 欄位注入的時間軸

```
  [ 1. BEFORE EXECUTION ]
  - User calls app.invoke(..., config={...})
  - Initial fields set: thread_id, user_id, tags, recursion_limit
              |
              ▼
 [ 2. AT STEP ENTRY (Engine) ]
 - Engine generates fresh step config
 - Auto-injects: run_id, langgraph_step, langgraph_node, langgraph_triggers
              |
              ▼
 [ 3. INSIDE NODE/SUBGRAPH (Node) ]
 - You patch config copy before passing to child tools/LLMs
 - Appends: custom tags, child run_name, overrides
```

- 第 3 階段（在 node 裡改 config 副本再往下傳）見 [03-execution-guardrails.md](03-execution-guardrails.md) <u>Section 2</u>。

---
## 2. Phase 1：執行開始前

```python
# Phase 1: User populates initial fields before firing the graph
user_config = {
    "configurable": {"thread_id": "thread_123", "user_id": "usr_789"},
    "tags": ["v2-agent"],
    "recursion_limit": 30
}

app.invoke(input_data, config=user_config)
```

User 在這個階段填的欄位：
- **自訂 `configurable` key**：`user_id`、`tenant_id`、`model_name`。
- **`tags`**（例如 `["production", "support-bot"]`）：
  - 直接傳給 LangSmith 這類 observability 平台。
  - 讓你能在上千次 graph run 之間過濾、分組、分析 telemetry 資料。
- **`recursion_limit`**（例如 `50`）：
  - 一次 graph run 在被強制停止前，最多能執行幾個 node step 的硬上限。
  - 預設：25。

> **`recursion_limit` 怎麼計數**：把它想成 state 變化的 step counter。
> - **Node 執行**：每個 node 執行並回傳新的 state / update，就消耗 counter 的 1 step。
> - **重複的 node（loop）**：Node A route 到 Node B、B 又 route 回 A，每次造訪 A 或 B 都 +1。
> - **平行執行（superstep）**：graph 在同一個 step 裡平行執行多個 node（一個 superstep），整批通常只算 1 step。

---
## 3. Phase 2：進入每個 step 時（engine 自動注入）

```
Previous Node Finishes
      |
      ▼
[ ENGINE INTERCEPTION (Between Steps) ]
1. Engine looks at which node is about to run.
2. Engine updates 'metadata' values:
   • Increments 'langgraph_step' (+1)
   • Sets 'langgraph_node' = name of the entering node
   • Sets 'langgraph_triggers' = node(s) that just completed
      |
      ▼
[ NODE ENTRY ]
The target node receives this updated config as its argument!
```

---
### 3.1 config dict 實際長相

```python
# Print payload inside your node: pprint(config)
{
    # ------------------------------------------------
    # 1. USER-DEFINED (Phase 1: Your Business Parameters & Controls)
    # ------------------------------------------------
    'configurable': {
        'thread_id': 'chat_session_2026_07_21',
        'user_id': 'usr_98765',
        'org_id': 'tenant_acme_corp',
        'model_name': 'gpt-4o',
        'temperature': 0.2,
        'language': 'Japanese',
        'system_persona': 'technical_support_agent',
        # Engine adds step pointers inside configurable for checkpointer access
        'checkpoint_ns': '',
        'checkpoint_id': '1ef4f797-8335-6428-8001-8a1503f9b075'
    },
    'tags': ['tenant:acme_corp', 'env:production', 'agent:v2'],
    'recursion_limit': 30,
    'run_name': 'CustomerSupportDynamicRun',

    # ------------------------------------------------
    # 2. ENGINE AUTO-INJECTED (Phase 2: Injected at Step Entry)
    # ------------------------------------------------
    'run_id': UUID('a1b2c3d4-e5f6-7890-abcd-1234567890ab'),

    'metadata': {
        # Your custom Phase 1 metadata
        'user_role': 'enterprise_admin',
        'client_app': 'mobile_ios',

        # Engine-injected runtime tracking fields
        'langgraph_step': 2,
        'langgraph_node': 'support_agent_node',
        'langgraph_triggers': ['router_node'],
        'langgraph_path': ('__start__', 'router_node', 'support_agent_node'),
        'checkpoint_ns': ''
    },

    # Engine merges user callbacks with internal tracing/streaming managers
    'callbacks': <langchain_core.callbacks.manager.CallbackManager object at 0x7f9a12bc4f10>
}
```

---
### 3.2 在 code 裡看欄位怎麼變

```python
# 2. Node A (Simulates an LLM generating a tool request)
def llm_node_a(state: GraphState, config: RunnableConfig):
    print("\n================ [ SUPERSTEP 1: Executing llm_node_a ] ================")
    metadata = config.get("metadata", {})

    # Let's inspect what the engine injected into config for this step!
    print(f"Step Number (langgraph_step):      {metadata.get('langgraph_step')}")
    print(f"Active Node (langgraph_node):       {metadata.get('langgraph_node')}")
    print(f"Triggered By (langgraph_triggers): {metadata.get('langgraph_triggers')}")
    print(f"Unique Run ID (run_id):             {config.get('run_id')}")

    return {"messages": ["Calling search tool..."]}

# 3. Node B (Simulates a Tool executing the request)
def tool_node(state: GraphState, config: RunnableConfig):
    print("\n================ [ SUPERSTEP 2: Executing tool_node ] ================")
    metadata = config.get("metadata", {})

    # Notice how the engine automatically updated the metadata fields for Superstep 2!
    print(f"Step Number (langgraph_step):      {metadata.get('langgraph_step')}")
    print(f"Active Node (langgraph_node):       {metadata.get('langgraph_node')}")
    print(f"Triggered By (langgraph_triggers): {metadata.get('langgraph_triggers')}")
    print(f"Unique Run ID (run_id):             {config.get('run_id')}")

    return {"messages": ["Tool returned result."]}
```

```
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
- **在你的 code 裡（Phase 1）**：你傳的是 handler instance 的 `list`（`[HandlerA(), HandlerB()]`）。
- **在 node 執行時（Phase 2）**：LangGraph 已經把這個 list 處理、包成一個活的 **`CallbackManager`** instance。

在 node 裡 print 或檢查 `config["callbacks"]`，會同時包含：
1. **你明確傳進** `config["callbacks"]` 的自訂 handler（User-defined）。
2. LangGraph 為了自己的功能**自動注入**的內部 handler（Engine-injected，例如 LangSmith）。

```
+---------------------------------------------------+
| USER INVOCATION                                    |
| app.stream(..., config={"callbacks": [MyUserHandler]})|
+---------------------------------------------------+
                     |
                     v
+---------------------------------------------------+
| PREGEL STEP PREPARATION (Phase 2)                  |
| Merges callbacks into one list:                    |
| config["callbacks"] = [                            |
|     MyUserHandler,        <-- User Defined          |
|     LangChainTracer,      <-- Auto-Injected Trace    |
|     StreamMessagesHandler <-- Auto-Injected Stream   |
| ]                                                   |
+---------------------------------------------------+
                     |
                     v
+---------------------------------------------------+
| YOUR NODE FUNCTION                                 |
| model.invoke(state["messages"], config=config)     |
|   └─> LLM triggers ALL handlers in config["callbacks"]|
+---------------------------------------------------+
```
