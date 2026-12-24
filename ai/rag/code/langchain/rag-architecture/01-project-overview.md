---
title: RAG 專案架構總覽
aliases: [RAG architecture, RAG project structure]
tags: [rag, langchain, architecture]
created: 2026-08-03
related: ["[[08-pipeline-layer]]", "[[06-prompt-layer]]"]
---

# RAG Architecture

---
# 1  \- Knowledge Base Project (by Claude)

```text
ai-knowledge-assistant/
├── README.md
├── pyproject.toml
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Makefile
├── alembic.ini
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── 0001_initial_schema.py
│       ├── 0002_add_knowledge_bases.py
│       └── 0003_add_conversations_messages.py
│
├── src/
│   └── app/
│       ├── __init__.py
│       ├── main.py                          # FastAPI app factory, lifespan, router mounting
│       │
│       ├── core/
│       │   ├── config.py                    # pydantic-settings, env-based config
│       │   ├── logging.py                   # structured logging setup
│       │   ├── security.py                  # JWT/OAuth2, password hashing
│       │   ├── constants.py
│       │   └── exceptions.py                # domain exceptions + handlers
│       │
│       ├── api/
│       │   ├── deps.py                      # get_db, get_current_user, get_rag_pipeline
│       │   └── v1/
│       │       ├── router.py                 # aggregates all endpoint routers
│       │       └── endpoints/
│       │           ├── auth.py
│       │           ├── users.py
│       │           ├── knowledge_bases.py
│       │           ├── documents.py
│       │           ├── conversations.py
│       │           ├── chat.py               # streaming chat endpoint (SSE/WS)
│       │           ├── feedback.py
│       │           └── health.py
│       │
│       ├── db/
│       │   ├── base.py                       # DeclarativeBase
│       │   ├── session.py                    # engine, SessionLocal, get_db
│       │   └── init_db.py
│       │
│       ├── models/                           # SQLAlchemy ORM models
│       │   ├── user.py
│       │   ├── organization.py                # multi-tenant root entity
│       │   ├── knowledge_base.py
│       │   ├── document.py
│       │   ├── document_chunk.py              # chunk metadata mirrored from Chroma
│       │   ├── conversation.py
│       │   ├── message.py
│       │   ├── feedback.py
│       │   └── audit_log.py
│       │
│       ├── schemas/                           # Pydantic request/response models
│       │   ├── user.py
│       │   ├── knowledge_base.py
│       │   ├── document.py
│       │   ├── conversation.py
│       │   ├── message.py
│       │   ├── chat.py
│       │   └── common.py                      # pagination, generic response envelopes
│       │
│       ├── repositories/                       # data-access layer, isolates SQLAlchemy
│       │   ├── base.py
│       │   ├── user_repository.py
│       │   ├── knowledge_base_repository.py
│       │   ├── document_repository.py
│       │   └── conversation_repository.py
│       │
│       ├── services/                            # business logic, orchestrates repos + RAG + agent
│       │   ├── auth_service.py
│       │   ├── user_service.py
│       │   ├── knowledge_base_service.py
│       │   ├── document_service.py
│       │   ├── ingestion_service.py
│       │   └── conversation_service.py
│       │
│       ├── rag/                                  # LangChain LCEL pipeline
│       │   ├── pipeline.py                       # composed LCEL chain (the "|" pipeline)
│       │   ├── retriever.py                      # wraps ChromaDB as a LangChain retriever
│       │   ├── prompts/
│       │   │   ├── system_prompt.py
│       │   │   ├── condense_question_prompt.py
│       │   │   ├── qa_prompt.py
│       │   │   └── citation_prompt.py
│       │   ├── chains/
│       │   │   ├── condense_chain.py             # rewrites follow-up Qs using history
│       │   │   ├── retrieval_chain.py
│       │   │   ├── citation_chain.py             # attaches source citations
│       │   │   └── summarization_chain.py
│       │   ├── loaders/
│       │   │   ├── pdf_loader.py
│       │   │   ├── docx_loader.py
│       │   │   ├── html_loader.py
│       │   │   ├── csv_loader.py
│       │   │   └── url_loader.py
│       │   ├── splitters/
│       │   │   ├── recursive_splitter.py
│       │   │   └── semantic_splitter.py
│       │   ├── embeddings/
│       │   │   ├── embedding_factory.py
│       │   │   └── providers/
│       │   │       ├── openai_embeddings.py
│       │   │       └── local_embeddings.py
│       │   └── output_parsers/
│       │       ├── citation_parser.py
│       │       └── structured_parser.py
│       │
│       ├── agent/                                 # LangGraph orchestration layer
│       │   ├── graph.py                            # StateGraph wiring (build_graph())
│       │   ├── state.py                            # AgentState (TypedDict)
│       │   ├── nodes/
│       │   │   ├── router_node.py                  # decide: KB search vs tool vs direct answer
│       │   │   ├── retrieval_node.py
│       │   │   ├── grading_node.py                 # relevance / hallucination grading
│       │   │   ├── rewrite_node.py                 # query rewriting on low-relevance hits
│       │   │   ├── generation_node.py
│       │   │   ├── tool_node.py
│       │   │   └── fallback_node.py
│       │   ├── edges/
│       │   │   └── conditional_edges.py
│       │   ├── tools/
│       │   │   ├── kb_search_tool.py
│       │   │   ├── web_search_tool.py
│       │   │   └── sql_tool.py
│       │   └── checkpoints/
│       │       └── postgres_checkpointer.py        # LangGraph state persisted in Postgres
│       │
│       ├── vectorstore/                            # ChromaDB integration
│       │   ├── client.py                            # Chroma client/connection factory
│       │   ├── collection_manager.py                # one collection per knowledge_base_id
│       │   ├── indexer.py                            # upsert/delete chunk embeddings
│       │   └── schema.py                             # metadata contract for vectors
│       │
│       ├── ingestion/                                # document → chunks → vectors pipeline
│       │   ├── pipeline.py
│       │   ├── extractors/
│       │   ├── preprocessors/
│       │   └── chunkers/
│       │
│       ├── workers/                                  # async/background jobs
│       │   ├── celery_app.py
│       │   └── tasks/
│       │       ├── ingestion_tasks.py
│       │       ├── reindex_tasks.py
│       │       └── cleanup_tasks.py
│       │
│       ├── middleware/
│       │   ├── rate_limiter.py
│       │   ├── request_logger.py
│       │   └── error_handler.py
│       │
│       └── utils/
│           ├── file_utils.py
│           ├── token_counter.py
│           ├── hashing.py
│           └── validators.py
│
├── tests/
│   ├── unit/
│   │   ├── test_services/
│   │   ├── test_rag/
│   │   ├── test_agent/
│   │   └── test_repositories/
│   ├── integration/
│   │   ├── test_api/
│   │   └── test_db/
│   ├── e2e/
│   ├── fixtures/
│   └── conftest.py
│
├── scripts/
│   ├── seed_db.py
│   ├── reindex_vectorstore.py
│   ├── create_superuser.py
│   └── backup_chroma.py
│
├── infra/
│   ├── docker/
│   │   ├── api.Dockerfile
│   │   ├── worker.Dockerfile
│   │   └── nginx.conf
│   ├── k8s/
│   │   ├── deployment.yaml
│   │   ├── service.yaml
│   │   ├── configmap.yaml
│   │   ├── secrets.yaml
│   │   └── ingress.yaml
│   └── terraform/
│       ├── main.tf
│       ├── variables.tf
│       └── outputs.tf
│
├── monitoring/
│   ├── prometheus.yml
│   ├── grafana_dashboards/
│   └── langsmith_config.py
│
└── docs/
    ├── architecture.md
    ├── api_reference.md
    ├── data_model.md
    └── deployment_guide.md
```

---

**RAG Extracts**

```text
│       ├── rag/                                  # LangChain LCEL pipeline
│       │   ├── pipeline.py                       # composed LCEL chain (the "|" pipeline)
│       │   ├── retriever.py                      # wraps ChromaDB as a LangChain retriever
│       │   ├── prompts/
│       │   │   ├── system_prompt.py
│       │   │   ├── condense_question_prompt.py
│       │   │   ├── qa_prompt.py
│       │   │   └── citation_prompt.py
│       │   ├── chains/
│       │   │   ├── condense_chain.py             # rewrites follow-up Qs using history
│       │   │   ├── retrieval_chain.py
│       │   │   ├── citation_chain.py             # attaches source citations
│       │   │   └── summarization_chain.py
│       │   ├── loaders/
│       │   │   ├── pdf_loader.py
│       │   │   ├── docx_loader.py
│       │   │   ├── html_loader.py
│       │   │   ├── csv_loader.py
│       │   │   └── url_loader.py
│       │   ├── splitters/
│       │   │   ├── recursive_splitter.py
│       │   │   └── semantic_splitter.py
│       │   ├── embeddings/
│       │   │   ├── embedding_factory.py
│       │   │   └── providers/
│       │   │       ├── openai_embeddings.py
│       │   │       └── local_embeddings.py
│       │   └── output_parsers/
│       │       ├── citation_parser.py
│       │       └── structured_parser.py
```

