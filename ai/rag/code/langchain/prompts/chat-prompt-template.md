---
title: ChatPromptTemplate
aliases: [ChatPromptTemplate, BasePromptTemplate, prompt template]
tags: [rag, langchain, prompt]
created: 2026-08-03
related: ["[[03-lcel-basics]]", "[[06-prompt-layer]]"]
---

# Prompt

- 

---
# ChatPromptTemplate

## ChatPromptTemplate

Instead of working with a single raw string, chat models expect a structured sequence of role-based messages (e.g., System, Human, AI). `ChatPromptTemplate` acts as a blueprint or factory that builds this list of message objects dynamically at runtime. 

---
## Relationship

- ChatPromptTemplate 裝著多個 BaseMessagePromptTemplate 的子類別物件  
  （例如 SystemMessagePromptTemplate、HumanMessagePromptTemplate 等）

```python
# 這裡展現的就是 Composition 的思想
prompt = ChatPromptTemplate.from_messages([
    SystemMessagePromptTemplate.from_template("你是一位資深上程師。"),
    HumanMessagePromptTemplate.from_template("幫我優化這段代碼：{code}")
])
```

- **`BasePromptTemplate`** 是所有 Prompt 範本的最高祖先 

![Prompt template 的繼承關係：BasePromptTemplate 底下有 ChatPromptTemplate 和 BaseMessagePromptTemplate；後者再分成 System、Human、AI 三種 message prompt，ChatPromptTemplate 由這三種組成](images/image31.png)

---
## Implementation

執行時的轉化（Invoke 流水線）：

1. 當你呼叫 `ChatPromptTemplate.invoke({"topic": "..."})` 時，它會把這個字典傳給內部的每一個子工人（`SystemMessage...`、`HumanMessage...`）。
2. 這些子類別工人各自把變數填入後，分別產生對應的 `SystemMessage` 或 `HumanMessage` 物件。
3. 最後，`ChatPromptTemplate` 把這些訊息打包成一個 `ChatPromptValue`（底層就是一個 `List[BaseMessage]`），完美遞交給大模型（Chat Model）。

---
## Code

### A) from\_template

- input: str  
- default output: human message  
- ChatPromptValue Object containing list of message

```python
from langchain_core.prompts import ChatPromptTemplate

# 初始化
prompt = ChatPromptTemplate.from_template("請幫我分析主題：{topic}")

# 執行 invoke
print(prompt.invoke({"topic": "快取"}))
# 輸出底層結構:
# ChatPromptValue(messages=[HumanMessage(content='請幫我分析主題：快取')])
```

| Decoupling (Why using ChatPromptValue) 減少系統中各組件或模組之間的相依性，使程式碼更具彈性、更容易測試與重複利用 |
| :---- |

在 LangChain 誕生之初（以及現今的許多開源生態中），模型被分為兩大類：

- LLMs（如 GPT-3 Davinci, Llama 原服）：只接受純字串（String）輸入。
- Chat Models（如 GPT-4o, Claude 3.5）：接受結構化訊息列表（`list[BaseMessage]`）輸入。

```python
prompt_value = prompt.invoke({"topic": "快取"})
# 1. 如果後面接的是 Chat Model，模型底層會呼叫：
messages = prompt_value.to_messages()  # 轉化為 list[BaseMessage]

# 2. 如果後面接的是傳統 Text LLM，模型底層會呼叫：
text = prompt_value.to_string()        # 轉化為 "Human: 請幫我分析主題：快取" 的純字串
```

---
### B) from\_message （較常用）

- input: list \[\], including different roles  
    
- 當你呼叫 `ChatPromptTemplate.invoke({"topic": "..."})` 時，它會把這個字典傳給內部的每一個子工人（`SystemMessage...`、`HumanMessage...`）。   
- invoke a dict

```python
# 1. 宣告你的 Prompt
prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一個 ToDo 助理。當前用戶記憶：{user_profile}"),
    ("placeholder", "{chat_history}"),
    ("human", "{input}")
])

# 2. 準備傳入的 Dictionary
# 注意：chat_history 必須是一個包含 Message 物件的 list
inputs = {
    "user_profile": "喜歡在早上 9 點開會，討厭番茄工作法。",
    "input": "幫我新增一個明天早上的開會任務",
    "chat_history": [
        HumanMessage(content="你好，我是 Jason。"),
        AIMessage(content="你好 Jason！我是你的 ToDo 助理，很高興為你服務。")
    ]
}

# 3. 執行 invoke
prompt_value = prompt.invoke(inputs)
```

Using `"placeholder"` tells LangChain: 

- **"Expect a list of message objects here, and unpack them directly into the conversation flow.**   
- List of BaseMessage

```python
prompt = ChatPromptTemplate.from_messages([
    # 如果字串內「沒有」大括號 --> 底層自動轉為 BaseMessage 的子類別
    ("system", "你是一位助手。"),

    # 如果字串內「有」大括號 --> 底層自動轉為 MessagePromptTemplate 的子類別
    ("human", "幫我分析這個主題：{topic}")
])
```

呼叫 `prompt.invoke()` 的時候，所有的 `MessagePromptTemplate` 最后也會成對應的 BaseMessage 變為 list\[BaseMessage\]

---
# string.format() vs ChatPromptTemplate

## A) 原生 Python string.format()

- return string  
- 立即執行  
- 必須在每次進Node時，手動重新執行一次 .format()

```python
MODEL_SYSTEM_MESSAGE = """You are a helpful chatbot.  You are designed to be a companion to a user, helping them keep track of their ToDo list.

You have a long term memory which keeps track of three things:
1. The user's profile (general information about them)
2. The user's ToDo list
3. General instructions for updating the ToDo list

Here is the current User Profile (may be empty if no information has been collected yet):
<user_profile>
{user_profile}
</user_profile>

Here is the current ToDo List (may be empty if no tasks have been added yet):
<todo>
{todo}
</todo>

Here are the current user-specified preferences for updating the ToDo list (may be empty if no preferences have been specified yet):
<instructions>
{instructions}
</instructions>

Here are your instructions for reasoning about the user's messages:
1. Reason carefully about the user's messages as presented below.
2. Decide whether any of the your long-term memory should be updated:
   - If personal information was provided about the user, update the user's profile by calling UpdateMemory tool with type `user`
   - If tasks are mentioned, update the ToDo list by calling UpdateMemory tool with type `todo`
   - If the user has specified preferences for how to update the ToDo list, update the instructions by calling UpdateMemory tool with type `instructions`
3. Tell the user that you have updated your memory, if appropriate:
   - Do not tell the user you have updated the user's profile
   - Tell the user them when you update the todo list
   - Do not tell the user that you have updated instructions
4. Err on the side of updating the todo list. No need to ask for explicit permission.
5. Respond naturally to user user after a tool call was made to save memories, or if no tool call was made."""

system_msg = MODEL_SYSTEM_MESSAGE.format(user_profile=user_profile, todo=todo, instructions=instructions)
messages = [SystemMessage(content=system_msg), HumanMessage(content=user_input)]
```

---
## B) LangChain `ChatPromptTemplate` 

```python
# 1. 宣告範本
prompt = ChatPromptTemplate.from_template("你是一位資深架構師。請針對主題：{topic}，撰寫評估報告。")

# 2. 傳入 Dictionary 執行 invoke
prompt_value = prompt.invoke({"topic": "微服務架構"})
# ChatPromptValue(messages=[HumanMessage(content='你是一位資深架構師。請針對主題：微服務架構，撰寫評估報告。')])
```

- Runnable, part of LCEL  
- 延遲執行  
- return ChatPromptValue object
