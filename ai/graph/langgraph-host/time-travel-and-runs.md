# Time Travel

## 1\. set up fork thread, update the state

![][image258]

- similar to checkout from the init commit and change


## 2\. time travel (resume)

- thread\_id \=\> which thread  
- checkpoint \=\> specific which timing of the thread  
- config \=\> pass userId for usecase in the operation

![][image259]

---

If I set up a fork thread, and change the state of the initial fork\_thread in certain checkpoint, and now I trying to run the stream with this new state, what will happened to the entire history of this fork\_thread\_id,

![][image260]

| Target Timeline | Will it lose history? | What happens when you stream? |
| :---- | :---- | :---- |
| **Original Thread** | ❌ **No** | Nothing. It remains frozen exactly how it was, preserving the "newer" part of its history perfectly. |
| **New Forked Thread** | ❌ **No** | It drops the original thread's "newer future", adopts your modified state changes, and starts writing a brand-new history branch from that point forward. |

# Runs

# Creating & Initiating Runs

### stream(thread\_id, assistant\_id, \*, input=None, checkpoint\_id=None, ...)

- The most commonly used run method.   
- It kicks off an execution loop and streams updates back to your client in real-time as a generator.


![][image261]

---

### create(thread\_id, assistant\_id, \*, input=None, checkpoint\_id=None, ...) 

- runs in background  
- won’t await for the result’s ending, because of running in background

![][image262]

vs 

### wait(thread\_id, run\_id)

Blocks your code execution and waits until a specific background run completes, then returns the final state of that thread.

* **Key Use Case:** Paired with `create()`. If you kick off a background run but suddenly need to block execution until it finishes before moving your script forward.

---

## Managing & Controlling Active Runs

### get(thread\_id, run\_id) 

- return the run

![][image263]  
![][image264]

---

## list(thread\_id, \*, limit=None, offset=None) 

- Lists out all the runs that have ever been executed or are currently executing on a specific thread.   
- return a list of run


![][image265]

---

## cancel(thread\_id, run\_id, \*, wait=False)

- Sends an abort signal to a running graph node, forcing the execution loop to halt immediately.

---

## Advanced & Background Run Queues 

## create\_batch(assistant\_id, inputs: list\[dict\], ...)

- pass an array of inputs and processes them concurrently.

![][image266]

---

## client.runs.search()

- scans your *active compute engine*.  
- It looks across the entire LangGraph server globally to find execution loops matching your status filters. 

[image258]: ../images/image258.png
[image259]: ../images/image259.png
[image260]: ../images/image260.png
[image261]: ../images/image261.png
[image262]: ../images/image262.png
[image263]: ../images/image263.png
[image264]: ../images/image264.png
[image265]: ../images/image265.png
[image266]: ../images/image266.png
