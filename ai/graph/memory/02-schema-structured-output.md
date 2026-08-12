# Schema (with\_structured\_output)

## User Profile (stored inside value)

- define UserProfile  
- save and search userProfile

| from typing import TypedDict, List class UserProfile(TypedDict):     """User profile schema with typed fields"""     user\_name: str  *\# The user's preferred name*     interests: List\[str\]  *\# A list of the user's interests*  *\# TypedDict instance* user\_profile: UserProfile \= {     "user\_name": "Lance",     "interests": \["biking", "technology", "coffee"\] }  import uuid from langgraph.store.memory import InMemoryStore *\# Initialize the in-memory store* in\_memory\_store \= InMemoryStore() *\# Namespace for the memory to save* user\_id \= "1" namespace\_for\_memory \= (user\_id, "memory") *\# Save a memory to namespace as key and value* key \= "user\_profile" value \= user\_profile in\_memory\_store.put(namespace\_for\_memory, key, value)  *\# Search*  for m in in\_memory\_store.search(namespace\_for\_memory):     print(m.dict())  *\# Get the memory by namespace and key* profile \= in\_memory\_store.get(namespace\_for\_memory, "user\_profile") profile.value  |
| :---- |

## ---

## Chatbot with profile schema

- create memories from a user chat

Get **Profile Schema** from list of msg

| from pydantic import BaseModel, Field from langchain\_core.messages import HumanMessage from langchain\_openai import ChatOpenAI *\# Initialize the model* model \= ChatOpenAI(model\="gpt-4o", temperature\=0) *\# Bind schema to model* model\_with\_structure \= model.with\_structured\_output(UserProfile) *\# Invoke the model to produce structured output that matches the schema* structured\_output \= model\_with\_structure.invoke(\[HumanMessage("My name is Lance, I like to bike.")\]) structured\_output  |
| :---- |

Pass memory to model & write memory **(PROMPT)**

| from IPython.display import Image, display from langgraph.checkpoint.memory import MemorySaver from langgraph.graph import StateGraph, MessagesState, START, END from langgraph.store.base import BaseStore from langchain\_core.messages import HumanMessage, SystemMessage, AIMessage from langchain\_core.runnables.config import RunnableConfig *\# Chatbot instruction* MODEL\_SYSTEM\_MESSAGE \= """You are a helpful assistant with memory that provides information about the user.  If you have memory for this user, use it to personalize your responses. Here is the memory (it may be empty): {memory}""" *\# Create new memory from the chat history and any existing memory* CREATE\_MEMORY\_INSTRUCTION \= """Create or update a user profile memory based on the user's chat history.  This will be saved for long-term memory. If there is an existing memory, simply update it.  Here is the existing memory (it may be empty): {memory}""" def call\_model(state: MessagesState, config: RunnableConfig, store: BaseStore):     """Load memory from the store and use it to personalize the chatbot's response."""          *\# Get the user ID from the config*     user\_id \= config\["configurable"\]\["user\_id"\]     *\# Retrieve memory from the store*     namespace \= ("memory", user\_id)     existing\_memory \= store.get(namespace, "user\_memory")     *\# Format the memories for the system prompt*     if existing\_memory and existing\_memory.value:         memory\_dict \= existing\_memory.value         formatted\_memory \= (             f"Name: {memory\_dict.get('user\_name', 'Unknown')}\\n"             f"Interests: {', '.join(memory\_dict.get('interests', \[\]))}"         )     else:         formatted\_memory \= None     *\# Format the memory in the system prompt*     system\_msg \= MODEL\_SYSTEM\_MESSAGE.format(memory\=formatted\_memory)     *\# Respond using memory as well as the chat history*     response \= model.invoke(\[SystemMessage(content\=system\_msg)\]\+state\["messages"\])     return {"messages": response} def write\_memory(state: MessagesState, config: RunnableConfig, store: BaseStore):     """Reflect on the chat history and save a memory to the store."""          *\# Get the user ID from the config*     user\_id \= config\["configurable"\]\["user\_id"\]     *\# Retrieve existing memory from the store*     namespace \= ("memory", user\_id)     existing\_memory \= store.get(namespace, "user\_memory")     *\# Format the memories for the system prompt*     if existing\_memory and existing\_memory.value:         memory\_dict \= existing\_memory.value         formatted\_memory \= (             f"Name: {memory\_dict.get('user\_name', 'Unknown')}\\n"             f"Interests: {', '.join(memory\_dict.get('interests', \[\]))}"         )     else:         formatted\_memory \= None              *\# Format the existing memory in the instruction*     system\_msg \= CREATE\_MEMORY\_INSTRUCTION.format(memory\=formatted\_memory)     *\# Invoke the model to produce structured output that matches the schema*     new\_memory \= model\_with\_structure.invoke(\[SystemMessage(content\=system\_msg)\]\+state\['messages'\])     *\# Overwrite the existing use profile memory*     key \= "user\_memory"     store.put(namespace, key, new\_memory) *\# Define the graph* builder \= StateGraph(MessagesState) builder.add\_node("call\_model", call\_model) builder.add\_node("write\_memory", write\_memory) builder.add\_edge(START, "call\_model") builder.add\_edge("call\_model", "write\_memory") builder.add\_edge("write\_memory", END) *\# Store for long-term (across-thread) memory* across\_thread\_memory \= InMemoryStore() *\# Checkpointer for short-term (within-thread) memory* within\_thread\_memory \= MemorySaver() *\# Compile the graph with the checkpointer fir and store* graph \= builder.compile(checkpointer\=within\_thread\_memory, store\=across\_thread\_memory) *\# View* display(Image(graph.get\_graph(xray\=1).draw\_mermaid\_png()))  |
| :---- |

---

## Problems: Complexity ceiling

1. If an LLM is 99% correct but omits one required nested key (like `semaphore`), the entire operation fails. Pydantic throws a `ValidationError`, and you get **zero data**. In a production environment, this makes the system unreliable   
     
2. regenerate \=\> waste tokens

| from typing import List, Optional class OutputFormat(BaseModel):     preference: str     sentence\_preference\_revealed: str class TelegramPreferences(BaseModel):     preferred\_encoding: Optional\[List\[OutputFormat\]\] \= None     favorite\_telegram\_operators: Optional\[List\[OutputFormat\]\] \= None     preferred\_telegram\_paper: Optional\[List\[OutputFormat\]\] \= None class MorseCode(BaseModel):     preferred\_key\_type: Optional\[List\[OutputFormat\]\] \= None     favorite\_morse\_abbreviations: Optional\[List\[OutputFormat\]\] \= None class Semaphore(BaseModel):     preferred\_flag\_color: Optional\[List\[OutputFormat\]\] \= None     semaphore\_skill\_level: Optional\[List\[OutputFormat\]\] \= None class TrustFallPreferences(BaseModel):     preferred\_fall\_height: Optional\[List\[OutputFormat\]\] \= None     trust\_level: Optional\[List\[OutputFormat\]\] \= None     preferred\_catching\_technique: Optional\[List\[OutputFormat\]\] \= None class CommunicationPreferences(BaseModel):     telegram: TelegramPreferences     morse\_code: MorseCode     semaphore: Semaphore  class UserPreferences(BaseModel):     communication\_preferences: CommunicationPreferences     trust\_fall\_preferences: TrustFallPreferences class TelegramAndTrustFallPreferences(BaseModel):     pertinent\_user\_preferences: UserPreferences  |
| :---- |

Error:

1 validation error for TelegramAndTrustFallPreferences

pertinent\_user\_preferences.communication\_preferences.semaphore

  Input should be a valid dictionary or instance of Semaphore \[type=model\_type, input\_value=None, input\_type=NoneType\]

    For further information visit https://errors.pydantic.dev/2.9/v/model\_type

---

