# advanced token architectures

---
### **4\. Advanced Token Architectures (Reasoning & Cache)**

Modern LLM providers utilize advanced infrastructure systems to optimize performance and reduce latency. These are reflected in your message metadata objects:

#### **Prompt Caching (`cache_read` / `cache_creation`)**

If you send the exact same large system instructions or historical context across multiple API turns, providers like Anthropic and OpenAI will cache those tokens in their memory layer.

* **Cache Read Tokens:** Tokens read directly from the cloud cache server. They are processed almost instantly and typically cost up to **90% less** than standard input tokens.

#### **Reasoning Tokens (`reasoning`)**

Models focused on advanced logic (such as OpenAI's `o1` or `o3-mini`) execute an internal "Chain of Thought" process before outputting their final answer.

* These model thinking steps consume tokens under the hood.  
* Even though these thinking tokens are hidden from the final text output string (`content`), they are billed as **output tokens** and will show up inside your `output_token_details` configuration matrix.

```json
"usage_metadata": {
  "input_tokens": 1000,
  "output_tokens": 850,
  "total_tokens": 1200,
  "input_token_details": {
    "cache_read": 800
  },
  "output_token_details": {
    "reasoning": 600
  }
}
```

Input Tokens (1000) = Cached Tokens (800) + Freshly Processed Tokens (200)

\- \- \- \- \- \- \- \-

- `output_tokens` (850): The grand total of generated tokens.
- `reasoning` (600): The number of tokens spent in the hidden thinking phase.
- **Visible Content (250):** Calculated dynamically as `output_tokens` − `reasoning` (850 − 600). Only these 250 tokens actually populate your database's `content` string.
