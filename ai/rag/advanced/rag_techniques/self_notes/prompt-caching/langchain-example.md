# Code (langchain)

## Example (Claude)

import os  
from langchain\_anthropic import ChatAnthropic  
from langchain\_core.messages import SystemMessage, HumanMessage

\# Initialize the model  
llm \= ChatAnthropic(  
    model\="claude-3-5-sonnet-20241022",  
    temperature\=0  
)

\# Define a long system prompt with cache\_control marked on the content block  
system\_prompt\_text \= "You are an enterprise support bot..." \+ (" long prompt context " \* 500)

messages \= \[  
    SystemMessage(  
        content\=\[  
            {  
                "type": "text",  
                "text": system\_prompt\_text,  
                \# Highlight: Tells Claude to cache everything up to this block  
                "cache\_control": {"type": "ephemeral"}  
            }  
        \]  
    ),  
    HumanMessage(content\="What is my account status?")  
\]

\# First Call: CACHE MISS (Computes prefill & caches GPU blocks)  
response\_1 \= llm.invoke(messages)  
print("Call 1 Token Usage:", response\_1.usage\_metadata)

\# Second Call: CACHE HIT (Reuses the cached system prompt from Radix Tree)  
response\_2 \= llm.invoke(messages)  
print("Call 2 Token Usage:", response\_2.usage\_metadata)

---

OpenAi, Deepseek (cache automatically)

x

---
