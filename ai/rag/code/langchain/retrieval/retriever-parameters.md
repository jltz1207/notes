# Parameter

---
# Parameter

## \*search\_type

### A) similarity

- Direct Match, most common and fastest  
- looks for the chunks that are mathematically "closest" to the user's question. 

**The Result:** You get the most relevant information, but it can be **redundant**. If three different paragraphs say "DevOps gets a 15% bonus," this search type might give you all three, leaving no room for other important details. 

```python
# Standard "Closest Match" Logic
retriever_sim = vector_store.as_retriever(
    search_type="similarity",
    search_kwargs={
        "k": 3  # Just give me the top 3 closest chunks
    }
)

# Example Usage:
# docs = retriever_sim.invoke("What is the DevOps salary?")
```

—-

---
### B) mmr

- finds chunks that are similar to the question but *different* from each other   
- MMR ensures the results are diverse

```python
# Diversity-Focused Logic
retriever_mmr = vector_store.as_retriever(
    search_type="mmr",
    search_kwargs={
        "k": 3,              # Final number of chunks to show the AI
        "fetch_k": 20,       # Initial pool to pick from (the 'wide net')
        "lambda_mult": 0.5   # 0.5 is a balance; 0.1 is very diverse, 0.9 is very similar
    }
)
```

—-

---
### C) similarity\_score\_threshold

- If the user asks something irrelevant, this retriever will return an empty list rather than a bad guess.

```python
# Quality-Controlled Logic
retriever_threshold = vector_store.as_retriever(
    search_type="similarity_score_threshold",
    search_kwargs={
        "k": 3,
        "score_threshold": 0.6  # Only return if the match is 60% 'good' or better
    }
)

# Note: If no docs meet the 0.6 threshold, this returns an empty list []
```

---

## Deep explanation of search\_kwargs for each search\_type

### k vs fetch\_k

k

- under **search\_type="similarity"**   
- Specifies the exact number of final Document objects the retriever will return

fetch\_k

- under **search\_type="mmr"**  
- init initial pool of documents fetched before filtering or optimization algorithms are applied  
- requirement: *fetch\_k must always be significantly larger than k*


—-

---
### score\_threshold

- under **search\_type="similarity\_score\_threshold"**  
- **Filtering Noise:** Instead of blindly returning the top k documents even if they are completely irrelevant to the prompt, the retriever computes the similarity score   
  (often a normalized value between 0 and 1). 


—-

---
### filter (pre-filtering)

- Simple Key-Value

```python
retriever = vector_store.as_retriever(
    search_kwargs={
        "k": 4,
        "filter": {"notebook_id": "notebook_rag_learning_001"}
    }
)
```

- Advanced Logical Operators

```python
retriever = vector_store.as_retriever(
    search_kwargs={
        "k": 5,
        "filter": {
            "$and": [
                {
                    "$and": [
                        {"tenant_id": "internal_engineering"},  # Explicit $eq is removed
                        {"status": {"$in": ["published", "active"]}}
                    ]
                },
                {
                    "page_number": {"$gte": 1}  # Operators like $gte are allowed
                }
            ]
        }
    }
)
```

Pro-Tip: Using Chroma's Native Object Builder. If nesting dictionaries becomes hard to track as your application grows, you can use Chroma's built-in `K` object syntax to compile valid JSON blocks automatically without managing the nested structure yourself:

```python
from chromadb import K

# This compiles directly into the nested dictionary structure shown above
chroma_filter = (
    (K("tenant_id") == "internal_engineering") &
    (K("status").is_in(["published", "active"])) &
    (K("page_number") >= 1)
)

retriever = vector_store.as_retriever(
    search_kwargs={"k": 5, "filter": chroma_filter}
)
```

**Single-Stage (Pre-Filtering) vs. Two-Stage (Post-Filtering)**

When you pass a `filter` via `search_kwargs`, understanding how your specific vector database handles that filter dictates your application's speed and accuracy.

**Pre-Filtering (Single-Stage) — *Modern Vector Databases***

Modern databases (like Qdrant or Chroma) parse the `filter` inside `search_kwargs` and apply it *simultaneously* or *before* executing the graph-based Approximate Nearest Neighbor (ANN) search.

- The Process: The database narrows the search space to only vectors matching the filter criteria, then navigates the HNSW graph within that subset.
- Result: High performance, and you are guaranteed to get exactly *k* results back if they exist.

**Post-Filtering (Two-Stage) — *Naive or Legacy Setups***

Older setups or primitive wrappers perform the vector search first, and then filter the results.

- The Process: The database finds the top *k* closest vectors across the entire database. Afterward, it throws away any vectors that don't match your filter criteria.
- Result: If you asked for *k* = 5, but 4 of those belonged to a different tenant or notebook, the retriever will only return 1 document to your application node, breaking your context pipeline.

---

## Adding Metadata Filters to Any Type 

- add a filter to any of the search types above to restrict the search to a specific document or department.

```python
# Combined Logic: Diversity + Metadata Filter
retriever_filtered = vector_store.as_retriever(
    search_type="mmr",
    search_kwargs={
        "k": 3,
        "filter": {"department": "Engineering"}  # Only look in Engineering docs
    }
)
```
