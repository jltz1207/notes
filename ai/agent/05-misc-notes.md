# API

# TavilySearch

# Handling Context Window

| Metric / Dimension | A. Sliding Window (FIFO) | B. Dynamic Summarization | C. Context Pruning | D. RAG / Vector Retrieval |
| :---- | :---- | :---- | :---- | :---- |
| **Implementation Effort** | Very Low | Moderate | Moderate to High | High |
| **Token / API Cost Impact** | **Lowest** (Predictable) | **Higher** (Extra summary calls) | **Low to Moderate** | **Moderate** (Embedding \+ Vector DB) |
| **Latency Impact** | Zero added latency | Added latency during summaries | Minimal processing overhead | Added retrieval latency (\~50–300ms) |
| **Information Retention** | Poor (Hard drop of old turns) | Good (High-level concepts kept) | Selective (Rules kept, details cut) | **Highest** (Relevant specifics kept) |
| **Risk of Context Drift** | High (Forgets rules/system context) | Medium (Summary bias over time) | Low (System prompt remains fixed) | Low to Medium |
| **Best For** | Ephemeral, short chat sessions | Multi-turn task execution | Agentic workflows / Tool-heavy apps | Knowledge bases & huge docs |

# RAG / Vector Retrieval

