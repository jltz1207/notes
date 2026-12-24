# RAG Architecture

---
# 1  \- Knowledge Base Project (by Claude)

**ai-knowledge-assistant/**  
**├── README.md**  
**├── pyproject.toml**  
**├── .env.example**  
**├── .gitignore**  
**├── docker-compose.yml**  
**├── Makefile**  
**├── alembic.ini**  
**├── alembic/**  
**│   ├── env.py**  
**│   ├── script.py.mako**  
**│   └── versions/**  
**│       ├── 0001\_initial\_schema.py**  
**│       ├── 0002\_add\_knowledge\_bases.py**  
**│       └── 0003\_add\_conversations\_messages.py**  
**│**  
**├── src/**  
**│   └── app/**  
**│       ├── \_\_init\_\_.py**  
**│       ├── main.py                          \# FastAPI app factory, lifespan, router mounting**  
**│       │**  
**│       ├── core/**  
**│       │   ├── config.py                    \# pydantic-settings, env-based config**  
**│       │   ├── logging.py                   \# structured logging setup**  
**│       │   ├── security.py                  \# JWT/OAuth2, password hashing**  
**│       │   ├── constants.py**  
**│       │   └── exceptions.py                \# domain exceptions \+ handlers**  
**│       │**  
**│       ├── api/**  
**│       │   ├── deps.py                      \# get\_db, get\_current\_user, get\_rag\_pipeline**  
**│       │   └── v1/**  
**│       │       ├── router.py                 \# aggregates all endpoint routers**  
**│       │       └── endpoints/**  
**│       │           ├── auth.py**  
**│       │           ├── users.py**  
**│       │           ├── knowledge\_bases.py**  
**│       │           ├── documents.py**  
**│       │           ├── conversations.py**  
**│       │           ├── chat.py               \# streaming chat endpoint (SSE/WS)**  
**│       │           ├── feedback.py**  
**│       │           └── health.py**  
**│       │**  
**│       ├── db/**  
**│       │   ├── base.py                       \# DeclarativeBase**  
**│       │   ├── session.py                    \# engine, SessionLocal, get\_db**  
**│       │   └── init\_db.py**  
**│       │**  
**│       ├── models/                           \# SQLAlchemy ORM models**  
**│       │   ├── user.py**  
**│       │   ├── organization.py                \# multi-tenant root entity**  
**│       │   ├── knowledge\_base.py**  
**│       │   ├── document.py**  
**│       │   ├── document\_chunk.py              \# chunk metadata mirrored from Chroma**  
**│       │   ├── conversation.py**  
**│       │   ├── message.py**  
**│       │   ├── feedback.py**  
**│       │   └── audit\_log.py**  
**│       │**  
**│       ├── schemas/                           \# Pydantic request/response models**  
**│       │   ├── user.py**  
**│       │   ├── knowledge\_base.py**  
**│       │   ├── document.py**  
**│       │   ├── conversation.py**  
**│       │   ├── message.py**  
**│       │   ├── chat.py**  
**│       │   └── common.py                      \# pagination, generic response envelopes**  
**│       │**  
**│       ├── repositories/                       \# data-access layer, isolates SQLAlchemy**  
**│       │   ├── base.py**  
**│       │   ├── user\_repository.py**  
**│       │   ├── knowledge\_base\_repository.py**  
**│       │   ├── document\_repository.py**  
**│       │   └── conversation\_repository.py**  
**│       │**  
**│       ├── services/                            \# business logic, orchestrates repos \+ RAG \+ agent**  
**│       │   ├── auth\_service.py**  
**│       │   ├── user\_service.py**  
**│       │   ├── knowledge\_base\_service.py**  
**│       │   ├── document\_service.py**  
**│       │   ├── ingestion\_service.py**  
**│       │   └── conversation\_service.py**  
**│       │**  
**│       ├── rag/                                  \# LangChain LCEL pipeline**  
**│       │   ├── pipeline.py                       \# composed LCEL chain (the "|" pipeline)**  
**│       │   ├── retriever.py                      \# wraps ChromaDB as a LangChain retriever**  
**│       │   ├── prompts/**  
**│       │   │   ├── system\_prompt.py**  
**│       │   │   ├── condense\_question\_prompt.py**  
**│       │   │   ├── qa\_prompt.py**  
**│       │   │   └── citation\_prompt.py**  
**│       │   ├── chains/**  
**│       │   │   ├── condense\_chain.py             \# rewrites follow-up Qs using history**  
**│       │   │   ├── retrieval\_chain.py**  
**│       │   │   ├── citation\_chain.py             \# attaches source citations**  
**│       │   │   └── summarization\_chain.py**  
**│       │   ├── loaders/**  
**│       │   │   ├── pdf\_loader.py**  
**│       │   │   ├── docx\_loader.py**  
**│       │   │   ├── html\_loader.py**  
**│       │   │   ├── csv\_loader.py**  
**│       │   │   └── url\_loader.py**  
**│       │   ├── splitters/**  
**│       │   │   ├── recursive\_splitter.py**  
**│       │   │   └── semantic\_splitter.py**  
**│       │   ├── embeddings/**  
**│       │   │   ├── embedding\_factory.py**  
**│       │   │   └── providers/**  
**│       │   │       ├── openai\_embeddings.py**  
**│       │   │       └── local\_embeddings.py**  
**│       │   └── output\_parsers/**  
**│       │       ├── citation\_parser.py**  
**│       │       └── structured\_parser.py**  
**│       │**  
**│       ├── agent/                                 \# LangGraph orchestration layer**  
**│       │   ├── graph.py                            \# StateGraph wiring (build\_graph())**  
**│       │   ├── state.py                            \# AgentState (TypedDict)**  
**│       │   ├── nodes/**  
**│       │   │   ├── router\_node.py                  \# decide: KB search vs tool vs direct answer**  
**│       │   │   ├── retrieval\_node.py**  
**│       │   │   ├── grading\_node.py                 \# relevance / hallucination grading**  
**│       │   │   ├── rewrite\_node.py                 \# query rewriting on low-relevance hits**  
**│       │   │   ├── generation\_node.py**  
**│       │   │   ├── tool\_node.py**  
**│       │   │   └── fallback\_node.py**  
**│       │   ├── edges/**  
**│       │   │   └── conditional\_edges.py**  
**│       │   ├── tools/**  
**│       │   │   ├── kb\_search\_tool.py**  
**│       │   │   ├── web\_search\_tool.py**  
**│       │   │   └── sql\_tool.py**  
**│       │   └── checkpoints/**  
**│       │       └── postgres\_checkpointer.py        \# LangGraph state persisted in Postgres**  
**│       │**  
**│       ├── vectorstore/                            \# ChromaDB integration**  
**│       │   ├── client.py                            \# Chroma client/connection factory**  
**│       │   ├── collection\_manager.py                \# one collection per knowledge\_base\_id**  
**│       │   ├── indexer.py                            \# upsert/delete chunk embeddings**  
**│       │   └── schema.py                             \# metadata contract for vectors**  
**│       │**  
**│       ├── ingestion/                                \# document → chunks → vectors pipeline**  
**│       │   ├── pipeline.py**  
**│       │   ├── extractors/**  
**│       │   ├── preprocessors/**  
**│       │   └── chunkers/**  
**│       │**  
**│       ├── workers/                                  \# async/background jobs**  
**│       │   ├── celery\_app.py**  
**│       │   └── tasks/**  
**│       │       ├── ingestion\_tasks.py**  
**│       │       ├── reindex\_tasks.py**  
**│       │       └── cleanup\_tasks.py**  
**│       │**  
**│       ├── middleware/**  
**│       │   ├── rate\_limiter.py**  
**│       │   ├── request\_logger.py**  
**│       │   └── error\_handler.py**  
**│       │**  
**│       └── utils/**  
**│           ├── file\_utils.py**  
**│           ├── token\_counter.py**  
**│           ├── hashing.py**  
**│           └── validators.py**  
**│**  
**├── tests/**  
**│   ├── unit/**  
**│   │   ├── test\_services/**  
**│   │   ├── test\_rag/**  
**│   │   ├── test\_agent/**  
**│   │   └── test\_repositories/**  
**│   ├── integration/**  
**│   │   ├── test\_api/**  
**│   │   └── test\_db/**  
**│   ├── e2e/**  
**│   ├── fixtures/**  
**│   └── conftest.py**  
**│**  
**├── scripts/**  
**│   ├── seed\_db.py**  
**│   ├── reindex\_vectorstore.py**  
**│   ├── create\_superuser.py**  
**│   └── backup\_chroma.py**  
**│**  
**├── infra/**  
**│   ├── docker/**  
**│   │   ├── api.Dockerfile**  
**│   │   ├── worker.Dockerfile**  
**│   │   └── nginx.conf**  
**│   ├── k8s/**  
**│   │   ├── deployment.yaml**  
**│   │   ├── service.yaml**  
**│   │   ├── configmap.yaml**  
**│   │   ├── secrets.yaml**  
**│   │   └── ingress.yaml**  
**│   └── terraform/**  
**│       ├── main.tf**  
**│       ├── variables.tf**  
**│       └── outputs.tf**  
**│**  
**├── monitoring/**  
**│   ├── prometheus.yml**  
**│   ├── grafana\_dashboards/**  
**│   └── langsmith\_config.py**  
**│**  
**└── docs/**  
    **├── architecture.md**  
    **├── api\_reference.md**  
    **├── data\_model.md**  
    **└── deployment\_guide.md**

---

**RAG Extracts**

**│       ├── rag/                                  \# LangChain LCEL pipeline**  
**│       │   ├── pipeline.py                       \# composed LCEL chain (the "|" pipeline)**  
**│       │   ├── retriever.py                      \# wraps ChromaDB as a LangChain retriever**  
**│       │   ├── prompts/**  
**│       │   │   ├── system\_prompt.py**  
**│       │   │   ├── condense\_question\_prompt.py**  
**│       │   │   ├── qa\_prompt.py**  
**│       │   │   └── citation\_prompt.py**  
**│       │   ├── chains/**  
**│       │   │   ├── condense\_chain.py             \# rewrites follow-up Qs using history**  
**│       │   │   ├── retrieval\_chain.py**  
**│       │   │   ├── citation\_chain.py             \# attaches source citations**  
**│       │   │   └── summarization\_chain.py**  
**│       │   ├── loaders/**  
**│       │   │   ├── pdf\_loader.py**  
**│       │   │   ├── docx\_loader.py**  
**│       │   │   ├── html\_loader.py**  
**│       │   │   ├── csv\_loader.py**  
**│       │   │   └── url\_loader.py**  
**│       │   ├── splitters/**  
**│       │   │   ├── recursive\_splitter.py**  
**│       │   │   └── semantic\_splitter.py**  
**│       │   ├── embeddings/**  
**│       │   │   ├── embedding\_factory.py**  
**│       │   │   └── providers/**  
**│       │   │       ├── openai\_embeddings.py**  
**│       │   │       └── local\_embeddings.py**  
**│       │   └── output\_parsers/**  
**│       │       ├── citation\_parser.py**  
**│       │       └── structured\_parser.py**

