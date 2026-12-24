---
title: Time Travel
aliases: [time travel, replay, fork, checkpoint_id]
tags: [langgraph, agent, python, checkpointer, time-travel, update-state]
created: 2026-08-17
related: ["[[01-static-breakpoints]]", "[[05-host-time-travel-and-runs]]", "[[02-get-state]]", "[[04-async-checkpointer]]"]
updated: 2026-10-28
---
# Time Travel

## 1. 概念

把 AI 的執行歷史當成 Git repository：可以倒帶、修正錯誤。

- graph 每完成一個 step，就有一份「snapshot」存進 database。
- Time travel 就只是**載入某個較舊的 snapshot**，而不是最新的那個。

對應到 Git：
- **Checkpoint** 是 `commit`：存著當下所有變數（messages、counts、status）的確切 state。
- **Thread** 是 `branch`。
- **Time Travel** 是 `git checkout [commit_hash]`。

Checkpointer 在每個 node 執行完都存一個 snapshot，於是形成一條由 `checkpoint_id` 串成的 timeline。

Time travel 的流程：
1. 看 timeline（歷史）。
2. 找出錯誤發生*之前*那一刻的 `checkpoint_id`。
3. 把那個 ID 傳回 graph。

---
## 2. Checkpoint 的屬性

**`checkpoint_id`**
- 一個代表時間點的 UUID。
- 指向某個特定的時間格。

**`checkpoint_ns`**
- namespace pointer。
- 告訴系統建立這個 checkpoint 時，是哪個 sub-agent 在說話：
  - main routing graph 在執行時，namespace 是空的：`""`。
  - main graph 把控制權交給專門的 `Billing_Agent` sub-graph 時，namespace 變成追蹤那條路徑：`"Billing_Agent"`。
  - Billing Agent 再呼叫更深一層的 `Invoice_Validator` sub-graph 時，namespace 像目錄樹一樣疊起來：`"Billing_Agent:Invoice_Validator"`。

---
## 3. 兩種 time travel

**A. Replaying（稽核）**

你想看 10 步對話裡，agent 在第 3 步到底在「想」什麼。
- **怎麼做**：用 `graph.get_state_history(config)` 拿到所有過去 checkpoint 的 list。
- **為什麼**：很適合 debug。agent 在第 10 步犯錯時，可以回到第 2 步，看原始計畫是不是就有問題。

**B. Forking（「如果當初…」情境）**

你想回到過去某一點、改掉 state，然後開一條**新的 timeline**。
1. 找出想修改的那個時間點的 `checkpoint_id`。
2. 用 `graph.update_state(config, {"key": "new_value"}, as_node="some_node")`。
3. 這會建立一個從舊 checkpoint 分岔出去的**新 checkpoint**。
4. 呼叫 `graph.invoke(None, config)`，從新分支繼續執行。

---
## 4. Code

### 4.1 查看歷史

```python
# This returns an iterator of all past states
for state in graph.get_state_history(config):
    print(f"Node: {state.next} | Checkpoint: {state.config['configurable']['checkpoint_id']}")
    print(f"State Values: {state.values}")
    print("-" * 20)
```

---
### 4.2 拿歷史，然後倒帶重播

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

---
### 4.3 從過去分岔（rewind + 修改）

```python
# 1. Grab a specific old config from history
old_config = list(graph.get_state_history(config))[3].config

# 2. Update that specific moment in time
graph.update_state(old_config, {"messages": [HumanMessage(content="Change of plans!")]})

# 3. Resume from THAT moment
# LangGraph knows to follow the new branch
graph.invoke(None, old_config)
```

`old_config` 的內容長這樣：

```json
{
    "configurable": {
        "thread_id": "lance_session_123",
        "checkpoint_id": "1ef5d2b3-7649-6b40-a123-bc98ef71024a",
        "checkpoint_ns": ""
    }
}
```

---
### 4.4 Read-Write Time travel：修正 tool 回傳的錯誤值

tool 在 `history[2]` 那一刻回傳了 `$0`，手動把正確值注入回去：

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
# The AI wakes up, looks at the new $5,000 tool message, and generates a correct answer.
app.invoke(None, tool_crash_config)
```

---
## 5. 在 breakpoint 時編輯 state（update_state）

### 5.1 「暫停並檢查」模式

用 **Breakpoint**（特別是 `interrupt_before`）讓 graph 停下來。

- graph 碰到 breakpoint 時不只是停住，還會把整個 `State` 存進 checkpointer（例如 Postgres database）。
- **目的**：在執行昂貴或永久性的動作之前，讓人類有機會看看 state 裡的「草稿」。
- breakpoint 怎麼設定見 [01-static-breakpoints.md](../07-human-in-the-loop/01-static-breakpoints.md)。

---
### 5.2 `update_state`：手動覆寫

- **怎麼運作**：graph 暫停時，傳一個 dict 給 `update_state`，LangGraph 會把它合併進既有 state。
- **範例**：agent 草擬的 SQL query 有 typo，人類可以在 resume 之前呼叫 `update_state(config, {"query": "CORRECTED SQL"})`。

```python
# 1. See what the agent is planning
current_state = app.get_state(config)

# 2. Manually change a value in the memory
app.update_state(config, {"messages": [HumanMessage(content="Actually, do X instead of Y")]})

# 3. [RESUME] You call the graph with `None` as the input to tell it:
# Continue using the memory I just edited.
app.invoke(None, config)
```

- 不只目前暫停的那一刻，*任何*過去的 checkpoint 都可以 update。
  - 不喜歡 agent 走的方向時，可以回到前面的 checkpoint，用新的指示 update state，把對話「fork」到更好的方向（見 <u>Section 3</u> 的 Forking）。

---
### 5.3 為什麼這是為 Human-in-the-Loop 設計的

假設你的 Salary Assistant 有一個 tool 叫 `update_database_salary()`，你**不會**想讓 AI 自動執行它。

可以設定 LangGraph 在執行那個 tool *之前*自動暫停：
1. AI 決定要更新薪水。graph 暫停並存下 state。
2. 人類收到 Slack 訊息：「AI 想把 Jason 的薪水改成 $1,000,000。」
3. 人類用 `app.update_state` 把值改成 $100,000。
4. 人類按下「Approve」（`app.invoke(None, config)`）。
5. tool 用安全修改過的數字執行。

- 透過 LangGraph Server 的 client API 做 time travel（fork thread、resume）見 [05-host-time-travel-and-runs.md](../09-deployment/05-host-time-travel-and-runs.md)。
