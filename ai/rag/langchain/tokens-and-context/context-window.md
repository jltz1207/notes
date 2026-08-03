# context window

The **Context Window** is the maximum capacity of tokens a model can hold in its brain at any single moment. 

Whenever you read about the **context window** or see a model limit like "128k tokens," **token always means the raw chunks/IDs produced by the tokenizer.**   
\- \- \- \- \- \- \-

## How the Context Window Limit works

Think of the Context Window like an empty dinner table with a strict weight limit. Both your inputs (the context) and your outputs (the food the AI brings) must fit on that same table together.

For a single API call, your usage must follow this rule:

$$\\text{Input Tokens} \+ \\text{Output Tokens (including Reasoning)} \\le \\text{Context Window Limit}$$  
If you use a model with a **128,000 token context window** (like GPT-4o), your entire prompt history plus the model's generation cannot cross 128,000.

\- \- \- \- \- \- \-

## Example in cached tokens (context window)

When you pass 120,000 cached tokens into a 128,000 context window, you only have 8,000 tokens left for new instructions and the final output before the model crashes.you pass 120,000 cached tokens into a 128,000 context window, you only have 8,000 tokens left for new instructions and the final output before the model crashes.

| Component of your Request | Token Count | Where it sits in memory |
| :---- | :---- | :---- |
| **Old Chat History** | **120,000 tokens** | ⚡ Read instantly from **Cache** |
| **Your New Question** | **500 tokens** | 🆕 Processed as **Fresh Input** |
| **Max Space Left for AI Answer** | **7,500 tokens** | 🏗️ Allocated for **Output & Reasoning** |
| **Total Context Limit** | **128,000 tokens** | **The absolute ceiling** 🛑 |

| Takeaways Even though those 120,000 tokens are "cached" (making the request incredibly fast and much cheaper), they are not invisible to the model. They still represent real data that the model has to actively think about to understand your new question.  |
| :---- |

---

## LLM vs Application (context window)

### **1\. The LLM Definition: "Capacity in a single moment" (Stateless)**

At the purely raw model layer, the context window means **exactly how much text the LLM can process simultaneously in one split-second execution.**

The LLM itself is completely **stateless**. It has zero native memory. When you send a request to OpenAI or Anthropic, the model wakes up, looks at the pile of tokens you just handed it, generates an answer, and instantly forgets you ever existed. The size of that pile cannot exceed its context window limit.

From the LLM's point of view, **nothing accumulates**. Every request is a clean slate.

\- \- \- \- \- \- \- \-

### **2\. The Application Definition: "Accumulates over time" (Stateful)**

Because the LLM is stateless, we use framework tools like **LangGraph** to build the *illusion* of memory.

LangGraph tracks your chat logs in a database table. Every time you type a new message, LangGraph intercepts it, grabs all the previous questions and answers from your history database, glues them all together into one massive text block, and feeds that whole history back to the LLM.

Because the history grows with each turn, the total number of tokens sent in your request **accumulates over time**.

