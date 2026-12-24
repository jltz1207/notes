---
title: Stores（client.stores）
aliases: [client.stores, LangGraph SDK store]
tags: [langgraph, agent, deployment, langgraph-sdk, store]
created: 2026-08-17
related: ["[[02-memory-store]]", "[[05-host-time-travel-and-runs]]"]
updated: 2026-10-28
---
# Stores（`client.stores`）

## 1. `client.stores`

- 管理整個 assistant 生態系的 **long-term memory**。
- 對應本地的 `MemoryStore`，見 [02-memory-store.md](../05-memory/02-memory-store.md)。

---
## 2. 常用 import 清單

```python
# LangGraph
from langgraph.graph import StateGraph, START, END
from langgraph.graph import MessagesState
from langgraph.graph.message import add_messages, RemoveMessage
from langgraph.graph.message import add_messages
from langgraph.types import interrupt, Command
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode

# LangChain
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_core.runnables.config import RunnableConfig
from langchain_core.tools import tool

# Postgres
import psycopg
from psycopg_pool import ConnectionPool
from langgraph.store.postgres import PostgresStore
from langgraph.checkpoint.postgres import PostgresSaver

# llm
from langchain_google_genai import ChatGoogleGenerativeAI
import google.genai as genai

# Typing + Pydantic
from typing import TypedDict, Annotated, Optional, Literal
from typing import TypedDict, Annotated, Optional
from typing import TypedDict
from pydantic import BaseModel, Field, EmailStr

# TrustCall
from trustcall import create_extractor

# Environment / Config
import os
from dotenv import load_dotenv

# Python Library (standard)
from uuid import uuid4
import uuid
import operator
import sqlite3
from datetime import datetime

# Display Tools
from IPython.display import Image, display
```
