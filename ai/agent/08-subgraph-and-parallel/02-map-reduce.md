---
title: Map-Reduce
aliases: [Send, Send API, fan-out, map-reduce]
tags: [langgraph, agent, python, map-reduce, send, parallel]
created: 2026-08-17
related: ["[[04-reducers]]", "[[01-sub-graph]]", "[[03-parallel-branch]]"]
updated: 2026-10-28
---
# Map-Reduce

## 1. 為什麼要 Map-Reduce

**問題**
- Manager Graph 想研究 Apple、Google、Microsoft，只能用 for loop。
- 研究 Apple、等…再研究 Google、等…再研究 Microsoft。
- 每個花 10 秒，總共要等 30 秒。

**用 Map-Reduce（平行 worker）**
- Manager 在同一毫秒啟動三個獨立的 Sub-Graph。
- 全部同時執行，總等待時間只有 10 秒。

Map-reduce 是有效率地做**任務拆解**和**平行處理**的關鍵，分兩個階段：
1. **Map**：把任務拆成較小的子任務，每個子任務平行處理。
2. **Reduce**：把所有完成的平行子任務結果彙整起來。

---
## 2. Fan-Out 與 Fan-In

- **Map（Fan-Out）**：Manager 看一個任務 list，把每個任務「map」到一個全新的、暫時的 Worker Sub-Graph 分身。
- **Reduce（Fan-In）**：Manager 等所有分身做完。每個分身完成時，它的報告會被「reduce」（合併）回 Manager 白板上的同一個 list。

> 像廚房出菜：「你做牛排！你做沙拉！你做湯！」三個廚師同時做，5 分鐘時沙拉上托盤、10 分鐘時牛排和湯也上托盤，各自的結果「fan in」成一份完整的餐。

---
## 3. 實作

```python
import operator
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.constants import Send

# ================================================
# 1. DEFINE THE STATES
# ================================================
class ManagerState(TypedDict):
    competitors: list[str]
    # 'operator.add' is a built-in Python reducer that combines lists together.
    # We need this so the clones don't overwrite each other's reports!
    final_reports: Annotated[list[str], operator.add]

class WorkerState(TypedDict):
    competitor: str  # The worker only receives ONE competitor name

# ================================================
# 2. THE WORKER (The Clone)
# ================================================
def research_worker(state: WorkerState):
    target = state["competitor"]
    print(f"  [Worker Clone] 🚀 Starting research on: {target}")

    # Simulate hard work...
    report = f"Deep dive report on {target}."

    # It returns its report, which the Manager's reducer will catch and append
    return {"final_reports": [report]}
```

```python
# ================================================
# 3. THE MANAGER'S ROUTER (The Fan-Out)
# ================================================
def distribute_tasks(state: ManagerState):
    print(f"[Manager] 📋 Fanning out {len(state['competitors'])} tasks in parallel...")

    # Instead of a normal edge, we return a list of Send commands!
    # This spawns one 'research_worker' clone for EVERY competitor in the list.
    return [Send("research_worker", {"competitor": comp}) for comp in state["competitors"]]

# ================================================
# 4. BUILD THE GRAPH
# ================================================
builder = StateGraph(ManagerState)
builder.add_node("research_worker", research_worker)

# THE MAGIC ROUTE: We use a conditional edge right from the START.
# It runs 'distribute_tasks', which fires off the Send commands.
builder.add_conditional_edges(START, distribute_tasks, ["research_worker"])
builder.add_edge("research_worker", END)

app = builder.compile()

# ================================================
# 5. EXECUTION
# ================================================
initial_input = {
    "competitors": ["Apple", "Google", "Microsoft"]
}

print("\n--- STARTING MAP-REDUCE ---")
final_state = app.invoke(initial_input)

print("\n--- FINAL RESULTS GATHERED ---")
for report in final_state["final_reports"]:
    print(f"✅ {report}")
```

```text
--- STARTING MAP-REDUCE ---
[Manager] 🚀 Fanning out 3 tasks in parallel...
  [Worker Clone] 🚀 Starting research on: Apple
  [Worker Clone] 🚀 Starting research on: Google
  [Worker Clone] 🚀 Starting research on: Microsoft

--- FINAL RESULTS GATHERED ---
✅ Deep dive report on Apple.
✅ Deep dive report on Google.
✅ Deep dive report on Microsoft.
```

---
### 3.1 `operator.add`：合併 state 的 reducer

`operator.add` 把新資料 append（串接）到舊資料後面。

- state 是 list 時，`operator.add` 做的是 list 串接（`list 1 + list 2`）。

| | 行為 | 結果 |
| :---- | :---- | :---- |
| 沒有 reducer | `old_state = new_state` | 只保留最近一個 node 的輸出 |
| 有 `operator.add` | `old_state += new_state` | 新輸出被接到既有 list 的尾端 |

套到上面的例子：
- **沒有 `operator.add`**：最後完成的 worker「獲勝」。
  - 如果 Google 最後完成，`final_reports` 只會是 `["Deep dive report on Google"]`，Apple 和 Microsoft 的報告被刪掉 / 覆蓋。
- **有 `operator.add`**：每個 worker 完成時把報告「加」進 list。
  - LangGraph 管理流量，確保 `["Report A"] + ["Report G"] + ["Report M"]` 得到包含 3 份報告的完整 list。

<br/>

> **`operator.add` vs `add_messages`**：
> - `operator.add`：「笨」加法器，就是 `list1 + list2`。適合簡單的 string、整數（`1 + 1 = 2`）或基本資料 list。
> - `add_messages`：專為 AI `BaseMessage` object 設計的「聰明」加法器。不只 append，還會檢查 **Message ID**：state 裡已有同 ID 的 message 時，**更新**舊的那則，而不是 append 一個重複的。見 [04-reducers.md](../01-graph-basics/04-reducers.md) <u>Section 2.2</u>。

---
### 3.2 `Send`

`Send` 是一個特殊指令，告訴 LangGraph：「不要只是移到這個 node，而是建立一個全新、隔離的 instance。」

兩個 argument：
- **`"research_worker"`**：要喚醒的 node 名稱。
- **`{"competitor": comp}`**：交給*那個特定分身*的資料「公事包」。

```python
return [Send("research_worker", {"competitor": comp}) for comp in state["competitors"]]
```

這是一個 list comprehension。`state["competitors"]` 是 `["Apple", "Google", "Microsoft"]` 時，這行實際回傳**三個**不同的指令：
1. `Send("research_worker", {"competitor": "Apple"})`
2. `Send("research_worker", {"competitor": "Google"})`
3. `Send("research_worker", {"competitor": "Microsoft"})`

LangGraph 收到 `Send` object 的 list 時，觸發 **Fan-Out** 機制：看看可用資源，**同時**啟動三個 node。

`Send` 做的三件事：
- **State 隔離**：每個分身只拿到自己的 `{"competitor": ...}`。
- **平行執行**
- **自動 join**（合併回應）

---
### 3.3 `distribute_tasks` 與 conditional edge

```python
# This line tells the graph:
# "After START, run distribute_tasks.
# Whatever it returns will determine which 'research_worker' nodes to spawn."
builder.add_conditional_edges(START, distribute_tasks, ["research_worker"])
```

- graph 開始，碰到 conditional edge。
- 執行 `distribute_tasks`（決策 function），回傳 `[ Send(...), Send(...), Send(...) ]`。
- LangGraph 看到這個 list：「好，我不是只移到一個 node，而是要產生三個平行的 `research_worker` instance。」

為什麼要用「conditional」edge？
- 標準的 `add_edge(START, "research_worker")` 是靜態指令，永遠只能指向一個目的地。
- Map-Reduce 一定要用 **Conditional Edge**，因為 worker 的數量是**動態**的：
  - user 要 2 個競爭對手，`distribute_tasks` 回傳 2 個 `Send`。
  - user 要 10 個，就回傳 10 個 `Send`。

> 下一步：只有在 `Send` 觸發的**所有** instance 都完成時，graph 才會前進到下一個 super-step（「Reduce」node）。

---
## 4. 專案範例：Joke Project

### 4.1 設計

1. **Map**：針對一個 topic 產生一組笑話。
2. **Reduce**：從 list 裡挑出最好的笑話。

- 笑話會被加進 list（`operator.add`）。

---
### 4.2 Prompt

```python
from langchain_openai import ChatOpenAI

# Prompts we will use
subjects_prompt = """Generate a list of 3 sub-topics that are all related to this overall topic: {topic}."""
joke_prompt = """Generate a joke about {subject}"""
best_joke_prompt = """Below are a bunch of jokes about {topic}. Select the best one! Return the ID of the best one, starting 0 as the ID for the first joke. Jokes: \n\n  {jokes}"""

# LLM
model = ChatOpenAI(model="gpt-4o", temperature=0)
```

---
### 4.3 State

- `OverallState` 有一個 `jokes` 屬性，存所有笑話內容。

```python
import operator
from typing import Annotated
from typing_extensions import TypedDict
from pydantic import BaseModel

class Subjects(BaseModel):
    subjects: list[str]

class BestJoke(BaseModel):
    id: int

class OverallState(TypedDict):
    topic: str
    subjects: list
    jokes: Annotated[list, operator.add]
    best_selected_joke: str
```

---
### 4.4 Node

- 產生笑話的主題
- 產生笑話
- 挑出最好的笑話

```python
def generate_topics(state: OverallState):
    prompt = subjects_prompt.format(topic=state["topic"])
    response = model.with_structured_output(Subjects).invoke(prompt)
    return {"subjects": response.subjects}

class JokeState(TypedDict):
    subject: str

class Joke(BaseModel):
    joke: str

def generate_joke(state: JokeState):
    prompt = joke_prompt.format(subject=state["subject"])
    response = model.with_structured_output(Joke).invoke(prompt)
    return {"jokes": [response.joke]}

def best_joke(state: OverallState):
    jokes = "\n\n".join(state["jokes"])
    prompt = best_joke_prompt.format(topic=state["topic"], jokes=jokes)
    response = model.with_structured_output(BestJoke).invoke(prompt)
    return {"best_selected_joke": state["jokes"][response.id]}
```

---
### 4.5 Send

- 自動把笑話產生平行化。
- 可以傳任意 state（而不是 `OverallState`）：這裡傳的是 `JokeState` 形狀的 `{"subject": s}`。

```python
from langgraph.types import Send

def continue_to_jokes(state: OverallState):
    return [Send("generate_joke", {"subject": s}) for s in state["subjects"]]
```

---
### 4.6 Compile

```python
from IPython.display import Image
from langgraph.graph import END, StateGraph, START

# Construct the graph: here we put everything together to construct our graph
graph = StateGraph(OverallState)
graph.add_node("generate_topics", generate_topics)
graph.add_node("generate_joke", generate_joke)
graph.add_node("best_joke", best_joke)
graph.add_edge(START, "generate_topics")
graph.add_conditional_edges("generate_topics", continue_to_jokes, ["generate_joke"])
graph.add_edge("generate_joke", "best_joke")
graph.add_edge("best_joke", END)

# Compile the graph
app = graph.compile()
Image(app.get_graph().draw_mermaid_png())
```
