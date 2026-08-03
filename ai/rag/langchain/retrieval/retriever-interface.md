# Retriever

# Retriever (interface)

In programming, we use the word Interface or Abstract Class to describe a universal blueprint.

In LangChain, the "Retriever" blueprint only says one thing 

- "If you hand me a string query, I promise to return a list of text chunks." 

---

## 4 Different Machines (under Retriever interface)

**Vector Store Retriever:** When you run `vector_store.as_retriever()`, you are telling the remote: *"When I press `Fetch Data`, go talk to my **Chroma vector database**, run an ANN similarity search, and bring back the chunks."*

**A Search Engine Retriever:** You can initialize a `TavilySearchAPIRetriever`. When you press `Fetch Data`, this retriever doesn't touch a vector database at all. It fires an HTTP request to   
**Google/Tavily Search**, grabs the top 3 web pages, and returns them as text chunks.

**A SQL Database Retriever:** You can write a custom retriever where pressing `Fetch Data` executes a traditional `SELECT * FROM welfare_reports WHERE text LIKE '%query%'` inside a **PostgreSQL database**.

**A Local File Retriever:** You can have a retriever that simply opens a **local `notes.txt` file**, loops through the lines using basic Python string matching, and returns the sentences that match.

![][image16]

---

## Benefit from this

- Frameworks use this abstraction so that the rest of your application code doesn't have to change if your infrastructure changes   
- it is a runnable

# as\_retriever

# as\_retriever

- a utility method that transforms a **Vector Store** object into a **Retriever** object   
- shifting an object from a passive data repository into an active, standardized component that can be plugged into a LangChain pipeline, agent, or chain.

---

# **similarity\_search** vs **as\_retriever**

## Low-Level Access 

- Input: database-specific parameters 

vector\_store.similarity\_search(query, k=4, filter={...})  
vector\_store.max\_marginal\_relevance\_search(...)

\- \- \- \- \- \-

## Retriever Interface (High-Level Framework Standard) 

When you use `as_retriever`, you are creating an object that fits perfectly into a **Chain**, allowing the AI to automatically "fetch" its own context before it speaks. 

- Input: query prompt  
- It doesn't care *where* the data comes from (it could be a vector database, a Google Search API, a SQL database, or a local text file) 

retriever.invoke(query) 

\- \- \- \- \- \-

| Operational Axis | vector\_store.similarity\_search() | retriever \= vector\_store.as\_retriever() |
| :---- | :---- | :---- |
| **What it actually is** | A direct class method that queries an index. | A factory method that instantiates a wrapper component. |
| **Execution Timing** | **Immediate.** Hits the database the microsecond it runs. | **Deferred.** Executes only when .invoke() is called. |
| **Return Payload** | A static Python list\[Document\]. | A VectorStoreRetriever object (a Runnable). |
| **Pipeline Compatibility** | Cannot be easily placed inside an LCEL chain. | Plugs natively into LCEL chains, Agents, and Graphs. |
| **Algorithm Flexibility** | Hardcoded to basic vector distance matching. | Can alternate strategies via search\_type="mmr" or thresholds. |

---

# retriever.invoke(*query*)

- primary command used to tell your retriever to "Go get the data."

## Steps

![][image17]

## Returning Object

- list of documents

![][image18]

## Code

query \= "Tell me about the 401k match."   
docs \= retriever.invoke(query) 

---

[image16]: ../images/image16.png
[image17]: ../images/image17.png
[image18]: ../images/image18.png
