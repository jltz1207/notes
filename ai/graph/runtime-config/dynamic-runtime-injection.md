# dynamic runtime injection

## Dynamic Runtime Injection

### The Field injection Timeline

![][image3]

\- \- \- \- \- \- \-

### Phase 1: Before Execution Begins 

![][image4]

- custom configurable keys: `user_id`, `tenant_id`, `model_name`   
- `tags` (e.g., `["production", "support-bot"]`)   
* Tags are passed directly to observability platforms like **LangSmith**. They allow you to filter, group, and analyze telemetry data across thousands of graph runs   
- `recursion_limit` (e.g., `50`)   
* Sets a hard upper limit on the total number of node execution steps a single graph run can take before forcing a stop.   
* default: 25


| Think of `recursion_limit` as a step counter for state changes: Node Executions: Every time a node executes and returns a new state/update, it consumes 1 step from the counter. Repeated Nodes (Loops): If Node A routes to Node B, and Node B routes back to Node A in a loop, each visit to Node A or B increments the count by 1\. Parallel Execution (Supersteps): If your graph executes multiple nodes in parallel during a single step (a superstep), that entire batch usually counts as 1 step towards the limit.  |
| :---- |


  
\- \- \- \- \- \- \- \- \- \- \- \- \-

### Phase 2: At Step Entry (Engine Auto-Injection) 

![][image5]

#### Demo Dictionary object

![][image6]

#### Updated Field in Code

![][image7]  
![][image8]

- run\_id  
* created as a fresh `UUIDv4` using standard system generation.  
* it is established at the very beginning of the `.invoke()` call and stays constant to represent the entire graph execution. 

- langgraph\_step   
* An integer counter starting at `0` (or the step restored from a checkpoint) that increments by `1` with each completed superstep   
* whatever execute any node

  ![][image9]

- metadata.langgraph\_node   
* set to the Active Execution Target 

  ![][image10]


- metadata.langgraph\_triggers   
* A list of strings containing the name(s) of the node(s) or channel events that wrote data to the graph state in the *previous* superstep, causing the current node to run. 

  ![][image11] 


  

- callbacks  
* **In your code (Phase 1):** You pass a `list` of handler instances (`[HandlerA(), HandlerB()]`).  
* **Inside node execution (Phase 2):** LangGraph has processed and wrapped that list into a live **`CallbackManager`** instance.


  ![][image12]

  ![][image13]	

[image3]: ../images/image3.png
[image4]: ../images/image4.png
[image5]: ../images/image5.png
[image6]: ../images/image6.png
[image7]: ../images/image7.png
[image8]: ../images/image8.png
[image9]: ../images/image9.png
[image10]: ../images/image10.png
[image11]: ../images/image11.png
[image12]: ../images/image12.png
[image13]: ../images/image13.png
