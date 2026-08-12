# Stores

## client.stores

- manages the **Long-Term Memory** of your assistant ecosystem

# Import packages

\# LangGraph  
from langgraph.graph import StateGraph, START, END  
from langgraph.graph import MessagesState  
from langgraph.graph.message import add\_messages, RemoveMessage  
from langgraph.graph.message import add\_messages  
from langgraph.types import interrupt, Command  
from langgraph.store.base import BaseStore  
from langgraph.store.memory import InMemoryStore  
from langgraph.checkpoint.memory import MemorySaver   
from langgraph.prebuilt import ToolNode   
\# LangChain  
from langchain\_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage  
from langchain\_core.runnables.config import RunnableConfig  
from langchain\_core.tools import tool 

\# Postgres  
import psycopg  
from psycopg\_pool import ConnectionPool  
from langgraph.store.postgres import PostgresStore  
from langgraph.checkpoint.postgres import PostgresSaver

\# llm  
from langchain\_google\_genai import ChatGoogleGenerativeAI  
import google.genai as genai

\# Typing \+ Pydantic  
from typing import TypedDict, Annotated, Optional, Literal  
from typing import TypedDict, Annotated, Optional  
from typing import TypedDict  
from pydantic import BaseModel, Field, EmailStr

\# TrustCall  
from trustcall import create\_extractor

\# Environment / Config  
import os  
from dotenv import load\_dotenv

\# Python Library (standard)  
from uuid import uuid4  
import uuid   
import operator  
import sqlite3  
from datetime import datetime 

\# Display Tools   
from IPython.display import Image, display 

