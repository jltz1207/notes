# langgraph.json

# langgraph.json

- a manifest for the project  
- the bridge between the python code and the langGraph infra

## What Server can know

- what dependencies to install  
- which variable is your graph  
- where to find your API keys

## Example of langgraph.json

![][image224]

### Breakdown

1. dependencies  
   ![][image225]  
     
2. graphs  
   ![][image226]  
     
3. env  
   ![][image227]  
     
     
4. python version  
- Optional, but recommended. You can specify `3.11` or `3.12`. If left blank, it defaults to the current stable version supported by LangGraph Cloud. 

5. dockerfile\_lines (Advanced Setup)  
- Sometimes your Python code needs "System Level" tools (like specific database drivers or PDF processing libraries).  
- Since LangGraph runs in a Docker container, you can use this array to run apt-get install commands as the container is being built.

# agent.py

## Structural and Architectural Requirements 

### 1\. Define and Export the graph

![][image228]

### 5\. Dependency Management 

![][image229]

### 6\. The Deployment Architecture

![][image230]

---

## Load env from .env

![][image231]

---

## Persistence

langgraph API handles persistence itself

- the custom checkpointer must be removed.

# LangSmith UI

## View State

![][image232]

## See the output of the model in TRACE

![][image233]

[image224]: ../images/image224.png
[image225]: ../images/image225.png
[image226]: ../images/image226.png
[image227]: ../images/image227.png
[image228]: ../images/image228.png
[image229]: ../images/image229.png
[image230]: ../images/image230.png
[image231]: ../images/image231.png
[image232]: ../images/image232.png
[image233]: ../images/image233.png
