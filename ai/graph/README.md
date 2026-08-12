# LangGraph Agent Notes — Index

> Split from a single `Graph (Agent).md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/).

## Overview

- [01-overview.md](01-overview.md) — Learning roadmap (Phase 1-5: chains, memory, agents, productionalization, multi-modal RAG)

## Runtime & Config

- [runtime-config/01-config-and-thread-id.md](runtime-config/01-config-and-thread-id.md) — LangGraph integration, `config`, `thread_id`, checkpointer save/load
- [runtime-config/02-dynamic-runtime-injection.md](runtime-config/02-dynamic-runtime-injection.md) — Field injection timeline (before execution / at step entry)
- [runtime-config/03-execution-guardrails.md](runtime-config/03-execution-guardrails.md) — `recursion_limit`, passing copied config to sub-runnables

## Streaming

- [streaming/01-streaming-and-invoke.md](streaming/01-streaming-and-invoke.md) — The five streaming modes, `updates` vs `values`, token streaming
- [streaming/02-astream-events.md](streaming/02-astream-events.md) — `astream_events`, event lifecycle, event types
- [streaming/03-http-streaming-response.md](streaming/03-http-streaming-response.md) — Raw binary streams vs SSE, header strategy, MIME types
- [streaming/04-streaming-flow.md](streaming/04-streaming-flow.md) — Async + astream request/response flow end-to-end

## Tools & Edges

- [tools-and-edges/01-conditional-edges.md](tools-and-edges/01-conditional-edges.md) — Conditional edges, ReAct pattern
- [tools-and-edges/02-tools.md](tools-and-edges/02-tools.md) — Binding tools, ToolNode, conditional edge, ToolMessage
- [tools-and-edges/03-tool-details.md](tools-and-edges/03-tool-details.md) — AIMessage, ways to pass tools, `tool_calls` structure
- [tools-and-edges/04-toolnode.md](tools-and-edges/04-toolnode.md) — ToolNode implementation, manual tool handling, multi-LLM routing
- [tools-and-edges/05-parallel-tool-calls.md](tools-and-edges/05-parallel-tool-calls.md) — `parallel_tool_calls=True`

## State Management

- [state-management/01-reducers.md](state-management/01-reducers.md) — Reducers, `Annotated + add_messages`, custom reducers
- [state-management/02-checkpointer-short-term.md](state-management/02-checkpointer-short-term.md) — Short-term checkpointer basics, SQLite/Postgres external checkpointers
- [state-management/03-get-state.md](state-management/03-get-state.md) — Retrieving current state and full checkpoint history
- [state-management/04-async-advantages.md](state-management/04-async-advantages.md) — Why async: non-blocking I/O, throughput, connection pooling

## Memory

- [memory/01-memory-store.md](memory/01-memory-store.md) — Long-term `MemoryStore`, namespaces, short-term + long-term together
- [memory/02-schema-structured-output.md](memory/02-schema-structured-output.md) — User profile schema, chatbot with profile
- [memory/03-trustcall.md](memory/03-trustcall.md) — TrustCall basics, PatchDoc, collection schemas, updating memory
- [memory/04-memory-types.md](memory/04-memory-types.md) — MemoryStore vs TrustCall data structures

## Debugging

- [02-debugging-and-auditing.md](02-debugging-and-auditing.md) — `with_listeners`, tracking sensors, extraction/formatting

## Memory Agent Project

- [03-memory-agent-project.md](03-memory-agent-project.md) — Life cycle, schema, instruction template, node, graph

## Time Travel & Sub-Graphs

- [time-travel-and-subgraph/01-time-travel.md](time-travel-and-subgraph/01-time-travel.md) — Checkpoint properties, viewing history, branching from the past
- [time-travel-and-subgraph/02-sub-graph.md](time-travel-and-subgraph/02-sub-graph.md) — Manager/worker pattern, nesting graphs, state translation

## Map-Reduce & Parallel Branching

- [map-reduce-and-parallel/01-map-reduce.md](map-reduce-and-parallel/01-map-reduce.md) — Fan-out/fan-in, Joke Project example
- [map-reduce-and-parallel/02-parallel-branch.md](map-reduce-and-parallel/02-parallel-branch.md) — Diamond pattern, waiting for nodes, ordering state updates

## State Schema

- [state-schema/01-schema-basics.md](state-schema/01-schema-basics.md) — TypedDict vs dataclass vs Pydantic
- [state-schema/02-pruning.md](state-schema/02-pruning.md) — RemoveMessage, summarization pattern, `trim_messages`
- [state-schema/03-multiple-schema.md](state-schema/03-multiple-schema.md) — Multiple schemas, input/output schema

## Human In The Loop

- [human-in-the-loop/01-static-breakpoints.md](human-in-the-loop/01-static-breakpoints.md) — Setting up and interacting with static breakpoints
- [human-in-the-loop/02-dynamic-breakpoints.md](human-in-the-loop/02-dynamic-breakpoints.md) — Dynamic breakpoints, `interrupt`, `Command(resume=...)`, `NodeInterrupt`
- [human-in-the-loop/03-edit-state-time-travel.md](human-in-the-loop/03-edit-state-time-travel.md) — Editing graph state during a breakpoint

## Research Assistant Project

- [research-assistant-project/01-project-design.md](research-assistant-project/01-project-design.md) — Manager, interview phase, execution/demo flow
- [research-assistant-project/02-generate-analysts-subgraph.md](research-assistant-project/02-generate-analysts-subgraph.md) — Generate Analysts sub-graph
- [research-assistant-project/03-conduct-interview-subgraph.md](research-assistant-project/03-conduct-interview-subgraph.md) — Conduct Interview sub-graph, full code

## Deployment

- [deployment/01-deployment-localhost.md](deployment/01-deployment-localhost.md) — Deployment architecture, `langgraph dev`, directory structure
- [deployment/02-langgraph-json-and-agent.md](deployment/02-langgraph-json-and-agent.md) — `langgraph.json`, `agent.py` requirements, LangSmith UI
- [deployment/03-deployment-cloud.md](deployment/03-deployment-cloud.md) — Docker build, Redis/Postgres recompile for checkpointer/store

## LangGraph Host (Client API)

- [langgraph-host/01-connecting-and-threads.md](langgraph-host/01-connecting-and-threads.md) — Setup connection, thread lifecycle, state/history management, search & metrics
- [langgraph-host/02-time-travel-and-runs.md](langgraph-host/02-time-travel-and-runs.md) — Fork/resume via host API, creating & managing runs
- [langgraph-host/03-stores.md](langgraph-host/03-stores.md) — `client.stores`

## Website Generator Project

- [04-website-generator-project.md](04-website-generator-project.md) — Planning, map-reduce execution, parallel tools, integration, QA phases

## Misc Notes

- [05-misc-notes.md](05-misc-notes.md) — API/TavilySearch stub, context window handling, RAG/vector retrieval comparison table
