---
title: ConversationService
aliases: [ConversationService, chat history, chat messages]
tags: [rag, langchain, chat]
created: 2026-08-03
related: ["[[document-loaders]]"]
---

# ConversationService

## ConversationServices

```python
# src/app/services/conversation_service.py
from typing import Dict, Any
from src.app.agent.graphs.adaptive_rag import AdaptiveRagGraphFactory
from src.app.agent.graphs.corrective_rag import CorrectiveRagGraphFactory
from src.app.agent.graphs.self_rag import SelfRagGraphFactory

class ConversationService:
    def __init__(self, strategy: str = "adaptive"):
        # Map dynamic strategies directly to production Graph Factories
        if strategy == "adaptive":
            self.graph = AdaptiveRagGraphFactory().compile_graph()
        elif strategy == "corrective":
            self.graph = CorrectiveRagGraphFactory().compile_graph()
        elif strategy == "self_rag":
            self.graph = SelfRagGraphFactory().compile_graph()
        else:
            raise ValueError(f"Unknown RAG orchestration strategy: {strategy}")

    async def execute_conversation(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        # Formulate initial LangGraph State configuration dictionary input variables
        initial_state = {
            "question": payload["question"],
            "knowledge_base_id": payload["knowledge_base_id"],
            "chat_history": payload.get("chat_history", []),
            "documents": [],
            "loop_count": 0,
        }

        # Execute across the CompiledStateGraph interface
        final_state = await self.graph.ainvoke(initial_state)
        return {
            "answer": final_state["generation"],
            "sources": [doc.get("metadata") for doc in final_state["documents"]],
        }
```

- pass config in here if needed

```python
# Attach sandboxed tools to LangGraph's local configuration context layer
config = {
    "configurable": {
        "tools": runtime_tools
    }
}

# Fire graph execution loop asynchronously
final_state = await self.graph.ainvoke(initial_state, config=config)

return final_state
```

---
# Chat

`src/app/api/v1/endpoints/chat.py`

```python
from fastapi import APIRouter, Depends
from langgraph.graph.state import CompiledStateGraph
from src.app.dependencies import get_compiled_graph, get_runtime_tools

router = APIRouter()

@router.post("/chat/stream")
async def handle_agentic_chat_stream(
    payload: Dict[str, Any],
    graph: CompiledStateGraph = Depends(get_compiled_graph),
    tools: Dict[str, Any] = Depends(get_runtime_tools)
):
    """
    Executes the dynamic stateful RAG pipeline graph runtimes and
    streams structured engine node events back via HTTP connection lines.
    """
    initial_state = {
        "question": payload["question"],
        "knowledge_base_id": payload["knowledge_base_id"],
        "chat_history": payload.get("chat_history", []),
        "documents": [],
        "loop_count": 0
    }

    # We can pass runtime tools via LangGraph's execution configuration context layer
    config = {"configurable": {"tools": tools}}

    # Stream the graph execution nodes step-by-step to the client browser
    async for event in graph.astream(initial_state, config=config):
        # Captures exact stateless node tracking executions in real-time
        yield event
```

dependencies

```python
# ------------------------------------------------------------
# 1. INFRASTRUCTURE & CLIENT DEPENDENCIES
# ------------------------------------------------------------

async def get_http_client() -> AsyncGenerator[AsyncClient, None]:
    """
    Provides a managed asynchronous HTTP client connection pool.
    Prevents socket exhaustion by yielding a single shared instance per lifecycle.
    """
    async with AsyncClient(timeout=10.0) as client:
        yield client


# ------------------------------------------------------------
# 2. RUNTIME TOOL PROVISIONING DETECTS ENVIRONMENT
# ------------------------------------------------------------

async def get_runtime_tools(
    http_client: AsyncClient = FastAPI.Depends(get_http_client)
) -> Dict[str, Any]:
    """
    Dynamically constructs executable tools wrapped with active configurations,
    database session connections, or authenticated HTTP target interfaces.
    """
    # Safeguard initialization by pulling from isolated environment blocks
    # instead of embedding keys directly inside graph nodes
    tavily_api_key = "tvly-prod-secure-token-2026"

    # Instantiate stateful instances bound to current thread-safe sessions
    web_search_tool = TavilyWebSearchTool(client=http_client, api_key=tavily_api_key)
    db_query_tool = SecureSQLQueryTool(connection_string="postgresql+asyncpg://...")

    return {
        "web_search": web_search_tool,
        "database_query": db_query_tool
    }
```

```python
# ------------------------------------------------------------
# 3. GRAPH RUNTIME ROUTING RESOLUTION
# ------------------------------------------------------------

def get_rag_strategy(
    strategy: str = Query(default="adaptive", description="The RAG orchestration workflow graph variant to compile.")
) -> str:
    """Validates the incoming HTTP query string routing query parameters."""
    allowed_strategies = ["adaptive", "corrective", "self_rag"]
    if strategy not in allowed_strategies:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid RAG strategy architecture option. Choose from: {allowed_strategies}"
        )
    return strategy


def get_compiled_graph(
    strategy: str = FastAPI.Depends(get_rag_strategy)
) -> CompiledStateGraph:
    """
    Intercepts the client query request parameters and returns a clean,
    thread-safe compiled LangGraph instance state machine layout configuration.
    """
    # Leverage factory classes based on decoupled dynamic registration switches
    if strategy == "adaptive":
        return AdaptiveRagGraphFactory().compile_graph()
    elif strategy == "corrective":
        return CorrectiveRagGraphFactory().compile_graph()
    elif strategy == "self_rag":
        return SelfRagGraphFactory().compile_graph()
    else:
        raise HTTPException(status_code=500, detail="Graph selection orchestration unresolvable.")
```

---
# BaseMessage

---
# AIMessage

```json
{
  "type": "ai",
  "content": "Use `joinedload()` for many-to-one relationships, and `selectinload()` for one-to-many collections to avoid the N+1 query problem.",
  "id": "run-4e5fbg7h-0",
  "tool_calls": [],
  "invalid_tool_calls": [],
  "additional_kwargs": {},
  "response_metadata": {
    "model_name": "gpt-4o-2024-05-13",
    "system_fingerprint": "fp_abc123xyz",
    "finish_reason": "stop",
    "logprobs": null
  },
  "usage_metadata": {
    "input_tokens": 38,
    "output_tokens": 24,
    "total_tokens": 62,
    "input_token_details": {
      "cache_read": 0
    },
    "output_token_details": {
      "reasoning": 0
    }
  }
}
```

---
# UserMessage

```json
{
  "type": "human",
  "content": "How do I optimize an eager load query in SQLAlchemy?",
  "id": "msg_9a12b4cd",
  "name": "Jason_Dev",
  "additional_kwargs": {},
  "response_metadata": {}
}
```

---
# SystemMessages

```json
{
  "type": "system",
  "content": "You are an expert backend engineer specializing in SQLAlchemy. Keep solutions highly performant.",
  "id": "sys_7f81a2bc",
  "additional_kwargs": {},
  "response_metadata": {}
}
```
