---
title: Tools Layer
aliases: [tools layer, web search tool, database query tool]
tags: [rag, langgraph, architecture, tools]
created: 2026-08-03
related: ["[[01-state]]"]
---

# Tools Layer

## Tools Layer

```text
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
│   ├── nodes/                          # Pure execution nodes (stateless, functional inputs)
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
│   ├── tools/                          # <-- this layer: System-managed executable actions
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

---
## web\_search.py

```python
from typing import List, Dict, Any
from httpx import AsyncClient

class TavilyWebSearchTool:
    """
    A secure, asynchronous web search tool that connects to the Tavily API
    using a pooled HTTP client session.
    """
    def __init__(self, client: AsyncClient, api_key: str):
        self.client = client
        self.api_key = api_key
        self.api_url = "https://api.tavily.com/search"

    async def arun(self, query: str, max_results: int = 3) -> List[Dict[str, Any]]:
        """Executes an asynchronous web search query."""
        payload = {
            "api_key": self.api_key,
            "query": query,
            "max_results": max_results,
            "include_raw_content": False
        }

        try:
            response = await self.client.post(self.api_url, json=payload)
            response.raise_for_status()
            data = response.json()

            # Format results into standardized snippets for the rewriter/generator nodes
            results = data.get("results", [])
            return [
                {
                    "title": item.get("title"),
                    "url": item.get("url"),
                    "content": item.get("content"),
                    "raw_content": item.get("content")  # Match fallback expectations
                }
                for item in results
            ]
        except Exception as e:
            # Return a graceful degradation payload if web search fails
            return [{"title": "Error", "url": "", "content": f"Web search failed: {str(e)}"}]
```

---
## database\_query.py (demo)

```python
from typing import List, Dict, Any

class SecureSQLQueryTool:
    """
    Executes scoped, read-only analytical queries against client metadata databases.
    """
    def __init__(self, connection_string: str):
        self.connection_string = connection_string

    async def arun(self, query: str, parameters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Executes an un-privileged read query against tenant tables.
        In production, this would use an async engine like SQLAlchemy or asyncpg.
        """
        # Simulated database response adhering to structural dict outputs
        # This prevents breaking downstream LangGraph node aggregators
        return [
            {"row_id": 1, "metric": "Q1 Revenue Growth", "value": "14.2%"},
            {"row_id": 2, "metric": "Retention Rate", "value": "94.5%"}
        ]
```

Example:

```python
# src/app/nodes/database_agent_node.py
from typing import Dict, Any
from pydantic import BaseModel, Field
from langchain_core.utils.function_calling import convert_to_openai_tool
from langchain_openai import ChatOpenAI
from src.app.agent.state import AgentState

# Step A: Define a Pydantic schema representing what arguments the tool requires.
# The LLM will read the descriptions below to figure out how to fill the arguments.
class SQLQueryArguments(BaseModel):
    query: str = Field(
        description="The exact read-only SQL query to run against the tenant's metrics table. Use standard ANSI SQL syntax."
    )

def execute_database_intelligence(state: AgentState, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    An agentic node that lets the LLM inspect, generate, and invoke queries
    via the secure database_query tool layer.
    """
    # 1. Pull your isolated tool out of the injected execution runtime context
    runtime_tools = config.get("configurable", {}).get("tools", {})
    db_tool = runtime_tools.get("database_query")

    # 2. Instantiate your LLM
    llm = ChatOpenAI(model="gpt-4o", temperature=0)

    # 3. Bind the tool schema to your LLM so it knows the tool exists
    # This transforms your Pydantic schema into OpenAI's tool-calling specifications
    llm_with_tools = llm.bind_tools([SQLQueryArguments])

    # 4. Invoke the model with the user's question
    system_prompt = "You have access to a secure read-only SQL database tool containing business metrics. If needed, call the tool."
    response = llm_with_tools.invoke([
        ("system", system_prompt),
        ("human", state["question"])
    ])

    # 5. Check if the LLM requested a tool call
    if response.tool_calls:
        # Extract the arguments computed by the LLM's neural network
        tool_call = response.tool_calls[0]
        generated_sql_query = tool_call["args"]["query"]

        # 6. Physically run the Python tool method (asynchronous execution)
        # This calls your secure tool instance from database_query.py!
        import asyncio
        db_results = asyncio.run(db_tool.arun(query=generated_sql_query))

        # 7. Convert the database rows into context documents to pass downstream
        formatted_docs = [
            {
                "page_content": f"Database Row Record: {str(row)}",
                "metadata": {"source": "sql_database_query", "query_used": generated_sql_query}
            }
            for row in db_results
        ]

        return {"documents": formatted_docs}

    # If no tool call was needed, just map text back to generation state
    return {"generation": response.content}
```

---
## factory.py

```python
from typing import Dict, Any
from httpx import AsyncClient
from src.app.agent.tools.web_search import TavilyWebSearchTool
from src.app.agent.tools.database_query import SecureSQLQueryTool

class TenantToolFactory:
    """
    Dynamically configures and instantiates agent tools, isolating
    connection parameters and API allocations per knowledge base / tenant workspace.
    """

    @staticmethod
    def create_isolated_tools(
        knowledge_base_id: str,
        http_client: AsyncClient
    ) -> Dict[str, Any]:
        """
        Constructs a runtime-isolated dictionary of system tools.
        """
        # 1. In production, look up tenant-specific configurations from an admin DB:
        # e.g., config = db.lookup_tenant(knowledge_base_id)

        # 2. Scope the database query tool strictly to this tenant's connection string
        tenant_db_url = f"postgresql+asyncpg://tenant_{knowledge_base_id}:secure_pass@localhost/prod_db"
        db_tool = SecureSQLQueryTool(connection_string=tenant_db_url)

        # 3. Provision the web search utility (could use shared enterprise or dedicated keys)
        tavily_key = "tvly-prod-isolated-token-2026"
        web_tool = TavilyWebSearchTool(client=http_client, api_key=tavily_key)

        return {
            "web_search": web_tool,
            "database_query": db_tool
        }
```

[DEMO] How Node reads the TOOLS — should not exist in code:

```python
async def run_tenant_agent_pipeline():
    # 1. Define runtime parameters for the specific workspace session
    current_kb_id = "skh_hrmis2_production"
    user_query = "What was our employee turnover rate in the Q1 report?"

    # 2. Instantiate the thread-safe HTTP client session pool
    async with AsyncClient() as httpx_client:

        # 3. Call your factory method to build isolated, sandboxed tools
        tenant_tools = TenantToolFactory.create_isolated_tools(
            knowledge_base_id=current_kb_id, http_client=httpx_client
        )

        # 4. Compile the target LangGraph layout
        compiled_graph = AdaptiveRagGraphFactory().compile_graph()

        # 5. Build the initial input state schema dictionary
        initial_state = {
            "question": user_query,
            "knowledge_base_id": current_kb_id,
            "chat_history": [],
            "documents": [],
            "loop_count": 0,
        }

        # 6. Bind the isolated tools to the LangGraph execution configuration context layer
        # This keeps the tools available to any node executing inside this run
        config = {"configurable": {"tools": tenant_tools}}

        print(f"--- Firing Graph execution loop for tenant: {current_kb_id} ---")

        # 7. Execute the graph asynchronously
        final_state = await compiled_graph.ainvoke(initial_state, config=config)

        # 8. Extract the execution outputs returned to the final state state machine
        print("\n--- Execution Complete ---")
        print(f"Answer: {final_state.get('generation')}")

# Run the async loop
if __name__ == "__main__":
    asyncio.run(run_tenant_agent_pipeline())
```

Inside the node (web\_search):

```python
# src/app/agent/nodes/web_search.py
from typing import Dict, Any
from src.app.agent.state import AgentState

async def execute_web_search(state: AgentState, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Stateless node that extracts the isolated tool set from runtime configurations.
    """
    # Pull the tools dictionary that you passed into config["configurable"]["tools"]
    runtime_tools = config.get("configurable", {}).get("tools", {})
    web_search_tool = runtime_tools.get("web_search")

    if not web_search_tool:
        raise RuntimeError("The sandboxed web search tool was not injected into the runtime config.")

    # Run your isolated tool securely
    query = state.get("standalone_question") or state["question"]
    search_results = await web_search_tool.arun(query=query)

    # ... format and append search_results to state["documents"] ...
    return {"documents": search_results}
```
