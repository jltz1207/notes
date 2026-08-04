# Should I use Hybrid search/contextual retrieval

```
Do your individual chunks lose meaning without surrounding text?
                (e.g., uses "it", "the company", lacks headers/dates)
                       /                                    \
                     YES                                     NO
                    /                                          \
    Does your system need to match                Does your system need to match
    exact terms (part #s, names)?                  exact terms (part #s, names)?
       /                    \                          /                    \
     YES                     NO                      YES                     NO
     /                        \                       /                        \
+-------------------+ +-------------------+ +-------------------+ +-------------------+
| Context Injection | | Context Injection | |   Hybrid Search   | |  Standard Vector  |
| + Hybrid Search    | | + Vector Search    | |  (Dense + BM25)   | |  Search            |
|  (Gold Standard)   | |                    | |                   | |                   |
+-------------------+ +-------------------+ +-------------------+ +-------------------+
```

## **1\. When to Use Contextual Retrieval (Data Transformation)**

Use Contextual Retrieval whenever your raw chunks suffer from **semantic isolation**—meaning a human or an AI reading a single chunk in isolation cannot tell what document, entity, date, or topic it belongs to.

### **Ideal Scenarios:**

* **Narrative or Flowing Documents:** Long PDFs, financial reports, legal contracts, regulatory filings, or meeting transcripts where proper nouns (e.g., *"ACME Corp"*, *"Project Titan"*) are mentioned once at the top, but subsequent pages just use pronouns like *"the company"*, *"the platform"*, or *"the target"*.  
* **Codebases & API Docs:** Code blocks or function docs that reference variables without showing module/class imports or full namespace paths.  
* **Complex Multi-Topic Documents:** A 50-page document covering 10 different product lines, where a section on "Pricing" doesn't explicitly name the product being priced in every paragraph.

### **When to SKIP Contextual Retrieval:**

* **Atomic / Self-Contained Corpus:** Short Q\&A pairs, single-topic KB articles, or micro-blogs where every chunk naturally contains full context.  
* **Strict Ingestion Latency / Cost Constraints:** If you ingest millions of chunks per hour and cannot afford the LLM API cost or execution time required to process every chunk during ingestion.

## **2\. When to Use Hybrid Search (Search Mechanics)**

Use Hybrid Search (Dense Vectors \+ BM25 Lexical) whenever your users query your system using **mixed intent types**—some searching by concept, others searching by exact terms.

### **Ideal Scenarios:**

* **Technical, Medical, or Enterprise Data:** Environments where users search for both concepts (*"How do I reset my credentials?"*) and exact identifier strings (*"Error 0x80070005"*, *"JIRA-4802"*, *"SKU-9941"*).  
* **Domain-Specific Acronyms & Jargon:** When queries include proprietary codenames or rare acronyms that general-purpose embedding models haven't seen in training.  
* **When Vector Search Drops High-Precision Matches:** Dense vectors map concepts to semantic regions, but they can occasionally miss exact keyword hits in favor of "semantically similar" generic text.

### **When to SKIP Hybrid Search:**

* **Purely Conceptual Knowledge Bases:** Customer support bots answering soft, conversational questions where exact part numbers or string matches don't exist.  
* **Simplified Infrastructure Needs:** You want a minimal vector-only database stack without maintaining or tuning a sparse index (like BM25) or configuring rank fusion weights.

It helps to think of them as **complementary layers** rather than mutually exclusive choices.

* **Contextual Retrieval** is an **Ingestion-time data enhancement** (it changes *how data is stored*).  
* **Hybrid Search** is a **Retrieval-time search architecture** (it changes *how data is searched*).

While they achieve maximum performance when combined, here is a clear framework for when to use each independently—or together.

## **Decision Matrix**

                     Do your individual chunks lose meaning without surrounding text?  
                      (e.g., uses "it", "the company", lacks headers/dates)  
                                     /                         \\  
                                   YES                          NO  
                                  /                              \\  
       Does your system need to match                     Does your system need to match  
       exact terms (part \#s, names)?                      exact terms (part \#s, names)?  
            /                 \\                                /                 \\  
          YES                  NO                            YES                  NO  
          /                     \\                            /                     \\  
\+---------------------+ \+--------------------+ \+-------------------+ \+--------------------+  
|  Context Injection  | | Context Injection  | |  Hybrid Search    | | Standard Vector   |  
|  \+ Hybrid Search    | | \+ Vector Search    | |  (Dense \+ BM25) | | Search            |  
|   (Gold Standard)   | |                    | |                   | |                   |  
\+---------------------+ \+--------------------+ \+-------------------+ \+--------------------+

## **1\. When to Use Contextual Retrieval (Data Transformation)**

Use Contextual Retrieval whenever your raw chunks suffer from **semantic isolation**—meaning a human or an AI reading a single chunk in isolation cannot tell what document, entity, date, or topic it belongs to.

### **Ideal Scenarios:**

* **Narrative or Flowing Documents:** Long PDFs, financial reports, legal contracts, regulatory filings, or meeting transcripts where proper nouns (e.g., *"ACME Corp"*, *"Project Titan"*) are mentioned once at the top, but subsequent pages just use pronouns like *"the company"*, *"the platform"*, or *"the target"*.  
* **Codebases & API Docs:** Code blocks or function docs that reference variables without showing module/class imports or full namespace paths.  
* **Complex Multi-Topic Documents:** A 50-page document covering 10 different product lines, where a section on "Pricing" doesn't explicitly name the product being priced in every paragraph.

### **When to SKIP Contextual Retrieval:**

* **Atomic / Self-Contained Corpus:** Short Q\&A pairs, single-topic KB articles, or micro-blogs where every chunk naturally contains full context.  
* **Strict Ingestion Latency / Cost Constraints:** If you ingest millions of chunks per hour and cannot afford the LLM API cost or execution time required to process every chunk during ingestion.

## **2\. When to Use Hybrid Search (Search Mechanics)**

Use Hybrid Search (Dense Vectors \+ BM25 Lexical) whenever your users query your system using **mixed intent types**—some searching by concept, others searching by exact terms.

### **Ideal Scenarios:**

* **Technical, Medical, or Enterprise Data:** Environments where users search for both concepts (*"How do I reset my credentials?"*) and exact identifier strings (*"Error 0x80070005"*, *"JIRA-4802"*, *"SKU-9941"*).  
* **Domain-Specific Acronyms & Jargon:** When queries include proprietary codenames or rare acronyms that general-purpose embedding models haven't seen in training.  
* **When Vector Search Drops High-Precision Matches:** Dense vectors map concepts to semantic regions, but they can occasionally miss exact keyword hits in favor of "semantically similar" generic text.

### **When to SKIP Hybrid Search:**

* **Purely Conceptual Knowledge Bases:** Customer support bots answering soft, conversational questions where exact part numbers or string matches don't exist.  
* **Simplified Infrastructure Needs:** You want a minimal vector-only database stack without maintaining or tuning a sparse index (like BM25) or configuring rank fusion weights.

## **Summary Checklist**

| Architecture | Use When... | Main Trade-Off |
| :---- | :---- | :---- |
| **Contextual Retrieval Only** | Your documents have heavy pronoun usage or implicit context, but you want to stick to a **vector-only** database stack. | Higher LLM cost/latency at ingestion; still misses fine-grained exact-string matches. |
| **Hybrid Search Only** | Chunks are already fairly self-contained, but users search using **both** fuzzy concepts and exact IDs/keywords. | Adds database complexity (must maintain both lexical & vector indexes \+ fusion algorithm). |
| **Contextual Retrieval \+ Hybrid Search** | You have complex, long-form documents AND users require both conceptual understanding and exact term precision. | **Best overall accuracy** (\~35-50% reduction in retrieval failure), but higher ingestion cost. |

# determination

## **What to Define Before Deployment (Static Infrastructure)**

Before deploying, your application infrastructure must be wired to handle all modes:

1. **Indexed Dual Representations:** Dense vectors (for semantic search) \+ Sparse BM25 tokens (for keyword matching) created at ingestion time.  
2. **Reranker Model Availability:** Cross-Encoder endpoint or local model loaded in memory ready to accept candidate lists.  
3. **Configuration Defaults:** Default top-K values, weights (e.g., 0.7vector / 0.3 BM25), and maximum token limits.

---

## **When to Gate Steps dynamically at Runtime**

At query time, evaluate these conditions to decide which components to run:

### **1\. Bypass Search & Rerank Entirely**

* **Condition:** The user selected 1 document, and that document’s total token count fits inside your context window (e.g., a 2,000-token PDF).  
* **Decision:** **Skip Hybrid Search and Skip Rerank.** Feed the full raw document directly to the prompt.  
* **Why:** Running retrieval on a file that already fits in memory adds 200-500 ms of latency for zero gain.

### **2\. Skip Reranking (Hybrid Search Only)**

* **Condition:**  
  * The initial retrieval returned very few candidate chunks (\<= 3 chunks match the metadata filter).  
  * *OR* The query is an interaction with a strict latency budget (e.g., real-time autocomplete or streaming conversational filler).  
* **Decision:** **Run Hybrid Search, Skip Reranker.**  
* **Why:** Reranking 2 or 3 chunks adds 50-150 ms of cross-encoder latency without providing any re-ordering benefit.

### **3\. Use Full Hybrid Search \+ Reranking**

* **Condition:**  
  * N \> 1 active documents selected *OR* document token count exceeds prompt budget.  
  * Candidate retrieval yields 10-50+ chunks from dense and sparse vector lookups.  
* **Decision:** **Run Hybrid Search $\\rightarrow$ Reciprocal Rank Fusion (RRF) \-\> Reranker.**  
* **Why:** High-candidate environments suffer from "Lost in the Middle" syndrome. The reranker compresses the top 50 candidates down to the top 5 most relevant chunks.

| Scenario | Hybrid Search? | Rerank? | Rationale |
| :---- | :---- | :---- | :---- |
| **1 Small Active Doc** | ❌ No | ❌ No | Send whole doc directly; vector search isn't needed. |
| **1 Very Large Doc / Book** | ❌ No (Dense Only) | ✅ Yes | Deep retrieval; vector search \+ rerank finds exact chapters. |
| **Multiple Active Docs ($N \> 3$)** | ✅ Yes | ✅ Yes | Wide search space needs BM25 \+ Vectors, and Reranker reduces noise. |
| **Exact Term / Error Code Query** | ✅ Yes | ❌ Optional | Hybrid/BM25 captures exact tokens; skip rerank if candidate count is small. |

## Code

def execute\_rag\_pipeline(query: str, active\_doc\_ids: list\[str\], user\_latency\_pref: str \= "balanced"):  
     
    \# Rule 1: Full document pass-through (1 small document active)  
    if len(active\_doc\_ids) \== 1 and get\_doc\_tokens(active\_doc\_ids\[0\]) \<= 8000:  
        return get\_raw\_document\_text(active\_doc\_ids\[0\])

    \# Rule 2: Determine if query warrants Sparse/BM25 (Exact Match keywords)  
    has\_exact\_identifiers \= contains\_code\_or\_sku(query)  \# e.g., "ERR\_404", "Part \#123"  
     
    \# Step 1: Candidate Generation  
    if has\_exact\_identifiers or len(active\_doc\_ids) \> 3:  
        \# High-precision Hybrid Search (Dense Vector \+ Sparse BM25)  
        candidates \= vector\_db.hybrid\_search(query, doc\_ids\=active\_doc\_ids, top\_k\=50)  
    else:  
        \# Standard Dense Vector Search (faster execution)  
        candidates \= vector\_db.vector\_search(query, doc\_ids\=active\_doc\_ids, top\_k\=20)

    \# Rule 3: Dynamic Reranking Gate  
    if len(candidates) \<= 3 or user\_latency\_pref \== "ultra\_fast":  
        \# Too few candidates to rerank, or user demands \<100ms response  
        return candidates\[:3\]

    \# Step 2: High-Precision Reranking  
    final\_context \= reranker.rank(query\=query, documents\=candidates, top\_n\=5)  
     
    return final\_context
