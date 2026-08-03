# Checkpointer (short-term)

## Problems: AI has no memory

- By default, AI models (like Gemini or OpenAI) have zero memory. They are stateless.   
- To have a conversation, you would have to repeat your entire life story every time you called. 

## 

| Solution: Checkpointer saves your data to a hard drive.  LangGraph does it using a Checkpointer (like MemorySaver or a Postgres database). (A) thread\_id  save slot (each conversation)  Example: In video game, (e.g., "Slot 1: Jason's Campaign", "Slot 2: Sarah's Campaign") In LangGraph, this is the `thread_id`. It separates your conversation from my conversation so the AI doesn't mix up our data.  (B) The State  In LangGraph, this is your MessagesState (the list of messages, the data pulled from the ToolNode, etc.). (C) The Checkpointer In LangGraph, every time a Node finishes running, the Checkpointer takes a "snapshot" of your State and files it away in the thread\_id folder.  |
| :---- |

## 

## Checkpoint Flow (Example)

![][image94]  
![][image95]  
![][image96]

- **LangGraph** sees the *config\_jason*. It pauses, goes to MemorySaver, and asks, "Do you have data for jason\_thread\_123?"   
- **The Merge**: The Checkpointer hands over the list of 2 messages from earlier. LangGraph takes your new message ("What is my name?") and uses the add\_messages reducer to add it to the list. The list is now 3 messages long.

---

Returning Object 

- **code:** app.getstate(config\_jason)

- **StateSnapshot** Structure (each snapshot in a timeline owns one)

![][image97]

---

## Time Travel

- treat AI execution history like a Git Repository  
- can rewind, fix mistakes

| Concept: Timeline Checkpointer saves a snapshot after every single node. This creates a timeline of `checkpoint_id`s.  Time Travel Flow ![][image98] |
| :---- |

## Example: get history, and rewind

![][image99]

### Example: Read-Write Time travel

![][image100]![][image101]

# basis

## How states are merged?

![][image102]

# External Checkpointer

## SQLite Server Checkpointer (SqliteSaver)

In earlier LangGraph modules, you use an `InMemorySaver` (a simple checkpointer that stores states in RAM). While this is excellent for initial development and testing, any restart wipes out your entire conversation state 

To solve this problem, SqliteSaver replaces the ephemeral storage with a relational SQLite database file on your disk. It stores the execution history, variables, and messages in an organized table structure.

![][image103]

---

## Steps

### (1) SQLite Connection Setup

![][image104]

`check_same_thread=False` is an argument used when creating a database connection. It disables a safety check that prevents the database connection from being used across different threads. 

- tell the Python SQLite wrapper: *"I take responsibility for thread management; do not throw an error if this connection is accessed by a different thread."* 

### (2) Compiling the Graph with the Checkpointer 

![][image105]

### (3) Invoking with Configuration

![][image106]

### Notes

![][image107]  
---

## For Best Practice

**![][image108]**

---

## Persist state (testing)

- restart, and load from sqlite  
- notes: graph is compiled

*\# Create a thread*  
config **\=** {"configurable": {"thread\_id": "1"}}  
graph\_state **\=** graph**.**get\_state(config)  
graph\_state

---

## How checkpointer merge messages?

![][image109]

{'messages': \[HumanMessage(content='Hi, could you please tell me a joke?', additional\_kwargs={}, response\_metadata={}, id='bfca1740-d4ac-4ab6-a1c9-3a3317d73ac0'), HumanMessage(content='Hi, could you please tell me a joke?', additional\_kwargs={}, response\_metadata={}, id='1dc7cbb9-ac90-4f15-90bb-18a22c3f4b0b'), AIMessage(content='Why did the scarecrow win an award?\\n\\nBecause he was outstanding in his field\!', additional\_kwargs={}, response\_metadata={'finish\_reason': 'STOP', 'model\_name': 'gemini-2.5-flash', 'safety\_ratings': \[\], 'model\_provider': 'google\_genai'}, id='lc\_run--019e0363-04d5-78b1-ad45-89152385f4f9-0', tool\_calls=\[\], invalid\_tool\_calls=\[\], usage\_metadata={'input\_tokens': 22, 'output\_tokens': 53, 'total\_tokens': 75, 'input\_token\_details': {'cache\_read': 0}, 'output\_token\_details': {'reasoning': 35}}), HumanMessage(content='Tell me another one please', additional\_kwargs={}, response\_metadata={}, id='f2f90f96-521a-482c-9cea-2654d5346ee4'), AIMessage(content="Why don't scientists trust atoms?\\n\\nBecause they make up everything\!", additional\_kwargs={}, response\_metadata={'finish\_reason': 'STOP', 'model\_name': 'gemini-2.5-flash', 'safety\_ratings': \[\], 'model\_provider': 'google\_genai'}, id='lc\_run--019e036d-9b0e-7473-95a1-ad04ee49ba1e-0', tool\_calls=\[\], invalid\_tool\_calls=\[\], usage\_metadata={'input\_tokens': 47, 'output\_tokens': 38, 'total\_tokens': 85, 'input\_token\_details': {'cache\_read': 0}, 'output\_token\_details': {'reasoning': 23}})\], 'user\_id': '6b25a050-dd61-49af-8ed8-af06034a5f8f'}  
---

## Postgre Connection

![][image110]

from psycopg\_pool import ConnectionPool  
from langgraph.checkpoint.postgres import PostgresSaver

---

## Database URL Format

![][image111]

### Example (Local)

postgresql://postgres:password@localhost:5432/my\_db 

### Example (Prod)

postgresql://admin:secret\_key@db-instance.cluster-xyz.us-east-1.rds.amazonaws.com:5432/production\_db?sslmode=verify-full   
---

## Setup()

ensure database is ready to store data

- table creation  
- migration

## Connection Pool

- ConnectionPool is a manager that keeps a cache of open database connections ready to be reused.

### Without Pool (list of actions have to be done)

- The app has to “handshake” with the database to open a new connection in everytime (saving state)

- database has to verify credentials and allocate memory  
    
- the app saves the data and closes the connection

### Why don’t just keep one open connection and reuse it?

- **Single Lane Problem (Concurrency)**  
* only execute one query at a time  
* User A saving state, B also. B has to wait until A’s finish.

  With a Pool, User A takes Connection \#1, and User B takes Connection \#2. They both get served instantly.

- **Thread Safety**  
* If two parts of code use the same connection, DB throw an error like “connection in use.

- **Resilience and “Auto-Healing”**  
* When one connection dies, the whole app crashes.  
* **Connection Pool:** The pool manages this for you. If a connection in the pool dies, the pool silently throws it away and creates a fresh one the next time you ask for a connection.

- **LangGraph's "Asynchronous" Nature**  
* **LangGraph** is often run using asyncio to handle multiple nodes or streaming responses.  
* In an async environment, your code is constantly jumping between tasks. A single connection would become a bottleneck, forcing your high-speed asynchronous code to **stop and wait in a single-file line for the database.**

---

## Managing connections between your application logic and the LangGraph Checkpointer

### (A) Shared Pool Strategy (Recommend)

The most efficient way is to create one ConnectionPool and pass it to both your application code and the PostgresSaver. This prevents your app from competing with itself for database "slots."

![][image112]

---

[image94]: ../images/image94.png
[image95]: ../images/image95.png
[image96]: ../images/image96.png
[image97]: ../images/image97.png
[image98]: ../images/image98.png
[image99]: ../images/image99.png
[image100]: ../images/image100.png
[image101]: ../images/image101.png
[image102]: ../images/image102.png
[image103]: ../images/image103.png
[image104]: ../images/image104.png
[image105]: ../images/image105.png
[image106]: ../images/image106.png
[image107]: ../images/image107.png
[image108]: ../images/image108.png
[image109]: ../images/image109.png
[image110]: ../images/image110.png
[image111]: ../images/image111.png
[image112]: ../images/image112.png
