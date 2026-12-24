---
title: Execution Guardrails 與控制
aliases: [recursion_limit, execution guardrails, GraphRecursionError]
tags: [langgraph, agent, python, config, recursion-limit]
created: 2026-08-17
related: ["[[02-dynamic-runtime-injection]]"]
updated: 2026-10-29
---
# Execution Guardrails 與控制

## 1. 用 `recursion_limit` 防止無限 loop

### 1.1 為什麼要注意

LangGraph 裡，node route 回前一個 node 就形成 cycle（例如 `LLM -> Tool -> LLM -> Tool`）。

- LLM 遇到非預期輸出、或解析不了 tool response 時，可能進入失控 loop。
- 結果是燒光預算和 API rate limit。

```mermaid
flowchart LR
    S1["Superstep 1<br>Chatbot"]
    S2["Superstep 2<br>ToolNode"]
    SN["Superstep 3–24<br>Chatbot 與 ToolNode 輪流"]
    S25["Superstep 25<br>ToolNode"]
    ERR["Superstep 26<br>GraphRecursionError<br>執行被強制停止"]
    S1 --> S2
    S2 -->|"route 回 Chatbot"| SN
    SN --> S25
    S25 ==>|"已達 recursion_limit=25"| ERR
    classDef stop fill:#fdd,stroke:#c00,color:#900
    class ERR stop
```

- 每個 superstep 消耗 1 step；預設上限 25，第 26 步不會執行，而是丟出 `GraphRecursionError`（示意，未實測）。
- 停下來的原因是步數到頂，不是任務完成；要自己 catch 這個 error，見 <u>Section 1.2</u>。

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
### 2.1 為什麼不能直接改 config（in-place）

**① 後面的 node 繼承了被改過的設定**

graph 裡在 Node A *之後*執行的 node，會意外繼承 Node A 改過的設定，而不是原本全域的 graph config。

```mermaid
flowchart TD
    subgraph BAD["❌ 直接改 config（in-place）"]
        G1["全域 config<br>temperature=0.7"]
        A1["Node A<br>config['configurable']['temperature'] = 0.0"]
        B1["Node B<br>預期 0.7，實際收到 0.0"]
        G1 --> A1
        A1 ==>|"改到的是同一份 dict"| B1
    end
    subgraph GOOD["✅ 改副本再傳下去（推論，未實測）"]
        G2["全域 config<br>temperature=0.7"]
        A2["Node A<br>複製一份，副本設 temperature=0.0"]
        C2["Node A 的 LLM<br>收到 0.0"]
        B2["Node B<br>收到 0.7"]
        G2 --> A2
        A2 -->|"只傳副本"| C2
        A2 ==>|"原本的 config 沒被動到"| B2
    end
    classDef bad fill:#fdd,stroke:#c00,color:#900
    classDef good fill:#dfd,stroke:#090,color:#060
    class B1 bad
    class B2 good
```

- 左右兩邊輸入相同（全域 `temperature=0.7`），差別只在 Node A 改的是原本的 dict 還是副本。
- 右半邊是依本節標題「傳 config 副本」畫的修正做法；本篇目前沒有對應的 code 範例。
- 注意 `configurable` 是巢狀 dict：shallow copy 後改 `copy["configurable"]["temperature"]`，仍會改到原本那份（推論，未實測），要連 `configurable` 一起複製。

**② 平行分支的 race condition**

**③ 汙染 tracing 和 metadata**

- 直接修改（例如呼叫 `config["tags"].append("my-tag")`）會在 parent graph run 剩下的時間裡，永久改變 telemetry payload。
- 結果是扭曲 LangSmith trace 或 log 視覺化工具。
