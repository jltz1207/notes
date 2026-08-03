# MemoryStore (long-term)

## Memory Store (Long-Term Memory)

### Namespace

When storing objects (e.g., memories) in the Store, we provide:

- The namespace for the object, a tuple (similar to directories)  
- the object key (similar to filenames)  
- the object value (similar to file contents)

![][image116]

| Implementation flow 1\. retrieval \[ store.search() \] pull relevant memories, inject them to system prompt 2\. conversation agent may use those memories 3\. extraction \[ store.put() \] memory node analyst the transcript find new fact and save them |
| :---- |

---

## Most Used Code

\*\* namespace is a (user\_id, name)

1. \[ SAVE \] store.put(namespace, key, value)  
2. \[ SEARCH FILE LIST \] store.search(namespace)  
3. \[ SEARCH FILE \] store.get(namespace, key)

---

## Example Code

| \# Save Object to store  import uuid from langgraph.store.memory import InMemoryStore in\_memory\_store \= InMemoryStore()  *\# Namespace for the memory to save* user\_id \= "1" namespace\_for\_memory \= (user\_id, "memories") *\# Save a memory to namespace as key and value* key \= str(uuid.uuid4()) *\# The value needs to be a dictionary*   value \= {"food\_preference" : "I like pizza"} *\# Save the memory* in\_memory\_store.put(namespace\_for\_memory, key, value)  |
| :---- |

| \# Retrieve Object from store  *\# Search*  memories \= in\_memory\_store.search(namespace\_for\_memory) \# getting list\[ Item \] class object memories\[0\].dict() \# model to dict, list of object (includes key, value) ![][image117] *\# Get the memory by namespace and key* memory \= in\_memory\_store.get(namespace\_for\_memory, key) \# getting Item class object memory.dict() ![][image118] |
| :---- |

---

## Code works with BaseStore

- node’s parameter, e.g. config, store, are injected by the graph  
  ![][image119]

| from IPython.display import Image, display from langgraph.checkpoint.memory import MemorySaver from langgraph.graph import StateGraph, MessagesState, START, END from langgraph.store.base import BaseStore from langchain\_core.messages import HumanMessage, SystemMessage from langchain\_core.runnables.config import RunnableConfig *\# Chatbot instruction* MODEL\_SYSTEM\_MESSAGE \= """You are a helpful assistant with memory that provides information about the user.  If you have memory for this user, use it to personalize your responses. Here is the memory (it may be empty): {memory}""" *\# Create new memory from the chat history and any existing memory* CREATE\_MEMORY\_INSTRUCTION \= """"You are collecting information about the user to personalize your responses. CURRENT USER INFORMATION: {memory} INSTRUCTIONS: 1\. Review the chat history below carefully 2\. Identify new information about the user, such as:    \- Personal details (name, location)    \- Preferences (likes, dislikes)    \- Interests and hobbies    \- Past experiences    \- Goals or future plans 3\. Merge any new information with existing memory 4\. Format the memory as a clear, bulleted list 5\. If new information conflicts with existing memory, keep the most recent version Remember: Only include factual information directly stated by the user. Do not make assumptions or inferences. Based on the chat history below, please update the user information:""" def call\_model(state: MessagesState, config: RunnableConfig, store: BaseStore):     """Load memory from the store and use it to personalize the chatbot's response."""          *\# Get the user ID from the config*     user\_id \= config\["configurable"\]\["user\_id"\]     *\# Retrieve memory from the store*     namespace \= ("memory", user\_id)     key \= "user\_memory"     existing\_memory \= store.get(namespace, key)     *\# Extract the actual memory content if it exists and add a prefix*     if existing\_memory:         *\# Value is a dictionary with a memory key*         existing\_memory\_content \= existing\_memory.value.get('memory')     else:         existing\_memory\_content \= "No existing memory found."      *\# Format the memory in the system prompt*     system\_msg \= MODEL\_SYSTEM\_MESSAGE.format(memory\=existing\_memory\_content)          *\# Respond using memory as well as the chat history*     response \= model.invoke(\[SystemMessage(content\=system\_msg)\]\+state\["messages"\])     return {"messages": response} def write\_memory(state: MessagesState, config: RunnableConfig, store: BaseStore):     """Reflect on the chat history and save a memory to the store."""          *\# Get the user ID from the config*     user\_id \= config\["configurable"\]\["user\_id"\]     *\# Retrieve existing memory from the store*     namespace \= ("memory", user\_id)     existing\_memory \= store.get(namespace, "user\_memory")              *\# Extract the memory*     if existing\_memory:         existing\_memory\_content \= existing\_memory.value.get('memory')     else:         existing\_memory\_content \= "No existing memory found."     *\# Format the memory in the system prompt*     system\_msg \= CREATE\_MEMORY\_INSTRUCTION.format(memory\=existing\_memory\_content)     new\_memory \= model.invoke(\[SystemMessage(content\=system\_msg)\]\+state\['messages'\])     *\# Overwrite the existing memory in the store*      key \= "user\_memory"     *\# Write value as a dictionary with a memory key*     store.put(namespace, key, {"memory": new\_memory.content})  *\# Define the graph* builder \= StateGraph(MessagesState) builder.add\_node("call\_model", call\_model) builder.add\_node("write\_memory", write\_memory) builder.add\_edge(START, "call\_model") builder.add\_edge("call\_model", "write\_memory") builder.add\_edge("write\_memory", END) *\# Store for long-term (across-thread) memory* across\_thread\_memory \= InMemoryStore() *\# Checkpointer for short-term (within-thread) memory* within\_thread\_memory \= MemorySaver() *\# Compile the graph with the checkpointer fir and store* graph \= builder.compile(checkpointer\=within\_thread\_memory, store\=across\_thread\_memory) *\# View* display(Image(graph.get\_graph(xray\=1).draw\_mermaid\_png()))  |
| :---- |

---

## short-term working with long-term

| for thread\_id: short-term for user\_id: long-term |
| :---- |

- supply both thread ID and user ID

![][image120]

- access the config here

![][image121]

[image116]: ../images/image116.png
[image117]: ../images/image117.png
[image118]: ../images/image118.png
[image119]: ../images/image119.png
[image120]: ../images/image120.png
[image121]: ../images/image121.png
