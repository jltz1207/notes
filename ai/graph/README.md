# LangGraph Agent Notes — Index

> Split from a single `Graph (Agent).md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/).

## Overview

- [overview.md](overview.md) — Learning roadmap (Phase 1-5: chains, memory, agents, productionalization, multi-modal RAG)

## Runtime & Config

- [runtime-config/config-and-thread-id.md](runtime-config/config-and-thread-id.md) — LangGraph integration, `config`, `thread_id`, checkpointer save/load
- [runtime-config/dynamic-runtime-injection.md](runtime-config/dynamic-runtime-injection.md) — Field injection timeline (before execution / at step entry)
- [runtime-config/execution-guardrails.md](runtime-config/execution-guardrails.md) — `recursion_limit`, passing copied config to sub-runnables

## Streaming

- [streaming/streaming-and-invoke.md](streaming/streaming-and-invoke.md) — The five streaming modes, `updates` vs `values`, token streaming
- [streaming/astream-events.md](streaming/astream-events.md) — `astream_events`, event lifecycle, event types
- [streaming/http-streaming-response.md](streaming/http-streaming-response.md) — Raw binary streams vs SSE, header strategy, MIME types
- [streaming/streaming-flow.md](streaming/streaming-flow.md) — Async + astream request/response flow end-to-end

## Tools & Edges

- [tools-and-edges/conditional-edges.md](tools-and-edges/conditional-edges.md) — Conditional edges, ReAct pattern
- [tools-and-edges/tools.md](tools-and-edges/tools.md) — Binding tools, ToolNode, conditional edge, ToolMessage
- [tools-and-edges/tool-details.md](tools-and-edges/tool-details.md) — AIMessage, ways to pass tools, `tool_calls` structure
- [tools-and-edges/toolnode.md](tools-and-edges/toolnode.md) — ToolNode implementation, manual tool handling, multi-LLM routing
- [tools-and-edges/parallel-tool-calls.md](tools-and-edges/parallel-tool-calls.md) — `parallel_tool_calls=True`

## State Management

- [state-management/reducers.md](state-management/reducers.md) — Reducers, `Annotated + add_messages`, custom reducers
- [state-management/checkpointer-short-term.md](state-management/checkpointer-short-term.md) — Short-term checkpointer basics, SQLite/Postgres external checkpointers
- [state-management/get-state.md](state-management/get-state.md) — Retrieving current state and full checkpoint history
- [state-management/async-advantages.md](state-management/async-advantages.md) — Why async: non-blocking I/O, throughput, connection pooling

## Memory

- [memory/memory-store.md](memory/memory-store.md) — Long-term `MemoryStore`, namespaces, short-term + long-term together
- [memory/schema-structured-output.md](memory/schema-structured-output.md) — User profile schema, chatbot with profile
- [memory/trustcall.md](memory/trustcall.md) — TrustCall basics, PatchDoc, collection schemas, updating memory
- [memory/memory-types.md](memory/memory-types.md) — MemoryStore vs TrustCall data structures

## Debugging

- [debugging-and-auditing.md](debugging-and-auditing.md) — `with_listeners`, tracking sensors, extraction/formatting

## Memory Agent Project

- [memory-agent-project.md](memory-agent-project.md) — Life cycle, schema, instruction template, node, graph

## Time Travel & Sub-Graphs

- [time-travel-and-subgraph/time-travel.md](time-travel-and-subgraph/time-travel.md) — Checkpoint properties, viewing history, branching from the past
- [time-travel-and-subgraph/sub-graph.md](time-travel-and-subgraph/sub-graph.md) — Manager/worker pattern, nesting graphs, state translation

## Map-Reduce & Parallel Branching

- [map-reduce-and-parallel/map-reduce.md](map-reduce-and-parallel/map-reduce.md) — Fan-out/fan-in, Joke Project example
- [map-reduce-and-parallel/parallel-branch.md](map-reduce-and-parallel/parallel-branch.md) — Diamond pattern, waiting for nodes, ordering state updates

## State Schema

- [state-schema/schema-basics.md](state-schema/schema-basics.md) — TypedDict vs dataclass vs Pydantic
- [state-schema/pruning.md](state-schema/pruning.md) — RemoveMessage, summarization pattern, `trim_messages`
- [state-schema/multiple-schema.md](state-schema/multiple-schema.md) — Multiple schemas, input/output schema

## Human In The Loop

- [human-in-the-loop/static-breakpoints.md](human-in-the-loop/static-breakpoints.md) — Setting up and interacting with static breakpoints
- [human-in-the-loop/dynamic-breakpoints.md](human-in-the-loop/dynamic-breakpoints.md) — Dynamic breakpoints, `interrupt`, `Command(resume=...)`, `NodeInterrupt`
- [human-in-the-loop/edit-state-time-travel.md](human-in-the-loop/edit-state-time-travel.md) — Editing graph state during a breakpoint

## Research Assistant Project

- [research-assistant-project/project-design.md](research-assistant-project/project-design.md) — Manager, interview phase, execution/demo flow
- [research-assistant-project/generate-analysts-subgraph.md](research-assistant-project/generate-analysts-subgraph.md) — Generate Analysts sub-graph
- [research-assistant-project/conduct-interview-subgraph.md](research-assistant-project/conduct-interview-subgraph.md) — Conduct Interview sub-graph, full code

## Deployment

- [deployment/deployment-localhost.md](deployment/deployment-localhost.md) — Deployment architecture, `langgraph dev`, directory structure
- [deployment/langgraph-json-and-agent.md](deployment/langgraph-json-and-agent.md) — `langgraph.json`, `agent.py` requirements, LangSmith UI
- [deployment/deployment-cloud.md](deployment/deployment-cloud.md) — Docker build, Redis/Postgres recompile for checkpointer/store

## LangGraph Host (Client API)

- [langgraph-host/connecting-and-threads.md](langgraph-host/connecting-and-threads.md) — Setup connection, thread lifecycle, state/history management, search & metrics
- [langgraph-host/time-travel-and-runs.md](langgraph-host/time-travel-and-runs.md) — Fork/resume via host API, creating & managing runs
- [langgraph-host/stores.md](langgraph-host/stores.md) — `client.stores`

## Website Generator Project

- [website-generator-project.md](website-generator-project.md) — Planning, map-reduce execution, parallel tools, integration, QA phases

## Misc Notes

- [misc-notes.md](misc-notes.md) — API/TavilySearch stub, context window handling, RAG/vector retrieval comparison table
