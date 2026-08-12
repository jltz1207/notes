# dynamic runtime injection

## Dynamic Runtime Injection

### The Field injection Timeline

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

\- \- \- \- \- \- \-

### Phase 1: Before Execution Begins 

```python
# Phase 1: User populates initial fields before firing the graph
user_config = {
    "configurable": {"thread_id": "thread_123", "user_id": "usr_789"},
    "tags": ["v2-agent"],
    "recursion_limit": 30
}

app.invoke(input_data, config=user_config)
```

- custom configurable keys: `user_id`, `tenant_id`, `model_name`   
- `tags` (e.g., `["production", "support-bot"]`)   
* Tags are passed directly to observability platforms like **LangSmith**. They allow you to filter, group, and analyze telemetry data across thousands of graph runs   
- `recursion_limit` (e.g., `50`)   
* Sets a hard upper limit on the total number of node execution steps a single graph run can take before forcing a stop.   
* default: 25


| Think of `recursion_limit` as a step counter for state changes: Node Executions: Every time a node executes and returns a new state/update, it consumes 1 step from the counter. Repeated Nodes (Loops): If Node A routes to Node B, and Node B routes back to Node A in a loop, each visit to Node A or B increments the count by 1\. Parallel Execution (Supersteps): If your graph executes multiple nodes in parallel during a single step (a superstep), that entire batch usually counts as 1 step towards the limit.  |
| :---- |


  
\- \- \- \- \- \- \- \- \- \- \- \- \-

### Phase 2: At Step Entry (Engine Auto-Injection) 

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

#### Demo Dictionary object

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

#### Updated Field in Code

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

- run\_id  
* created as a fresh `UUIDv4` using standard system generation.  
* it is established at the very beginning of the `.invoke()` call and stays constant to represent the entire graph execution. 

- langgraph\_step   
* An integer counter starting at `0` (or the step restored from a checkpoint) that increments by `1` with each completed superstep   
* whatever execute any node

**Engine Mechanics:**

- **Step 0:** Initial state validation and execution of entry nodes (`START`).
- **Step 1:** Execution of downstream nodes triggered by Step 0 outputs.
- **Step N:** Increments continuously until execution hits `END` or hits `recursion_limit`.

- metadata.langgraph\_node   
* set to the Active Execution Target 

In parallel execution branches where multiple nodes run simultaneously during the same superstep, each concurrent node task receives a `config` copy where `langgraph_node` is explicitly bound to **its own name**. This guarantees that if two nodes execute in parallel, they don't share or pollute each other's execution context.

- metadata.langgraph\_triggers   
* A list of strings containing the name(s) of the node(s) or channel events that wrote data to the graph state in the *previous* superstep, causing the current node to run. 

**Engine Mechanics:** Pregel uses a channel-based publish-subscribe model:

1. `llm_node_a` completes and writes a new `AIMessage` to the state.
2. The system notes that `llm_node_a` was the writer.
3. When routing to the next node (`tools`), Pregel injects `"langgraph_triggers": ["llm_node_a"]`.

- callbacks  
* **In your code (Phase 1):** You pass a `list` of handler instances (`[HandlerA(), HandlerB()]`).  
* **Inside node execution (Phase 2):** LangGraph has processed and wrapped that list into a live **`CallbackManager`** instance.

When you print or inspect `config["callbacks"]` inside a node, it contains **both**:

1. Any custom handlers **you explicitly passed** in `config["callbacks"]` (User-defined).
2. The internal system handlers **LangGraph automatically injected** for its own features (Engine-injected, e.g. langsmith).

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
