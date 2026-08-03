# Connect to LangGraph host

# setup connection

## Main endpoints

* **Runs**: Atomic agent executions  
* **Threads**: Multi-turn interactions or human in the loop  
* **Store**: Long-term memory

## Setup Connection

![][image244]

- the `client` variable acts as a remote control for your deployed Docker image. You can use it to create threads, trigger runs, or stream tokens   
- **The SDK** opens a persistent connection channel directly to your **Docker Container** 

# thread lifecycle

# Thread Lifecycle Management 

## Create thread

thread **\=** **await** client**.**threads**.**create()  
thread  
![][image245]

---

## Get thread

- retrieve info and config (no value)

info \= await client.threads.get(thread\["thread\_id"\])  
info  
![][image246]

---

##  Copy Thread

- copy a fork for an existing thread  
- which keeps the existing thread’s history, allow us to create the independent runs

*\# Copy the thread*  
copied\_thread **\=** **await** client**.**threads**.**copy(thread\['thread\_id'\])

*\# Check the state of the copied thread*  
copied\_thread\_state **\=** **await** client**.**threads**.**get\_state(copied\_thread\['thread\_id'\])  
**for** m **in** convert\_to\_messages(copied\_thread\_state\['values'\]\['messages'\]):  
    m**.**pretty\_print()

![][image247]

- getting different thread\_id

![][image248]

---

## Update metadata parameteres

![][image249]  
---

## Delete threads

![][image250]

---

# State and History Management 

## Get threads History

- 0: latest  
- \-1: oldest  
- a list storing state


*\# Get the history of the thread*  
states **\=** **await** client**.**threads**.**get\_history(thread\['thread\_id'\])

| When will each state save to history? After *Every* Node Execution (The Standard Flow)  If your graph has three nodes running in sequence (Node\_A $\\rightarrow$ Node\_B $\\rightarrow$ Node\_C), LangGraph will execute Node\_A, merge its outputs into the state, and immediately commit a checkpoint to the database before ever starting Node\_B.  Step 0 oldest history (checkpoint 0 )  is the preflight  ![][image251] |
| :---- |

---

## Get State

thread2 \= await client.threads.create()  
thread2\_state \= await client.threads.get\_state(thread2\['thread\_id'\])  
thread2\_state

![][image252]  
---

## Update State 

- merge state   
* replace standard variable  
- string, int, …  
* append for annotated list (

  ![][image253]

- update to specific checkpoint (can be used for time travel)

- return config, similar to location receipt

forked\_input **\=** {"messages":   
HumanMessage(content**\=**"Give me a summary of all ToDos that need to be done in the next week.", id**\=**to\_fork\['values'\]\['messages'\]\[0\]\['id'\])  
}

*\# Update the state, creating a new checkpoint in the thread*  
forked\_config **\=** **await** client**.**threads**.**update\_state(  
    thread\["thread\_id"\],  
    forked\_input,  
    checkpoint\_id**\=**to\_fork\['checkpoint\_id'\] 

| By default, if you don't provide a checkpoint\_id, LangGraph assumes you want to update the current, latest state. The "Forking" Analogy (Git Branches) Think of your LangGraph thread history exactly like a Git commit history. Every node execution and every state change is a commit. If an agent took a wrong turn at Step 2, you don't want to try and fix it at Step 5\. You want to go back to Step 2, change the input, and start a new timeline. Without `checkpoint_id`: You are adding a new commit to the end of the `main` branch. With `checkpoint_id`: You are checking out an old commit, changing a file, and creating a forked branch.  |
| :---- |

| Passing the config (like what did in development) ![][image254] Why this works perfectly: Unpacking `config["configurable"]` translates under the hood to explicitly passing `thread_id="..."` and `checkpoint_id="..."`, satisfying the SDK's strict keyword argument requirements and preventing `TypeError` or `KeyError`.  |
| :---- |

---

## prune 

- **`prune(thread_id, strategy=None)`** Cleans up old checkpoints within a thread while either keeping the latest state intact or clearing out redundant history steps. 

![][image255]

- keep one checkpoint only (strategy=”recent”) 

---

# Thread Search & Metrics 

### search(metadata=None, status=None, limit=None, offset=None)

- This method returns an array of thread objects that match your filters.   
  ![][image256]


### count(metadata=None, status=None)

- returns a single integer representing the exact number of threads that match your filters.   
  ![][image257]

[image244]: ../images/image244.png
[image245]: ../images/image245.png
[image246]: ../images/image246.png
[image247]: ../images/image247.png
[image248]: ../images/image248.png
[image249]: ../images/image249.png
[image250]: ../images/image250.png
[image251]: ../images/image251.png
[image252]: ../images/image252.png
[image253]: ../images/image253.png
[image254]: ../images/image254.png
[image255]: ../images/image255.png
[image256]: ../images/image256.png
[image257]: ../images/image257.png
