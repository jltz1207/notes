# A Shared Circuit Breaker Class

# A Shared Circuit Breaker Class 

## Problem

By default, LangChain’s `.with_fallbacks()` is **stateless**. Every single time a new user request hits your FastAPI server or a new loop cycle runs in your LangGraph, the code executes from scratch. It blindly attempts the primary model (`GEMINI`) first, forgets that it just failed a minute ago, hits the error, and *then* switches to the fallback model (`DEEPSEEK`). 

## The Solution: A Shared Circuit Breaker Class 

You can implement an in-memory `CircuitBreaker` utility directly in your `factory.py` file. It will flag the primary provider as "broken" for a designated period (e.g., 5 minutes) whenever a severe exception occurs. 

![][image70]  
![][image71]

| with\_listeners Bind lifecycle listeners to a Runnable, returning a new Runnable. The Run object contains information about the run, including its id, type, input, output, error, start\_time, end\_time, and any tags or metadata added to the run.  ![][image72] |
| :---- |

[image70]: ../images/image70.png
[image71]: ../images/image71.png
[image72]: ../images/image72.png
