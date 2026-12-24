# Chunking (Splitter)

![Chunking 決策流程：快速 prototype 或結構簡單的文件用 Recursive；品質關鍵或主題常轉換的文件用 Semantic；右側表格列出 content type 對應的 strategy 與 chunk size（一般文件為 Recursive、500-1000）](images/chunking-decision-framework.png)

---
# determine the best chunk size

## Trade-off

| Chunk Size | Pros | Cons | Best Used For |
| :---- | :---- | :---- | :---- |
| Small 128 – 256 tokens (\~500 – 1,000 chars) | • High embedding specificity • Fast vector retrieval • Minimal noise | • May sever necessary context • Requires higher k (more chunks pulled) | • Specific fact-seeking • Customer Support Q\&A • Fine-grained search |
| Medium 512 – 1,024 tokens (\~2,000 – 4,000 chars) | • Sweet spot for most RAG apps • Preserves complete thoughts/paragraphs | • Might include slight clutter alongside key facts | • Document summaries • Articles, reports, blog posts • General knowledge bases |
| Large 1,500 – 2,048+ tokens (\~6,000+ chars) | • Retains deep contextual flow • Reduces chance of missing dependencies | • Dilutes semantic focus of embedding • Increases token costs per call | • Complex codebases • Legal contracts / Academic papers • Synthesis & deep analytical queries |

---

## Rule-of-Thumb Rules by Data Type 

Instead of guessing, align your chunk size with the natural structure of your source material:

* **Short Q\&A / FAQs:** `128 - 256 tokens` (One question \+ direct answer fits completely).  
* **Articles & Documentation:** `512 tokens` with `100 token overlap` (The standard starting benchmark).  
* **Technical Books & Legal Contracts:** `1,024 tokens` (Sentences and provisions rely heavily on surrounding context).  
* **Source Code:** Use language-aware splitters (e.g., `RecursiveCharacterTextSplitter.from_language(...)`) targeting `512 - 1,024 tokens` so function/class boundaries are respected.

---

## Step by Step Selection Methodology

### **Step 1: Analyze Your Queries (User Intent)**

Ask: *What kind of answers are users expecting?*

* **Fact-based queries** (*"What is the port for DB connection?"*) $\\rightarrow$ **Smaller chunks** so the embedding points directly to the exact match.  
* **Abstract / Summary queries** (*"Summarize our Q3 strategy"* or *"How does the auth flow work?"*) \-\> **Larger chunks** to avoid pulling 20 fragmented pieces.

---
### **Step 2: Check Your Embedding Model's Optimal Capacity**

Your embedding model places a hard or soft cap on accuracy:

* Standard embedding models (like OpenAI `text-embedding-3-small` or HuggingFace `all-MiniLM-L6-v2`) hit diminishing returns on semantic quality if you pass input sequences near their hard upper limit.  
* **Best practice:** Keep chunk size to roughly **25% – 50%** of your embedding model's maximum context length.

---
### **Step 3: Implement Advanced Architecture (To Escape the Trade-Off)**

If small chunks give great search results but the LLM still lacks context to write a good response, use **Parent-Document Retrieval (Small-to-Big Retrieval)**:

```
[ Embed & Search Small Chunks (128 tokens) ]
                  ↓
[ Identify Matches in Vector DB ]
                  ↓
[ Pass the Parent/Larger Chunk (512+ tokens) to the LLM Prompt ]
```

**Why this works:** You get the precise search performance of tiny chunks without sacrificing the rich context the LLM needs to synthesize a response. 

---

## **How to Empirically Benchmark Your Chunk Size**

To find the true optimal value for your production pipeline:

1. **Create an Evaluation Set:** Build 20–30 representative query-and-answer pairs based on real user questions.  
2. **Test Variations:** Run your dataset through 3 configurations (e.g., 256, 512, and 1024 tokens) keeping overlap at \~10–20% of chunk size.  
3. **Measure Metrics:**  
   * **Hit Rate / Recall@K:** Did the top retrieved chunks contain the ground-truth information?  
   * **Faithfulness / Answer Quality:** Did the LLM generate a correct response using those chunks? (Tools like **Ragas** or **TruLens** automate this testing).
