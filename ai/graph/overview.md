# Overview

## **Phase 1: Advanced Chains & Logic (Month 1-2)**

Now that you can retrieve data, you need to learn how to make the AI "think" about that data before it speaks.

* **LCEL (LangChain Expression Language):** Master the | pipe operator. You need to move beyond basic chains to complex RunnableParallel and RunnablePassthrough structures.  
* **Output Parsers:** Learn to force the LLM to return valid **JSON**, **Markdown tables**, or **Pydantic objects** instead of just raw strings.  
* **Query Transformation:** Learn how to make the AI "rewrite" a bad user question into a better search query before it hits the retriever.invoke() step.

---

## **Phase 2: Memory & Conversational Context (Month 3\)**

A personal assistant is useless if it forgets your name after one message.

* **Chat History Management:** Learn how to use SQLChatMessageHistory to store conversations in your SQL database (PostgreSQL/SQLite).  
* **Context Trimming:** How do you handle a conversation that is 100 messages long? You’ll learn **Summarization Memory** (where the AI summarizes the past) and **Window Memory** (where it only remembers the last $k$ messages).

---

## **Phase 3: The "Agent" Revolution (Month 4-5)**

This is the biggest jump. Instead of a linear chain (Step A → Step B), you create an **Agent** that *decides* which tool to use.

* **Tool Calling:** Teach your AI how to use a Python REPL, search Google (via Serper/Tavily), or query your SQL database.  
* **LangGraph:** This is the current industry standard. You’ll learn to build "state machines" where the AI can loop, backtrack, and self-correct if the first retrieval fails.  
* **ReAct Logic:** Understanding the "Reason \+ Act" loop that powers modern agents.

---

## **Phase 4: Productionalization & Evaluation (Month 6-7)**

This separates the hobbyists from the pros. How do you know your assistant isn't hallucinating?

* **LangSmith:** Master the art of "Tracing." You’ll learn to see exactly where a chain failed and how much each request cost.  
* **RAGAS (RAG Assessment):** Learn to mathematically score your RAG pipeline based on **Faithfulness**, **Answer Relevance**, and **Context Precision**.  
* **Deployment Patterns:** Master the "Ingestion Worker" pattern we discussed, using Celery or Redis for background processing.

---

## **Phase 5: Multi-Modal & Specialized RAG (Month 8\)**

* **Multi-Modal RAG:** Learn to index images (charts, diagrams) using **CLIP** or **Gemini 1.5 Pro** so your assistant can "see" your PDFs.  
* **Parent Document Retrieval:** A more advanced version of chunking where you retrieve small snippets but pass the entire "Parent" paragraph to the LLM for better context.

