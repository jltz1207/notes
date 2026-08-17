# Nodes Layer

```
src/app/
├── ...
├── agent/                              # LangGraph Orchestration Layer
│   ├── __init__.py
│   ├── dependencies.py                 # Dynamic injection of runtime tools & graph runtimes
│   ├── state.py                        # Type definitions for state, input/output schemas
│   ├── graphs/                         # Houses variant LangGraph compilation instances
│   │   ├── __init__.py
│   │   ├── base.py                     # Abstract Base Graph Factory class
│   │   ├── adaptive_rag.py             # Compiles the Adaptive RAG StateGraph
│   │   ├── corrective_rag.py           # Compiles the CRAG variant
│   │   └── self_rag.py                 # Compiles the Self-RAG loop
│   ├── nodes/                          # <-- this layer: Pure execution nodes (stateless, functional inputs)
│   │   ├── __init__.py
│   │   ├── base.py                     # Node interface or abstract dependencies
│   │   ├── retrieval.py                # Executes multi-tenant vector/hybrid search
│   │   ├── generator.py                # Invokes chat models for generation tasks
│   │   ├── grader.py                   # Structural evaluation (hallucinations, relevance)
│   │   ├── rewriter.py                 # Optimizes search terms and fallback variables
│   │   └── fallback.py                 # Safety mitigation and default system routes
│   ├── edges/                          # Routing logic determining loop continuations
│   │   ├── __init__.py
│   │   └── conditional.py              # Grade-based route selectors
│   ├── tools/                          # System-managed executable actions
│   │   ├── __init__.py
│   │   ├── factory.py                  # Instantiates tools with tenant context isolation
│   │   ├── web_search.py
│   │   └── database_query.py
│   └── persistence/                    # State preservation layers for workflows
│       ├── __init__.py
│       └── checkpoint.py               # Custom AsyncPostgresSaver adapter
├── services/
│   ├── ...
│   └── conversation_service.py         # Fetches context, injects state, runs CompiledGraph
└── api/
    └── v1/
        └── endpoints/
            └── chat.py                 # Handles FastAPI stream requests, streams Graph events
```

- base.py can be omitted

```
LangGraph Layer (graphs/)
      |
      ▼ (Calls Node)
LangGraph Node (nodes/)  <── Extracts variables from AgentState
      |
      ▼ (Invokes Pipeline)
LCEL Chain (chains/)     <── Processes Prompt | LLM | Parser natively
```
---

## rewriter.py 

- used condense\_pipeline.invoke  
- return state with "standalone\_question"

```python
from typing import Dict, Any
from src.app.agent.state import AgentState
# Import your existing condense question chain!
from rag.chains.condense_chain import create_condense_chain
from langchain_openai import ChatOpenAI

def rewrite_query(state: AgentState) -> Dict[str, Any]:
    """
    Wraps your existing condense_chain inside a LangGraph node.
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0)

    # Reuse your existing LCEL pipeline
    condense_pipeline = create_condense_chain(llm)

    # Run it using data from the state
    optimized_query = condense_pipeline.invoke({
        "chat_history": state.get("chat_history", []),
        "question": state["question"]
    })

    return {"standalone_question": optimized_query}
```

## ---

generator.py

- reused create\_citation\_chain  
- return results from create\_citation\_chain  
- query, use standalone question first, if no, then question

```python
from typing import Dict, Any
from src.app.agent.state import AgentState
# Import the chain factory you built earlier!
from rag.chains.citation_chain import create_citation_chain
from langchain_openai import ChatOpenAI

def execute_generation(state: AgentState) -> Dict[str, Any]:
    """
    Invokes your existing citation LCEL chain by injecting
    the necessary state variables.
    """
    # 1. Initialize the LLM base (or pass it in)
    llm = ChatOpenAI(model="gpt-4o", temperature=0)

    # 2. Grab the LCEL pipeline you already built
    citation_pipeline = create_citation_chain(llm)

    # 3. Format the documents exactly how your pipeline expects them
    docs = state["documents"]
    formatted_context = "\n\n".join([
        f"[ID: {doc['metadata'].get('chunk_id', idx)}]\nContent: {doc['page_content']}"
        for idx, doc in enumerate(docs)
    ])

    query = state.get("standalone_question") or state["question"]

    # 4. Invoke your pre-existing LCEL pipeline
    # (Since your citation chain returns a structured Pydantic object, we grab the text answer)
    parsed_response = citation_pipeline.invoke({
        "context_str": formatted_context,
        "standalone_question": query
    })

    # 5. Return the delta to LangGraph
    return {"generation": parsed_response.answer}
```

## ---

## retrieval.py

- don't even need to call `retrieval_chain.py` inside the node because a LangGraph node *is* a structural step 


\_

## ---

## grader.py

- document-relevance checking (for Corrective RAG)   
- validation (for Self-RAG).   
- use standard structured formatting targets via Pydantic to make grading bulletproof. 

```python
# Pydantic contracts for extraction guarantees
class DocumentRelevance(BaseModel):
    binary_score: str = Field(description="Is the document relevant to the user query? 'yes' or 'no'")

class GroundednessCheck(BaseModel):
    binary_score: str = Field(description="Is the generation fully supported by the documents? 'yes' or 'no'")

def grade_documents(state: AgentState) -> Dict[str, Any]:
    """
    Evaluates whether the retrieved documents match the query context (Corrective RAG).
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    structured_llm = llm.with_structured_output(DocumentRelevance)

    query = state["question"]
    docs = state["documents"]

    if not docs:
        return {"grade": "irrelevant"}

    # Consolidate text to evaluate overall pool performance
    combined_docs_text = "\n".join([d["page_content"] for d in docs])

    prompt = (
        "You are a strict grading assistant evaluating document relevance to a question.\n"
        f"User Question: {query}\n"
        f"Retrieved Context:\n{combined_docs_text}\n"
        "Output 'yes' if the text contains information that can help solve the question, else 'no'."
    )

    result = structured_llm.invoke(prompt)
    grade_status = "relevant" if result.binary_score.lower() == "yes" else "irrelevant"

    return {"grade": grade_status}

def grade_generation_grounding(state: AgentState) -> Dict[str, Any]:
    """
    Evaluates generation outputs against retrieved logs to protect against hallucinations (Self-RAG).
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    structured_llm = llm.with_structured_output(GroundednessCheck)

    docs = state["documents"]
    generation = state["generation"]
    current_loops = state.get("loop_count", 0)

    combined_docs_text = "\n".join([d["page_content"] for d in docs])

    prompt = (
        "Analyze the generated text response and verify if it relies ONLY on facts present within the reference material.\n"
        f"Reference Material:\n{combined_docs_text}\n"
        f"Generated Response:\n{generation}\n"
        "Output 'yes' if there are no hallucinations or ungrounded facts, else 'no'."
    )

    result = structured_llm.invoke(prompt)

    # Loop tracking increments here to keep loop control nodes safe
    if result.binary_score.lower() == "yes":
        return {"grade": "useful", "loop_count": current_loops + 1}
    else:
        return {"grade": "hallucination", "loop_count": current_loops + 1}
```

---

## fallback.py

- serves as a safety mitigation gate.   
- self-healing loops hit structural iteration depth thresholds  
- this node fires a clean response back rather than continuing to burn operational API costs or crashing.

```python
# src/app/agent/nodes/rewriter.py
from typing import Dict, Any
from src.app.agent.state import AgentState
from rag.prompts.condense_question_prompt import CONDENSE_QUESTION_PROMPT
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser

def rewrite_query(state: AgentState) -> Dict[str, Any]:
    # 1. This is a classic LCEL pipeline (Prompt | LLM | Parser)
    lcel_chain = CONDENSE_QUESTION_PROMPT | ChatOpenAI(model="gpt-4o") | StrOutputParser()

    # 2. Execute the LCEL chain inside the node
    optimized_query = lcel_chain.invoke({
        "chat_history": state.get("chat_history", []),
        "question": state["question"]
    })

    # 3. Return the delta to LangGraph
    return {"standalone_question": optimized_query}
```
