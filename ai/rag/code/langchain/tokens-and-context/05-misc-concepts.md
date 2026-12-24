# owing concept

---
### **1\. Tokenizers and ID Discrepancies**

Models don't see words; they see numerical IDs. A **Tokenizer** (like OpenAI’s cl100k\_base or o200k\_in\_base) splits text into chunks.

* **The Traps:**  
  * "1 word $\\approx$ 0.75 tokens" is a loose guideline for English. For code, special characters, or non-English languages, the token footprint can multiply rapidly.  
  * Different model families use different tokenizers. If you count tokens using a GPT-4 library but send the text to Claude, your math will be wrong.  
* **What to learn:** Look up how to use libraries like tiktoken (OpenAI) or tokenizers (Hugging Face) to accurately count tokens in your backend before hitting the API.

---
### **2\. Context Trimming & Window Management Strategies**

Since history accumulates over time in LangGraph, you must actively protect your agent from hitting context window ceilings.

* **What to learn:**  
  * **Sliding Window / Fixed Limiting:** Deleting the oldest messages when the history grows too large.  
  * **Summary Memory:** Compressing old messages into a bulleted summary paragraph using a cheaper model, replacing 50,000 tokens of raw history with 500 tokens of core context.  
  * **Semantic Truncation:** Utilizing vector databases to pull *only* the past messages relevant to the current question, rather than sending the entire chat history blindly.

---
### **3\. Prompt Caching Triggers (The 5-Minute Rule)**

Providers (like Anthropic and OpenAI) cache your prompt automatically, but **only if the exact same prefix of text matches perfectly**.

* **The Traps:**  
  * If you change a single character at the *beginning* of your system prompt, the entire cache breaks.  
  * Standard caches typically expire after 5 minutes of inactivity.  
* **What to learn:** Learn how to structure your prompts so that static elements (System Prompts, Large Reference Documentation, RAG Context) sit firmly at the top, and highly dynamic text (the user's latest message or current timestamp) sits at the absolute bottom.

---
### **4\. Time-to-First-Token (TTFT) vs. Throughput**

As a software engineer, performance latency matters. Token generation introduces two distinct speed metrics:

* **TTFT (Latency):** How long the user waits staring at a blank screen before the first word pops up. Highly impacted by huge input\_tokens and internal model reasoning\_tokens.  
* **Throughput (Speed):** How fast the text streams onto the screen once it starts (measured in tokens per second).

