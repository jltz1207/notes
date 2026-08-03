# TrustCall Basics

## TrustCall

- developed by LangChain team to solve the above problem  
- a smart mediator between LLM and database (like the LangGraph Store)

### Core problem to solve

- Standard llm tries to rewrite the entire llm JSON object

![][image122]

### PatchDoc

- system-generated tool used behind the scenes by the Trustcall library  
- allows an AI agent to modify only the specific fields that need updating  
- achieves this by using a standardized web protocol called **JSON Patch** 

### Key Features

![][image123]

---

## TrustCall for create schema

- use **create\_extractor**, passing in the model, output schema   
- can pass json, dict, pydantic model  
- uses tool calling to produce structured output   
- include schema name in tool\_choice (force trustcall to produce structured output)

| from trustcall import create\_extractor *\# Schema*  class UserProfile(BaseModel):     """User profile schema with typed fields"""     user\_name: str \= Field(description\="The user's preferred name")     interests: List\[str\] \= Field(description\="A list of the user's interests") *\# Initialize the model* model \= ChatOpenAI(model\="gpt-4o", temperature\=0) *\# Create the extractor* trustcall\_extractor \= create\_extractor(     model,     tools\=\[UserProfile\],     tool\_choice\="UserProfile" ) *\# Instruction* system\_msg \= "Extract the user profile from the following conversation" *\# Invoke the extractor* result \= trustcall\_extractor.invoke({"messages": \[SystemMessage(content\=system\_msg)\]\+conversation})   |
| :---- |

(Response Type)

![][image124]

(Output)  
![][image125]  
---

## result\[“response”\]

**class** UserProfile(BaseModel):  
    """User profile schema with typed fields"""  
    user\_name: str **\=** Field(description**\=**"The user's preferred name")  
    interests: List\[str\] **\=** Field(description**\=**"A list of the user's interests")

- list of UserProfile  
- the class equals to what you defined. so, the class is UserProfile, a pydantic model you defined.

- result\[“response”\]\[0\] is the first item of the output list

---

## TrustCall for update schema

- it prompts the model to produce a **JSON Patch** to update only the relevant parts of the schema (more efficient)

- This is less error-prone than naively overwriting the entire schema.

- can save the existing schema as a dict.

- use **model\_dump()** to serialize a Pydantic model instance into a dict.

- pass it to the "existing" argument along with the schema name, UserProfile.

| *\# Update the conversation* updated\_conversation \= \[HumanMessage(content\="Hi, I'm Lance."),                          AIMessage(content\="Nice to meet you, Lance."),                          HumanMessage(content\="I really like biking around San Francisco."),                         AIMessage(content\="San Francisco is a great city\! Where do you go after biking?"),                         HumanMessage(content\="I really like to go to a bakery after biking."),\] *\# Update the instruction* system\_msg \= f"""Update the memory (JSON doc) to incorporate new information from the following conversation""" *\# Invoke the extractor with the updated instruction and existing profile with the corresponding tool name (UserProfile)* result \= trustcall\_extractor.invoke({"messages": \[SystemMessage(content\=system\_msg)\]\+updated\_conversation},                                      {"existing": {"UserProfile": schema\[0\].model\_dump()}})   |
| :---- |

![][image126]

---

## Bring TrustCall into MemoryStore

call\_model

- SystemMessage: pass user profile  
- HumanMessage: pass user input (ask question)

| from IPython.display import Image, display from langchain\_core.messages import HumanMessage, SystemMessage from langgraph.graph import StateGraph, MessagesState, START, END from langchain\_core.runnables.config import RunnableConfig from langgraph.checkpoint.memory import MemorySaver from langgraph.store.base import BaseStore *\# Initialize the model* model \= ChatOpenAI(model\="gpt-4o", temperature\=0) *\# Schema*  class UserProfile(BaseModel):     """ Profile of a user """     user\_name: str \= Field(description\="The user's preferred name")     user\_location: str \= Field(description\="The user's location")     interests: list \= Field(description\="A list of the user's interests") *\# Create the extractor* trustcall\_extractor \= create\_extractor(     model,     tools\=\[UserProfile\],     tool\_choice\="UserProfile", *\# Enforces use of the UserProfile tool* ) *\# Chatbot instruction* MODEL\_SYSTEM\_MESSAGE \= """You are a helpful assistant with memory that provides information about the user.  If you have memory for this user, use it to personalize your responses. Here is the memory (it may be empty): {memory}""" *\# Extraction instruction* TRUSTCALL\_INSTRUCTION \= """Create or update the memory (JSON doc) to incorporate information from the following conversation:""" def call\_model(state: MessagesState, config: RunnableConfig, store: BaseStore):     """Load memory from the store and use it to personalize the chatbot's response."""          *\# Get the user ID from the config*     user\_id \= config\["configurable"\]\["user\_id"\]     *\# Retrieve memory from the store*     namespace \= ("memory", user\_id)     existing\_memory \= store.get(namespace, "user\_memory")     *\# Format the memories for the system prompt*     if existing\_memory and existing\_memory.value:         memory\_dict \= existing\_memory.value         formatted\_memory \= (             f"Name: {memory\_dict.get('user\_name', 'Unknown')}\\n"             f"Location: {memory\_dict.get('user\_location', 'Unknown')}\\n"             f"Interests: {', '.join(memory\_dict.get('interests', \[\]))}"               )     else:         formatted\_memory \= None     *\# Format the memory in the system prompt*     system\_msg \= MODEL\_SYSTEM\_MESSAGE.format(memory\=formatted\_memory)     *\# Respond using memory as well as the chat history*     response \= model.invoke(\[SystemMessage(content\=system\_msg)\]\+state\["messages"\])     return {"messages": response} def write\_memory(state: MessagesState, config: RunnableConfig, store: BaseStore):     """Reflect on the chat history and save a memory to the store."""          *\# Get the user ID from the config*     user\_id \= config\["configurable"\]\["user\_id"\]     *\# Retrieve existing memory from the store*     namespace \= ("memory", user\_id)     existing\_memory \= store.get(namespace, "user\_memory")              *\# Get the profile as the value from the list, and convert it to a JSON doc*     existing\_profile \= {"UserProfile": existing\_memory.value} if existing\_memory else None           *\# Invoke the extractor*     result \= trustcall\_extractor.invoke({"messages": \[SystemMessage(content\=TRUSTCALL\_INSTRUCTION)\]\+state\["messages"\], "existing": existing\_profile})          *\# Get the updated profile as a dict*     updated\_profile \= result\["responses"\]\[0\].model\_dump()     *\# Save the updated profile*     key \= "user\_memory"     store.put(namespace, key, updated\_profile)  *\# Define the graph* builder \= StateGraph(MessagesState) builder.add\_node("call\_model", call\_model) builder.add\_node("write\_memory", write\_memory) builder.add\_edge(START, "call\_model") builder.add\_edge("call\_model", "write\_memory") builder.add\_edge("write\_memory", END) *\# Store for long-term (across-thread) memory* across\_thread\_memory \= InMemoryStore() *\# Checkpointer for short-term (within-thread) memory* within\_thread\_memory \= MemorySaver() *\# Compile the graph with the checkpointer fir and store* graph \= builder.compile(checkpointer\=within\_thread\_memory, store\=across\_thread\_memory) *\# View* display(Image(graph.get\_graph(xray\=1).draw\_mermaid\_png()))  *\# We supply a thread ID for short-term (within-thread) memory* *\# We supply a user ID for long-term (across-thread) memory*  config \= {"configurable": {"thread\_id": "1", "user\_id": "1"}} *\# User input*  input\_messages \= \[HumanMessage(content\="Hi, my name is Lance")\] *\# Run the graph* for chunk in graph.stream({"messages": input\_messages}, config, stream\_mode\="values"):     chunk\["messages"\]\[\-1\].pretty\_print()  *\# Namespace for the memory to save* user\_id \= "1" namespace \= ("memory", user\_id) existing\_memory \= across\_thread\_memory.get(namespace, "user\_memory") existing\_memory.dict()  |
| :---- |

# Trustcall (handle append item)

# Defining Collection Schema (more files in a folder)

- collection schema to store memories about user interactions.  
- each memory has a single content field

---

## “existing” (requirement)

![][image127]

---

| from pydantic import BaseModel, Field class Memory(BaseModel):     content: str \= Field(description\="The main content of the memory. For example: User expressed interest in learning about French.") class MemoryCollection(BaseModel):     memories: list\[Memory\] \= Field(description\="A list of memories about the user.") from langchain\_core.messages import HumanMessage from langchain\_openai import ChatOpenAI *\# Initialize the model* model \= ChatOpenAI(model\="gpt-4o", temperature\=0) *\# Bind schema to model* model\_with\_structure \= model.with\_structured\_output(MemoryCollection) *\# Invoke the model to produce structured output that matches the schema* memory\_collection \= model\_with\_structure.invoke(\[HumanMessage("My name is Lance. I like to bike.")\]) memory\_collection.memories  |
| :---- |

| \# Save memory to store convert from pydantic model to python dict save dict in store each uuid key refer to a memory import uuid from langgraph.store.memory import InMemoryStore *\# Initialize the in-memory store* in\_memory\_store \= InMemoryStore() *\# Namespace for the memory to save* user\_id \= "1" namespace\_for\_memory \= (user\_id, "memories") *\# Save a memory in* dict  *to namespace as key and value* key \= str(uuid.uuid4()) value \= memory\_collection.memories\[0\].model\_dump() in\_memory\_store.put(namespace\_for\_memory, key, value) key \= str(uuid.uuid4()) value \= memory\_collection.memories\[1\].model\_dump() in\_memory\_store.put(namespace\_for\_memory, key, value)  |
| :---- |

| \# Search from store  for m in in\_memory\_store.search(namespace\_for\_memory):     print(m.dict()) |
| :---- |

---

# Update Collection Schema

| enable\_inserts=True (default) allows append a new item on top of the existing list if exist is empty, will pass a new item enable\_inserts=False if exist is empty, will pass None only for update, won’t append anything Usecase (disable to add irrelevant data, e.g. food) ![][image128] |
| :---- |

## 1\. Initialise **existing\_memories**

| from trustcall import create\_extractor class Memory(BaseModel):     content: str \= Field(description\="The main content of the memory. For example: User expressed interest in learning about French.") *\# Create the extractor* trustcall\_extractor \= create\_extractor(     model,     tools\=\[Memory\],     tool\_choice\="Memory",     enable\_inserts\=True, ) from langchain\_core.messages import HumanMessage, SystemMessage, AIMessage *\# Instruction* instruction \= """Extract memories from the following conversation:""" *\# Conversation* conversation \= \[HumanMessage(content\="Hi, I'm Lance."),                  AIMessage(content\="Nice to meet you, Lance."),                  HumanMessage(content\="This morning I had a nice bike ride in San Francisco.")\] *\# Invoke the extractor* result \= trustcall\_extractor.invoke({"messages": \[SystemMessage(content\=instruction)\] \+ conversation})   *\# We'll save existing memories, giving them an ID, key (tool name), and value* tool\_name \= "Memory" existing\_memories \= \[(str(i), tool\_name, memory.model\_dump()) for i, memory in enumerate(result\["responses"\])\] if result\["responses"\] else None existing\_memories  ![][image129] *\# Update the conversation* updated\_conversation \= \[AIMessage(content\="That's great, did you do after?"),                          HumanMessage(content\="I went to Tartine and ate a croissant."),                                                 AIMessage(content\="What else is on your mind?"),                         HumanMessage(content\="I was thinking about my Japan, and going back this winter\!"),\] *\# Update the instruction* system\_msg \= """Update existing memories and create new ones based on the following conversation:"""  |
| :---- |

Output

![][image130]

\-

## 2\. Update existing\_memories (append new memory)

| *\# Update the conversation* updated\_conversation \= \[AIMessage(content\="That's great, did you do after?"),                          HumanMessage(content\="I went to Tartine and ate a croissant."),                                                 AIMessage(content\="What else is on your mind?"),                         HumanMessage(content\="I was thinking about my Japan, and going back this winter\!"),\] *\# Update the instruction* system\_msg \= """Update existing memories and create new ones based on the following conversation:""" *\# Invoke the extractor with our updated conversation and existing memories* result \= trustcall\_extractor.invoke({"messages": updated\_conversation,                                       "existing": existing\_memories})   |
| :---- |

Output

![][image131]

---

# Full Chatbot Function

**function write\_memroy**

1. initialize exist\_memory  
2. save the new memory to the store  
   ![][image132]

| from IPython.display import Image, display import uuid from langgraph.graph import StateGraph, MessagesState, START, END from langgraph.store.memory import InMemoryStore from langchain\_core.messages import merge\_message\_runs from langchain\_core.messages import HumanMessage, SystemMessage from langchain\_core.runnables.config import RunnableConfig from langgraph.checkpoint.memory import MemorySaver from langgraph.store.base import BaseStore *\# Initialize the model* model \= ChatOpenAI(model\="gpt-4o", temperature\=0) *\# Memory schema* class Memory(BaseModel):     content: str \= Field(description\="The main content of the memory. For example: User expressed interest in learning about French.") *\# Create the Trustcall extractor* trustcall\_extractor \= create\_extractor(     model,     tools\=\[Memory\],     tool\_choice\="Memory",     *\# This allows the extractor to insert new memories*     enable\_inserts\=True, ) *\# Chatbot instruction* MODEL\_SYSTEM\_MESSAGE \= """You are a helpful chatbot. You are designed to be a companion to a user.  You have a long term memory which keeps track of information you learn about the user over time. Current Memory (may include updated memories from this conversation):  {memory}""" *\# Trustcall instruction* TRUSTCALL\_INSTRUCTION \= """Reflect on following interaction.  Use the provided tools to retain any necessary memories about the user.  Use parallel tool calling to handle updates and insertions simultaneously:""" def call\_model(state: MessagesState, config: RunnableConfig, store: BaseStore):     """Load memories from the store and use them to personalize the chatbot's response."""          *\# Get the user ID from the config*     user\_id \= config\["configurable"\]\["user\_id"\]     *\# Retrieve memory from the store*     namespace \= ("memories", user\_id)     memories \= store.search(namespace)     *\# Format the memories for the system prompt*     info \= "\\n".join(f"- {mem.value\['content'\]}" for mem in memories)     system\_msg \= MODEL\_SYSTEM\_MESSAGE.format(memory\=info)     *\# Respond using memory as well as the chat history*     response \= model.invoke(\[SystemMessage(content\=system\_msg)\]\+state\["messages"\])     return {"messages": response} def write\_memory(state: MessagesState, config: RunnableConfig, store: BaseStore):     """Reflect on the chat history and update the memory collection."""          *\# Get the user ID from the config*     user\_id \= config\["configurable"\]\["user\_id"\]     *\# Define the namespace for the memories*     namespace \= ("memories", user\_id)     *\# Retrieve the most recent memories for context*     existing\_items \= store.search(namespace)     *\# Format the existing memories for the Trustcall extractor*     tool\_name \= "Memory"     existing\_memories \= (\[(existing\_item.key, tool\_name, existing\_item.value)                           for existing\_item in existing\_items\]                           if existing\_items                           else None                         )     *\# Merge the chat history and the instruction*     updated\_messages\=list(merge\_message\_runs(messages\=\[SystemMessage(content\=TRUSTCALL\_INSTRUCTION)\] \+ state\["messages"\]))     *\# Invoke the extractor*     result \= trustcall\_extractor.invoke({"messages": updated\_messages,                                          "existing": existing\_memories})     *\# Save the memories from Trustcall to the store*     for r, rmeta in zip(result\["responses"\], result\["response\_metadata"\]):         store.put(namespace,                   rmeta.get("json\_doc\_id", str(uuid.uuid4())),                   r.model\_dump(mode\="json"),             ) *\# Define the graph* builder \= StateGraph(MessagesState) builder.add\_node("call\_model", call\_model) builder.add\_node("write\_memory", write\_memory) builder.add\_edge(START, "call\_model") builder.add\_edge("call\_model", "write\_memory") builder.add\_edge("write\_memory", END) *\# Store for long-term (across-thread) memory* across\_thread\_memory \= InMemoryStore() *\# Checkpointer for short-term (within-thread) memory* within\_thread\_memory \= MemorySaver() *\# Compile the graph with the checkpointer fir and store* graph \= builder.compile(checkpointer\=within\_thread\_memory, store\=across\_thread\_memory) *\# View* display(Image(graph.get\_graph(xray\=1).draw\_mermaid\_png()))  |
| :---- |

[image122]: ../images/image122.png
[image123]: ../images/image123.png
[image124]: ../images/image124.png
[image125]: ../images/image125.png
[image126]: ../images/image126.png
[image127]: ../images/image127.png
[image128]: ../images/image128.png
[image129]: ../images/image129.png
[image130]: ../images/image130.png
[image131]: ../images/image131.png
[image132]: ../images/image132.png
