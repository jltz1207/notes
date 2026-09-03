# usage\_metadata (Langchain)

## The 3 Pillars of Token Usage Metrics

When you make a call to an LLM node in LangGraph, the `usage_metadata` object tracks three distinct metrics. Each serves a specific purpose in your application's state machine:

```json
"usage_metadata": {
  "input_tokens": 1420,
  "output_tokens": 435,
  "total_tokens": 1855
}
```

---
## Accessing

### a) Direct Attribute Access 
```python
# 2. Access the usage_metadata attribute directly
usage = ai_message.usage_metadata

print("Input Tokens:", usage["input_tokens"])
print("Output Tokens:", usage["output_tokens"])
print("Total Tokens:", usage["total_tokens"])
```
### b) OpenAI format in response_metadata

```python
token_usage = ai_message.response_metadata.get("token_usage", {})

input_tokens = token_usage.get("prompt_tokens")
output_tokens = token_usage.get("completion_tokens")
total_tokens = token_usage.get("total_tokens")
```
---

## Explanation

#### **A. Input Tokens (Prompt Tokens)**

This represents everything you sent *into* the model. It includes:

* The SystemMessage system instructions.  
* The historical conversation log (all prior HumanMessage and AIMessage strings).  
* Any context retrieved from an external vector search database (RAG).  
* Hidden internal instructions injected by your graph setup.

\- \- \- \- \- \- \- \-

#### **B. Output Tokens (Completion Tokens)**

This is the amount of text the model *generated* in response. Generating output tokens is computationally more expensive and time-consuming for cloud infrastructure providers than reading input tokens, which is why output tokens are priced significantly higher.

#### \- \- \- \- \- \- \- \-

#### 

#### **C. Total Tokens**

The simple mathematical sum:   
INPUT \+ OUTPUT

This metric is critical for tracking your strict execution limitations, known as the Context Window (e.g., GPT-4o has a context window limit of 128,000 tokens). If your Total Tokens exceed this limit, the model will throw a runtime error and crash.

