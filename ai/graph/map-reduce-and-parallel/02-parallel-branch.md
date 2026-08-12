# Parallel Branch

## Parallel Branching

### The Structure: The "Diamond" Pattern 

The way your edges are defined creates a split after node "a".

* **Fan-out:** Node **"a"** points to **both** "b" and "c". This tells LangGraph that "b" and "c" are independent and can be executed in **parallel**.  
* **Fan-in:** Both "b" and "c" point to node **"d"**. This creates a synchronization point; node "d" will only execute once both "b" and "c" have finished their work.

Parallel Branching vs Map-Reduce: It is conceptually similar, but technically different in how it scales.

| Feature | Standard Branching (The A → B & C example) | Map-Reduce (The `Send()` API) |
| :---- | :---- | :---- |
| **Structure** | **Static.** You must explicitly draw the edges to B and C in your code. | **Dynamic.** One node can spawn 1, 10, or 100 workers based on the data. |
| **Use Case** | Known, different tasks (e.g., "Check SQL" and "Check Slack"). | Repeating the same task for a list (e.g., "Sync these 50 staff records"). |
| **Flexibility** | Rigid. To add a third branch "E", you must change the graph code. | Fluid. You just return a longer list of `Send()` objects. |

---

## 

## Flow 

When you call `graph.invoke()`, the following sequence occurs:

1. **Step 1:** Node "a" runs. It returns `{"state": ["I'm A"]}`.
2. **Step 2 (The Parallel Step):** LangGraph sees that "a" leads to "b" AND "c". It triggers both.
   - Node "b" runs and returns `{"state": ["I'm B"]}`.
   - Node "c" runs and returns `{"state": ["I'm C"]}`.
3. **Step 3 (The Wait):** The graph waits for both "b" and "c" to complete.
4. **Step 4:** Node "d" runs and returns `{"state": ["I'm D"]}`.
5. **Step 5:** The graph reaches `END`.

### 

## ---

## Code

**import** operator  
**from** typing **import** Annotated

**class** State(TypedDict):  
    *\# The operator.add reducer fn makes this append-only*  
    state: Annotated\[list, operator**.**add\]

*\# Add nodes*  
builder **\=** StateGraph(State)

*\# Initialize each node with node\_secret*   
builder**.**add\_node("a", ReturnNodeValue("I'm A"))  
builder**.**add\_node("b", ReturnNodeValue("I'm B"))  
builder**.**add\_node("c", ReturnNodeValue("I'm C"))  
builder**.**add\_node("d", ReturnNodeValue("I'm D"))

*\# Flow*  
builder**.**add\_edge(START, "a")  
builder**.**add\_edge("a", "b")  
builder**.**add\_edge("a", "c")  
builder**.**add\_edge("b", "d")  
builder**.**add\_edge("c", "d")  
builder**.**add\_edge("d", END)  
graph **\=** builder**.**compile()

display(Image(graph**.**get\_graph()**.**draw\_mermaid\_png()))

aware ERROR: both b and c are writing to the same state key / channel in the same step. If two nodes try to update a non-list or non-reducer key with different values at the exact same moment, the graph might actually raise an exception because it doesn't know how to resolve the conflict. `InvalidUpdateError`.

This is because both `b` and `c` are writing to the same state key / channel in the same step.

```python
from langgraph.errors import InvalidUpdateError
try:
    graph.invoke({"state": []})
except InvalidUpdateError as e:
    print(f"An error occurred: {e}")
```

Fixes: reducer function tell LangGraph how to merge with their contribution.

## ---

## Waiting for nodes to finish

- The graph will wait for all of these to be completed before proceeding to step d. 

```python
builder.add_edge(START, "a")
builder.add_edge("a", "b")
builder.add_edge("a", "c")
builder.add_edge("b", "b2")
builder.add_edge(["b2", "c"], "d")
builder.add_edge("d", END)
```

![graph diagram: __start__ → a → (b → b2, c) → d → __end__, where d waits on both b2 and c][image174]

## ---

## Setting the order of state updates

- use a reducer method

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

## ---

## Working with LLMs (Example)

Notes: a raw LLM model (like Gemini 2.5 Pro or Flash-Lite) does not search the web by default.

![graph diagram: __start__ branches into search_web and search_wikipedia, both feeding into generate_answer → __end__][image176]

**from** langchain\_openai **import** ChatOpenAI  
llm **\=** ChatOpenAI(model**\=**"gpt-4o", temperature**\=**0)

**class** State(TypedDict):  
    question: str  
    answer: str  
    context: Annotated\[list, operator**.**add\]

**from** langchain\_core.messages **import** HumanMessage, SystemMessage

**from** langchain\_community.document\_loaders **import** WikipediaLoader  
**from** langchain\_tavily **import** TavilySearch  *\# updated since filming*

**def** search\_web(state):  
      
    """ Retrieve docs from web search """

    *\# Search*  
    tavily\_search **\=** TavilySearch(max\_results**\=**3)  
    data **\=** tavily\_search**.**invoke({"query": state\['question'\]})  
    search\_docs **\=** data**.**get("results", data)

     *\# Format*  
    formatted\_search\_docs **\=** "\\n\\n---\\n\\n"**.**join(  
        \[  
            f'\<Document href="{doc\["url"\]}"\>\\n{doc\["content"\]}\\n\</Document\>'  
            **for** doc **in** search\_docs  
        \]  
    )

    **return** {"context": \[formatted\_search\_docs\]} 

**def** search\_wikipedia(state):  
      
    """ Retrieve docs from wikipedia """

    *\# Search*  
    search\_docs **\=** WikipediaLoader(query**\=**state\['question'\],   
                                  load\_max\_docs**\=**2)**.**load()

     *\# Format*  
    formatted\_search\_docs **\=** "\\n\\n---\\n\\n"**.**join(  
        \[  
            f'\<Document source="{doc**.**metadata\["source"\]}" page="{doc**.**metadata**.**get("page", "")}"\>\\n{doc**.**page\_content}\\n\</Document\>'  
            **for** doc **in** search\_docs  
        \]  
    )

    **return** {"context": \[formatted\_search\_docs\]} 

**def** generate\_answer(state):  
      
    """ Node to answer a question """

    *\# Get state*  
    context **\=** state\["context"\]  
    question **\=** state\["question"\]

    *\# Template*  
    answer\_template **\=** """Answer the question {question} using this context: {context}"""  
    answer\_instructions **\=** answer\_template**.**format(question**\=**question,   
                                                       context**\=**context)      
      
    *\# Answer*  
    answer **\=** llm**.**invoke(\[SystemMessage(content**\=**answer\_instructions)\]**\+**\[HumanMessage(content**\=**f"Answer the question.")\])  
        
    *\# Append it to state*  
    **return** {"answer": answer}

*\# Add nodes*  
builder **\=** StateGraph(State)

*\# Initialize each node with node\_secret*   
builder**.**add\_node("search\_web",search\_web)  
builder**.**add\_node("search\_wikipedia", search\_wikipedia)  
builder**.**add\_node("generate\_answer", generate\_answer)

*\# Flow*  
builder**.**add\_edge(START, "search\_wikipedia")  
builder**.**add\_edge(START, "search\_web")  
builder**.**add\_edge("search\_wikipedia", "generate\_answer")  
builder**.**add\_edge("search\_web", "generate\_answer")  
builder**.**add\_edge("generate\_answer", END)  
graph **\=** builder**.**compile()

display(Image(graph**.**get\_graph()**.**draw\_mermaid\_png()))

[image174]: ../images/image174.png
[image176]: ../images/image176.png
