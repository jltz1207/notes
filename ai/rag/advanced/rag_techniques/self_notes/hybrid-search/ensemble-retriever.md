# EnsembleRetriever (langchain)

`EnsembleRetriever` is a class in LangChain that allows you to **combine and re-rank the results of multiple retrievers** into a single, unified output.

Instead of relying on just one retrieval method (like vector similarity or exact keyword matching), `EnsembleRetriever` lets you run multiple algorithms in parallel and merge their lists using **Reciprocal Rank Fusion (RRF)**.

**How It Works**

1. **Parallel Execution:** When given a query, it passes it to every retriever added to the ensemble (e.g., BM25 keyword retriever + FAISS vector retriever).
2. **Scoring via RRF:** It looks at where each document ranked in each individual retriever's results and applies the Reciprocal Rank Fusion formula:

   RRF_Score(d ∈ D) = Σ_{r∈R} w_r / (60 + r(d))

   - *r(d)* is the rank position of document *d* in retriever *r*.
   - *w_r* is the weight assigned to that specific retriever.
   - 60 is a standard smoothing constant to avoid over-penalizing lower ranks.
3. **Unified Ranking:** Documents that score well across *multiple* retrievers (or rank exceptionally high in one heavily weighted retriever) bubble up to the top of the final output.
