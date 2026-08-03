# Timeout

## asyncio.timeout vs with\_fallbacks

| Feature | asyncio.timeout | with\_fallbacks (LCEL) |
| :---- | :---- | :---- |
| **Abstraction Level** | Low-level Python event loop control | High-level LangChain / LCEL Runnable pattern |
| **Scope** | Global (Cancels the *entire* async block/step) | Runnable-specific (Switches to a backup Model/Tool) |
| **Failure Behavior** | Hard Stop $\\rightarrow$ Raises asyncio.TimeoutError | Soft Recover $\\rightarrow$ Catches error and executes alternative |
| **Execution Mode** | Strictly Asynchronous (async/await) | Supports both Sync (invoke) and Async (ainvoke) |

![][image134]

## 

---

## Code

### asyncio.timeout()

![][image135]

### with\_fallbacks()

![][image136]

---

## Combining Both Patterns in Production 

In a production LangGraph system, you usually use **both** together:   
![][image137]

- **`with_fallbacks` handles localized resilience:** If `GPT-4o` times out after 3 seconds, `with_fallbacks` catches it and tries `Claude`. The graph continues running.  
    
- **`asyncio.timeout` handles total system safety:** If the entire graph (including fallbacks, tools, and retries) takes more than 15 seconds, `asyncio.timeout` kills the process to free up server resources.

[image134]: ../images/image134.png
[image135]: ../images/image135.png
[image136]: ../images/image136.png
[image137]: ../images/image137.png
