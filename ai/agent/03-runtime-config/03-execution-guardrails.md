---
tags: [langgraph, agent, python, config, recursion-limit]
created: 2026-08-17
updated: 2026-10-28
---
# Execution Guardrails 與控制

---
## 1. 用 `recursion_limit` 防止無限 loop

### 1.1 為什麼要注意

LangGraph 裡，node route 回前一個 node 就形成 cycle（例如 `LLM -> Tool -> LLM -> Tool`）。

- LLM 遇到非預期輸出、或解析不了 tool response 時，可能進入失控 loop。
- 結果是燒光預算和 API rate limit。

```
Superstep 1        Superstep 2        Superstep 25              Superstep 26
[ Chatbot ] ──> [ ToolNode ] ... ──> [ ToolNode ] ──> [ GraphRecursionError!
                                    (recursion_limit=25 reached)   (Execution Hard Stopped) ]
```

- step 怎麼計數見 [02-dynamic-runtime-injection.md](02-dynamic-runtime-injection.md) <u>Section 2</u>。

---
### 1.2 怎麼設定

```python
from langgraph.errors import GraphRecursionError

# Default limit is 25 steps if omitted. You can override it via config:
guardrail_config = {
    "configurable": {"thread_id": "session_404"},
    "recursion_limit": 10  # Maximum 10 node steps allowed
}

try:
    app.invoke({"messages": [("user", "Keep searching until you find exact match")]}, config=guardrail_config)
except GraphRecursionError:
    print("⭕ Execution stopped: recursion_limit (10 steps) reached safely!")
```

---
## 2. 傳 config 副本給其他 Runnable，不改動原本的 config

`config` 是傳給 node 的標準 Python dict，所以可以：

- 做一份 shallow copy
- 修改它
- 傳給下游的 child runnable（LLM、subgraph、tool）

---
### 2.1 直接改 config（in-place）會壞掉什麼

**① 後面的 node 繼承了被改過的設定**

graph 裡在 Node A *之後*執行的 node，會意外繼承 Node A 改過的設定，而不是原本全域的 graph config。

```
[ Global Config: temperature=0.7 ]
              |
              ▼
      +--------------+
      |    Node A    | ───> Directly mutates config["configurable"]["temperature"] = 0.0
      +--------------+
              |
              ▼
      +--------------+
      |    Node B    | ───> ✗ EXPECTS 0.7, BUT RECEIVES 0.0!
      +--------------+
```

**② 平行分支的 race condition**

**③ 汙染 tracing 和 metadata**

- 直接修改（例如呼叫 `config["tags"].append("my-tag")`）會在 parent graph run 剩下的時間裡，永久改變 telemetry payload。
- 結果是扭曲 LangSmith trace 或 log 視覺化工具。
