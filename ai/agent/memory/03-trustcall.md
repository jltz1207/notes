# TrustCall Basics

## TrustCall

- developed by LangChain team to solve the above problem  
- a smart mediator between LLM and database (like the LangGraph Store)

### Core problem to solve

- Standard llm tries to rewrite the entire llm JSON object

**The Risk:** If the profile is 50 fields long, the LLM might hallucinate a value, change a field it wasn't supposed to, or fail a Pydantic validation because it forgot a single bracket.

**The Trustcall Solution:** It uses **JSON Patches**. Instead of rewriting the whole profile, it identifies the specific "delta" (the change) and updates only that specific line.

### PatchDoc

- system-generated tool used behind the scenes by the Trustcall library  
- allows an AI agent to modify only the specific fields that need updating  
- achieves this by using a standardized web protocol called **JSON Patch** 

### Key Features

**A. Surgical Updates (PatchDoc)**

Trustcall doesn't just "create" or "delete." It can **Update**.

If a user says, *"Actually, change my primary color to Red,"* Trustcall generates a `PatchDoc` command. It tells the system: *"Go to Document ID #123 and change the value at path `/design/color` to `#FF0000`."* This keeps the rest of the data safe and untouched.

**B. Self-Healing Validation**

If the LLM generates a response that violates your Pydantic schema, Trustcall doesn't crash your program. It automatically:

1. **Catches** the validation error.
2. **Feeds** the error back to the LLM.
3. **Asks** the LLM to fix its own mistake.

This makes your AI pipeline significantly more robust for production.

**C. Multi-Document Management**

Trustcall is excellent at "sorting" information. When it processes a conversation, it can simultaneously:

- **Create** a new memory about a user's hobby.
- **Update** an existing memory about their job title.
- **Discard** irrelevant small talk.

---

## TrustCall for create schema

- use **create\_extractor**, passing in the model, output schema   
- can pass json, dict, pydantic model  
- uses tool calling to produce structured output   
- include schema name in tool\_choice (force trustcall to produce structured output)

| from trustcall import create\_extractor *\# Schema*  class UserProfile(BaseModel):     """User profile schema with typed fields"""     user\_name: str \= Field(description\="The user's preferred name")     interests: List\[str\] \= Field(description\="A list of the user's interests") *\# Initialize the model* model \= ChatOpenAI(model\="gpt-4o", temperature\=0) *\# Create the extractor* trustcall\_extractor \= create\_extractor(     model,     tools\=\[UserProfile\],     tool\_choice\="UserProfile" ) *\# Instruction* system\_msg \= "Extract the user profile from the following conversation" *\# Invoke the extractor* result \= trustcall\_extractor.invoke({"messages": \[SystemMessage(content\=system\_msg)\]\+conversation})   |
| :---- |

(Response Type)

```
messages: The list of AIMessages that contain the tool calls.
responses: The resulting parsed tool calls that match our schema.
response_metadata: Applicable if updating existing tool calls. It says which of the responses correspond to which of the existing objects.
```

(Output)

```python
for m in result["messages"]:
    m.pretty_print()

# ============================== Ai Message ==============================
Tool Calls:
  UserProfile (call_spGGUsoaUFXU7oOrUNCASzfL)
 Call ID: call_spGGUsoaUFXU7oOrUNCASzfL
  Args:
    user_name: Lance
    interests: ['biking around San Francisco']

schema = result["responses"]
schema

[UserProfile(user_name='Lance', interests=['biking around San Francisco'])]

schema[0].model_dump()

{'user_name': 'Lance', 'interests': ['biking around San Francisco']}

result["response_metadata"]

[{'id': 'call_spGGUsoaUFXU7oOrUNCASzfL'}]
```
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

```python
for m in result["messages"]:
    m.pretty_print()

# ============================== Ai Message ==============================
Tool Calls:
  UserProfile (call_WeZl0ACfQStxblim0ps8LNKT)
 Call ID: call_WeZl0ACfQStxblim0ps8LNKT
  Args:
    user_name: Lance
    interests: ['biking', 'visiting bakeries']

result["response_metadata"]

[{'id': 'call_WeZl0ACfQStxblim0ps8LNKT'}]

updated_schema = result["responses"][0]
updated_schema.model_dump()

{'user_name': 'Lance', 'interests': ['biking', 'visiting bakeries']}
```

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

## "existing" (requirement)

Trustcall requires a list of 3-element tuples structured exactly like this:

```python
(existing_item.key, tool_name, existing_item.value)
```

Let's look at why each piece is mandatory for Trustcall to do its job:

- `existing_item.key` **(The ID):** Trustcall needs the database document's unique identifier (like a UUID string). If the LLM decides to edit this specific memory, Trustcall uses this key to generate a JSON patch targeted to that *exact* file.
- `tool_name` **(The Schema Mapping):** This tells Trustcall *which* Pydantic schema model governs this piece of data. If your extractor uses multiple different tools (e.g., a `Memory` tool, a `Preference` tool, and a `To-Do` tool), this string ensures Trustcall validates the value dictionary against the correct blueprint.
- `existing_item.value` **(The Data Payload):** The raw JSON/dictionary data representing the memory itself (e.g., `{"content": "Lance loves biking in SF"}`). This is fed back to the LLM as the "current state" so the model knows what information it is modifying.

---

| from pydantic import BaseModel, Field class Memory(BaseModel):     content: str \= Field(description\="The main content of the memory. For example: User expressed interest in learning about French.") class MemoryCollection(BaseModel):     memories: list\[Memory\] \= Field(description\="A list of memories about the user.") from langchain\_core.messages import HumanMessage from langchain\_openai import ChatOpenAI *\# Initialize the model* model \= ChatOpenAI(model\="gpt-4o", temperature\=0) *\# Bind schema to model* model\_with\_structure \= model.with\_structured\_output(MemoryCollection) *\# Invoke the model to produce structured output that matches the schema* memory\_collection \= model\_with\_structure.invoke(\[HumanMessage("My name is Lance. I like to bike.")\]) memory\_collection.memories  |
| :---- |

| \# Save memory to store convert from pydantic model to python dict save dict in store each uuid key refer to a memory import uuid from langgraph.store.memory import InMemoryStore *\# Initialize the in-memory store* in\_memory\_store \= InMemoryStore() *\# Namespace for the memory to save* user\_id \= "1" namespace\_for\_memory \= (user\_id, "memories") *\# Save a memory in* dict  *to namespace as key and value* key \= str(uuid.uuid4()) value \= memory\_collection.memories\[0\].model\_dump() in\_memory\_store.put(namespace\_for\_memory, key, value) key \= str(uuid.uuid4()) value \= memory\_collection.memories\[1\].model\_dump() in\_memory\_store.put(namespace\_for\_memory, key, value)  |
| :---- |

| \# Search from store  for m in in\_memory\_store.search(namespace\_for\_memory):     print(m.dict()) |
| :---- |

---

# Update Collection Schema

enable\_inserts=True (default) allows append a new item on top of the existing list if exist is empty, will pass a new item.
enable\_inserts=False if exist is empty, will pass None only for update, won't append anything.
Usecase (disable to add irrelevant data, e.g. food):

```json
[
  {"id": "primary_color", "value": "#0000FF"},
  {"id": "font_family", "value": "Inter"}
]
```

## 1\. Initialise **existing\_memories**

| from trustcall import create\_extractor class Memory(BaseModel):     content: str \= Field(description\="The main content of the memory. For example: User expressed interest in learning about French.") *\# Create the extractor* trustcall\_extractor \= create\_extractor(     model,     tools\=\[Memory\],     tool\_choice\="Memory",     enable\_inserts\=True, ) from langchain\_core.messages import HumanMessage, SystemMessage, AIMessage *\# Instruction* instruction \= """Extract memories from the following conversation:""" *\# Conversation* conversation \= \[HumanMessage(content\="Hi, I'm Lance."),                  AIMessage(content\="Nice to meet you, Lance."),                  HumanMessage(content\="This morning I had a nice bike ride in San Francisco.")\] *\# Invoke the extractor* result \= trustcall\_extractor.invoke({"messages": \[SystemMessage(content\=instruction)\] \+ conversation})   *\# We'll save existing memories, giving them an ID, key (tool name), and value* tool\_name \= "Memory" existing\_memories \= \[(str(i), tool\_name, memory.model\_dump()) for i, memory in enumerate(result\["responses"\])\] if result\["responses"\] else None existing\_memories

```python
[('0',
  'Memory',
  {'content': 'Lance had a nice bike ride in San Francisco this morning.'})]
```

*\# Update the conversation* updated\_conversation \= \[AIMessage(content\="That's great, did you do after?"),                          HumanMessage(content\="I went to Tartine and ate a croissant."),                                                 AIMessage(content\="What else is on your mind?"),                         HumanMessage(content\="I was thinking about my Japan, and going back this winter\!"),\] *\# Update the instruction* system\_msg \= """Update existing memories and create new ones based on the following conversation:"""  |
| :---- |

Output

```python
# Messages contain the tool calls
for m in result["messages"]:
    m.pretty_print()

# ============================== Ai Message ==============================
Tool Calls:
  Memory (call_Pj4kctFlpg9TgcMBfMH33N30)
 Call ID: call_Pj4kctFlpg9TgcMBfMH33N30
  Args:
    content: Lance had a nice bike ride in San Francisco this morning.

# Responses contain the memories that adhere to the schema
for m in result["responses"]:
    print(m)

content='Lance had a nice bike ride in San Francisco this morning.'

# Metadata contains the tool call
for m in result["response_metadata"]:
    print(m)

{'id': 'call_Pj4kctFlpg9TgcMBfMH33N30'}
```

\-

## 2\. Update existing\_memories (append new memory)

| *\# Update the conversation* updated\_conversation \= \[AIMessage(content\="That's great, did you do after?"),                          HumanMessage(content\="I went to Tartine and ate a croissant."),                                                 AIMessage(content\="What else is on your mind?"),                         HumanMessage(content\="I was thinking about my Japan, and going back this winter\!"),\] *\# Update the instruction* system\_msg \= """Update existing memories and create new ones based on the following conversation:""" *\# Invoke the extractor with our updated conversation and existing memories* result \= trustcall\_extractor.invoke({"messages": updated\_conversation,                                       "existing": existing\_memories})   |
| :---- |

Output

```python
# Messages from the model indicate two tool calls were made
for m in result["messages"]:
    m.pretty_print()

# ================================== Ai Message ==================================
Tool Calls:
  Memory (call_vxks0YH1hwUxkghv4f5zdkTr)
 Call ID: call_vxks0YH1hwUxkghv4f5zdkTr
  Args:
    content: Lance had a nice bike ride in San Francisco this morning. He went to Tartine and ate a croissant. He was thinking about his trip to Japan and going back this winter!
  Memory (call_Y4S3poQgFmDfPy2ExPaMRk8g)
 Call ID: call_Y4S3poQgFmDfPy2ExPaMRk8g
  Args:
    content: Lance went to Tartine and ate a croissant. He was thinking about his trip to Japan and going back this winter!

# Responses contain the memories that adhere to the schema
for m in result["responses"]:
    print(m)

content='Lance had a nice bike ride in San Francisco this morning. He went to Tartine and ate a croissant. He was thinking about his trip to Japan and going back this winter!'
content='Lance went to Tartine and ate a croissant. He was thinking about his trip to Japan and going back this winter!'

This tells us that we updated the first memory in the collection by specifying the json_doc_id.

# Metadata contains the tool call
for m in result["response_metadata"]:
    print(m)

{'id': 'call_vxks0YH1hwUxkghv4f5zdkTr', 'json_doc_id': '0'}
{'id': 'call_Y4S3poQgFmDfPy2ExPaMRk8g'}
```

---

# Full Chatbot Function

**function write\_memroy**

1. initialize exist\_memory  
2. save the new memory to the store

```python
# Save the memories from Trustcall to the store
for r, rmeta in zip(result["responses"], result["response_metadata"]):
    store.put(namespace,
              rmeta.get("json_doc_id", str(uuid.uuid4())),
              r.model_dump(mode="json"),
        )
```

| from IPython.display import Image, display import uuid from langgraph.graph import StateGraph, MessagesState, START, END from langgraph.store.memory import InMemoryStore from langchain\_core.messages import merge\_message\_runs from langchain\_core.messages import HumanMessage, SystemMessage from langchain\_core.runnables.config import RunnableConfig from langgraph.checkpoint.memory import MemorySaver from langgraph.store.base import BaseStore *\# Initialize the model* model \= ChatOpenAI(model\="gpt-4o", temperature\=0) *\# Memory schema* class Memory(BaseModel):     content: str \= Field(description\="The main content of the memory. For example: User expressed interest in learning about French.") *\# Create the Trustcall extractor* trustcall\_extractor \= create\_extractor(     model,     tools\=\[Memory\],     tool\_choice\="Memory",     *\# This allows the extractor to insert new memories*     enable\_inserts\=True, ) *\# Chatbot instruction* MODEL\_SYSTEM\_MESSAGE \= """You are a helpful chatbot. You are designed to be a companion to a user.  You have a long term memory which keeps track of information you learn about the user over time. Current Memory (may include updated memories from this conversation):  {memory}""" *\# Trustcall instruction* TRUSTCALL\_INSTRUCTION \= """Reflect on following interaction.  Use the provided tools to retain any necessary memories about the user.  Use parallel tool calling to handle updates and insertions simultaneously:""" def call\_model(state: MessagesState, config: RunnableConfig, store: BaseStore):     """Load memories from the store and use them to personalize the chatbot's response."""          *\# Get the user ID from the config*     user\_id \= config\["configurable"\]\["user\_id"\]     *\# Retrieve memory from the store*     namespace \= ("memories", user\_id)     memories \= store.search(namespace)     *\# Format the memories for the system prompt*     info \= "\\n".join(f"- {mem.value\['content'\]}" for mem in memories)     system\_msg \= MODEL\_SYSTEM\_MESSAGE.format(memory\=info)     *\# Respond using memory as well as the chat history*     response \= model.invoke(\[SystemMessage(content\=system\_msg)\]\+state\["messages"\])     return {"messages": response} def write\_memory(state: MessagesState, config: RunnableConfig, store: BaseStore):     """Reflect on the chat history and update the memory collection."""          *\# Get the user ID from the config*     user\_id \= config\["configurable"\]\["user\_id"\]     *\# Define the namespace for the memories*     namespace \= ("memories", user\_id)     *\# Retrieve the most recent memories for context*     existing\_items \= store.search(namespace)     *\# Format the existing memories for the Trustcall extractor*     tool\_name \= "Memory"     existing\_memories \= (\[(existing\_item.key, tool\_name, existing\_item.value)                           for existing\_item in existing\_items\]                           if existing\_items                           else None                         )     *\# Merge the chat history and the instruction*     updated\_messages\=list(merge\_message\_runs(messages\=\[SystemMessage(content\=TRUSTCALL\_INSTRUCTION)\] \+ state\["messages"\]))     *\# Invoke the extractor*     result \= trustcall\_extractor.invoke({"messages": updated\_messages,                                          "existing": existing\_memories})     *\# Save the memories from Trustcall to the store*     for r, rmeta in zip(result\["responses"\], result\["response\_metadata"\]):         store.put(namespace,                   rmeta.get("json\_doc\_id", str(uuid.uuid4())),                   r.model\_dump(mode\="json"),             ) *\# Define the graph* builder \= StateGraph(MessagesState) builder.add\_node("call\_model", call\_model) builder.add\_node("write\_memory", write\_memory) builder.add\_edge(START, "call\_model") builder.add\_edge("call\_model", "write\_memory") builder.add\_edge("write\_memory", END) *\# Store for long-term (across-thread) memory* across\_thread\_memory \= InMemoryStore() *\# Checkpointer for short-term (within-thread) memory* within\_thread\_memory \= MemorySaver() *\# Compile the graph with the checkpointer fir and store* graph \= builder.compile(checkpointer\=within\_thread\_memory, store\=across\_thread\_memory) *\# View* display(Image(graph.get\_graph(xray\=1).draw\_mermaid\_png()))  |
| :---- |

