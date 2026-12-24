---
title: Parallel Branch
aliases: [fan-out fan-in, InvalidUpdateError, parallel branch]
tags: [langgraph, agent, python, parallel, fan-out, fan-in]
created: 2026-08-17
related: ["[[02-map-reduce]]", "[[01-project-design]]"]
updated: 2026-10-28
---
# Parallel Branch

## 1. 結構：「菱形」模式

edge 的定義方式讓 graph 在 node `"a"` 之後分岔：

- **Fan-out**：node `"a"` **同時**指向 `"b"` 和 `"c"`。
  - 這告訴 LangGraph `"b"` 和 `"c"` 彼此獨立，可以**平行**執行。
- **Fan-in**：`"b"` 和 `"c"` 都指向 node `"d"`。
  - 這形成一個同步點：`"b"` 和 `"c"` 都做完，`"d"` 才會執行。

---
### 1.1 Parallel Branching vs Map-Reduce

概念相似，但在擴展方式上技術不同：

| Feature | 標準分支（A → B & C 的例子） | Map-Reduce（`Send()` API） |
| :---- | :---- | :---- |
| **結構** | **靜態**。必須在 code 裡明確畫出到 B 和 C 的 edge | **動態**。一個 node 可以依資料產生 1、10 或 100 個 worker |
| **用途** | 已知、不同的任務（例如「檢查 SQL」和「檢查 Slack」） | 對一個 list 重複同一個任務（例如「同步這 50 筆員工資料」） |
| **彈性** | 僵硬。要加第三條分支「E」，必須改 graph code | 流動。只要回傳更長的 `Send()` list |

- Map-Reduce 見 [02-map-reduce.md](02-map-reduce.md)。

---
## 2. 執行流程

呼叫 `graph.invoke()` 時，依序發生：
1. **Step 1**：node `"a"` 執行，回傳 `{"state": ["I'm A"]}`。
2. **Step 2（平行步驟）**：LangGraph 看到 `"a"` 通往 `"b"` **和** `"c"`，兩個都觸發。
   - node `"b"` 執行，回傳 `{"state": ["I'm B"]}`。
   - node `"c"` 執行，回傳 `{"state": ["I'm C"]}`。
3. **Step 3（等待）**：graph 等 `"b"` 和 `"c"` 都完成。
4. **Step 4**：node `"d"` 執行，回傳 `{"state": ["I'm D"]}`。
5. **Step 5**：graph 抵達 `END`。

---
## 3. Code

```python
import operator
from typing import Annotated

class State(TypedDict):
    # The operator.add reducer fn makes this append-only
    state: Annotated[list, operator.add]

# Add nodes
builder = StateGraph(State)

# Initialize each node with node_secret
builder.add_node("a", ReturnNodeValue("I'm A"))
builder.add_node("b", ReturnNodeValue("I'm B"))
builder.add_node("c", ReturnNodeValue("I'm C"))
builder.add_node("d", ReturnNodeValue("I'm D"))

# Flow
builder.add_edge(START, "a")
builder.add_edge("a", "b")
builder.add_edge("a", "c")
builder.add_edge("b", "d")
builder.add_edge("c", "d")
builder.add_edge("d", END)
graph = builder.compile()

display(Image(graph.get_graph().draw_mermaid_png()))
```

> [!warning] 沒有 reducer 會丟 `InvalidUpdateError`
> `b` 和 `c` 在同一個 step 寫同一個 state key（channel）。
> 兩個 node 在同一時刻用不同的值更新一個不是 list、也沒有 reducer 的 key 時，graph 不知道怎麼解決衝突，會 raise `InvalidUpdateError`。

```python
from langgraph.errors import InvalidUpdateError
try:
    graph.invoke({"state": []})
except InvalidUpdateError as e:
    print(f"An error occurred: {e}")
```

- 修法：用 reducer function 告訴 LangGraph 怎麼合併各分支的貢獻（上面的 `operator.add` 就是）。

---
## 4. 等待多個 node 完成

graph 會等這些全部完成，才前進到 step `d`：

```python
builder.add_edge(START, "a")
builder.add_edge("a", "b")
builder.add_edge("a", "c")
builder.add_edge("b", "b2")
builder.add_edge(["b2", "c"], "d")
builder.add_edge("d", END)
```

![add_edge 的 code 截圖，把 add_edge 第一個參數那個 b2、c 兩個元素的 list 標黃：d 要等 b2 和 c 都完成才執行](images/add-edge-wait-for-list.png)

- `b` 這條分支比 `c` 多一步（`b → b2`）。
- 用 list `["b2", "c"]` 當起點，`d` 會等兩條分支都到齊，而不是在 `c` 先完成時就執行。

---
## 5. 設定 state 更新的順序

用一個 reducer method：

```python
def sorting_reducer(left, right):
    """ Combines and sorts the values in a list"""
    if not isinstance(left, list):
        left = [left]

    if not isinstance(right, list):
        right = [right]

    return sorted(left + right, reverse=False)

class State(TypedDict):
    # sorting_reducer will sort the values in state
    state: Annotated[list, sorting_reducer]
```

---
## 6. 搭配 LLM 的範例

- 原始的 LLM model（例如 Gemini 2.5 Pro 或 Flash-Lite）預設不會搜尋網路。
- 所以平行跑兩個搜尋 node，再把結果交給 LLM 回答。

![平行搜尋的 graph：__start__ 同時分岔到 search_web 和 search_wikipedia，兩者都匯入 generate_answer，再到 __end__](images/parallel-search-graph.png)

```python
from langchain_openai import ChatOpenAI
llm = ChatOpenAI(model="gpt-4o", temperature=0)

class State(TypedDict):
    question: str
    answer: str
    context: Annotated[list, operator.add]

from langchain_core.messages import HumanMessage, SystemMessage

from langchain_community.document_loaders import WikipediaLoader
from langchain_tavily import TavilySearch  # updated since filming

def search_web(state):

    """ Retrieve docs from web search """

    # Search
    tavily_search = TavilySearch(max_results=3)
    data = tavily_search.invoke({"query": state['question']})
    search_docs = data.get("results", data)

    # Format
    formatted_search_docs = "\n\n---\n\n".join(
        [
            f'<Document href="{doc["url"]}">\n{doc["content"]}\n</Document>'
            for doc in search_docs
        ]
    )

    return {"context": [formatted_search_docs]}

def search_wikipedia(state):

    """ Retrieve docs from wikipedia """

    # Search
    search_docs = WikipediaLoader(query=state['question'],
                                  load_max_docs=2).load()

    # Format
    formatted_search_docs = "\n\n---\n\n".join(
        [
            f'<Document source="{doc.metadata["source"]}" page="{doc.metadata.get("page", "")}">\n{doc.page_content}\n</Document>'
            for doc in search_docs
        ]
    )

    return {"context": [formatted_search_docs]}

def generate_answer(state):

    """ Node to answer a question """

    # Get state
    context = state["context"]
    question = state["question"]

    # Template
    answer_template = """Answer the question {question} using this context: {context}"""
    answer_instructions = answer_template.format(question=question,
                                                       context=context)

    # Answer
    answer = llm.invoke([SystemMessage(content=answer_instructions)]+[HumanMessage(content=f"Answer the question.")])

    # Append it to state
    return {"answer": answer}

# Add nodes
builder = StateGraph(State)

# Initialize each node with node_secret
builder.add_node("search_web",search_web)
builder.add_node("search_wikipedia", search_wikipedia)
builder.add_node("generate_answer", generate_answer)

# Flow
builder.add_edge(START, "search_wikipedia")
builder.add_edge(START, "search_web")
builder.add_edge("search_wikipedia", "generate_answer")
builder.add_edge("search_web", "generate_answer")
builder.add_edge("generate_answer", END)
graph = builder.compile()

display(Image(graph.get_graph().draw_mermaid_png()))
```

- `context` 用 `operator.add`，兩個搜尋 node 平行寫入時才不會衝突（<u>Section 3</u> 的 `InvalidUpdateError`）。
