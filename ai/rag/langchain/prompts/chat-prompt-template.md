# Prompt

- 

# ChatPromptTemplate

## ChatPromptTemplate

Instead of working with a single raw string, chat models expect a structured sequence of role-based messages (e.g., System, Human, AI). `ChatPromptTemplate` acts as a blueprint or factory that builds this list of message objects dynamically at runtime. 

## Relationship

- ChatPromptTemplate 裝著多個 BaseMessagePromptTemplate 的子類別物件  
  （例如 SystemMessagePromptTemplate、HumanMessagePromptTemplate 等）  
  ![][image30]  
    
- **`BasePromptTemplate`** 是所有 Prompt 範本的最高祖先 

![][image31]

---

## Implementation

![][image32]

---

## Code

### A) from\_template

- input: str  
- default output: human message  
- ChatPromptValue Object containing list of message

![][image33]

| Decoupling (Why using ChatPromptValue) 減少系統中各組件或模組之間的相依性，使程式碼更具彈性、更容易測試與重複利用  ![][image34] ![][image35] |
| :---- |

\- \- \- \- \- \-

### B) from\_message （較常用）

- input: list \[\], including different roles  
    
- 當你呼叫 `ChatPromptTemplate.invoke({"topic": "..."})` 時，它會把這個字典傳給內部的每一個子工人（`SystemMessage...`、`HumanMessage...`）。   
- invoke a dict

![][image36]

Using `"placeholder"` tells LangChain: 

- **"Expect a list of message objects here, and unpack them directly into the conversation flow.**   
- List of BaseMessage

|  ![][image37] 呼叫 `prompt.invoke()` 的時候，所有的 `MessagePromptTemplate` 最后也會成對應的 BaseMessage 變為 list\[BaseMessage\] |
| :---- |

---

# string.format() vs ChatPromptTemplate

## A) 原生 Python string.format()

- return string  
- 立即執行  
- 必須在每次進Node時，手動重新執行一次 .format()

| MODEL\_SYSTEM\_MESSAGE \= """You are a helpful chatbot.  You are designed to be a companion to a user, helping them keep track of their ToDo list. You have a long term memory which keeps track of three things: 1\. The user's profile (general information about them)  2\. The user's ToDo list 3\. General instructions for updating the ToDo list Here is the current User Profile (may be empty if no information has been collected yet): \<user\_profile\> {user\_profile} \</user\_profile\> Here is the current ToDo List (may be empty if no tasks have been added yet): \<todo\> {todo} \</todo\> Here are the current user-specified preferences for updating the ToDo list (may be empty if no preferences have been specified yet): \<instructions\> {instructions} \</instructions\> Here are your instructions for reasoning about the user's messages: 1\. Reason carefully about the user's messages as presented below.  2\. Decide whether any of the your long-term memory should be updated: \- If personal information was provided about the user, update the user's profile by calling UpdateMemory tool with type \`user\` \- If tasks are mentioned, update the ToDo list by calling UpdateMemory tool with type \`todo\` \- If the user has specified preferences for how to update the ToDo list, update the instructions by calling UpdateMemory tool with type \`instructions\` 3\. Tell the user that you have updated your memory, if appropriate: \- Do not tell the user you have updated the user's profile \- Tell the user them when you update the todo list \- Do not tell the user that you have updated instructions 4\. Err on the side of updating the todo list. No need to ask for explicit permission. 5\. Respond naturally to user user after a tool call was made to save memories, or if no tool call was made.""" system\_msg \= MODEL\_SYSTEM\_MESSAGE.format(user\_profile\=user\_profile, todo\=todo, instructions\=instructions) messages \= \[SystemMessage(content=system\_msg), HumanMessage(content=user\_input)\]   |
| :---- |

## B) LangChain `ChatPromptTemplate` 

![][image38]  
\# ChatPromptValue(messages=\[HumanMessage(content='你是一位資深架構師。請針對主題：微服務架構，撰寫評估報告。')\])

- Runnable, part of LCEL  
- 延遲執行  
- return ChatPromptValue object

[image30]: ../images/image30.png
[image31]: ../images/image31.png
[image32]: ../images/image32.png
[image33]: ../images/image33.png
[image34]: ../images/image34.png
[image35]: ../images/image35.png
[image36]: ../images/image36.png
[image37]: ../images/image37.png
[image38]: ../images/image38.png
