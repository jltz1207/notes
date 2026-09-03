## plain function
#### 📌不能多傳其他的argument


```python
# LangGraph 只會用 (state) 呼叫你的 node，它不會幫你多傳 llm。所以「把 llm 傳進來」你只有兩個位置可以塞：
# 想這樣傳 —— 但 graph 不會這樣呼叫，這是錯的
async def finalize(state, llm):        # ❌ graph 只給 state，llm 永遠沒人傳
    ...
graph.add_node("finalize", finalize)
```
---
## Other Method
#### 📌要讓 llm 真的進得去，就得在加進 graph 之前先把它綁好——而綁的方法就是那三種：
```python
# 綁法 A → 就是 ② closure
graph.add_node("finalize", make_finalize_node(llm))

# 綁法 B → 就是 ③ partial
graph.add_node("finalize", partial(finalize, llm=llm))

# 綁法 C → 就是 ④ class
graph.add_node("finalize", FinalizeNode(llm))
```

---
## build client inside the node
```python
async def finalize(state: LookupAgentState) -> dict:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")   # ← 建在 function body 內
    response = await llm.ainvoke(state.chat_history)
    return {"chat_history": [response]}
```
- function body 每次被呼叫都會從頭執行一遍，所以這個 client 的生命週期跟 node 執行綁在一起——node 執行幾次，client 就建幾次。