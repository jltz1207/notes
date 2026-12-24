---
title: Deployment（Localhost）
aliases: [langgraph dev, LangGraph Studio, localhost deployment]
tags: [langgraph, agent, deployment, langgraph-cli, langsmith, studio]
created: 2026-08-17
related: ["[[02-langgraph-json-and-agent]]", "[[04-host-connecting-and-threads]]"]
updated: 2026-10-28
---
# Deployment（Localhost）

Deployment 是把「跑 script」變成「production API」。

- 在 LangChain 生態系裡，這由 **LangGraph Cloud**（整合在 LangSmith 裡）負責。

---
## 1. 目標：從 function 變成 endpoint

把 `app = builder.compile()` 變成一個 **REST API URL**（例如 `https://my-salary-bot.langchain.app/v1/invoke`）：
1. **支援多 user**：server 同時處理上千個 `thread_id`。
2. **可擴展**：100 個人同時用你的 bot 時，LangGraph Cloud 會啟動需要的資源。
3. **預設就有 persistence**：state 自動存進高效能的 database（Postgres），而不是只放在 RAM。

---
## 2. Deployment 架構

環境包含三個部分：
- **API Server**：處理從網站進來的 request。
- **Worker**：真正執行 node 的 Python 引擎。
- **Postgres Database**：「Checkpoint」儲存，記錄每一則 message 和每個變數。

---
## 3. 部署流程

**A. 設定檔（`langgraph.json`）**
- Studio 用的就是這個檔，部署也用同一個。
- 它告訴 cloud 要執行哪個檔案。
- 細節見 [02-langgraph-json-and-agent.md](02-langgraph-json-and-agent.md)。

**B. 連接 GitHub**
- 把 code push 到 GitHub repository。
- 登入 **LangSmith Dashboard**，到「Deployments」分頁，指向那個 GitHub repo。

**C. 環境變數**
- 在 LangSmith UI 加上 `OPENAI_API_KEY`、`TAVILY_API_KEY` 或任何 database credential。
- LangGraph Cloud 會安全地注入這些值。

---
## 4. 和部署好的 graph 互動

部署後就不再用 `app.invoke()`，而是用 client。

- LangChain 提供 JavaScript / TypeScript client 和 Python client 來呼叫你的新 API。

```javascript
import { Client } from "@langchain/langgraph-sdk";

const client = new Client({ url: "https://my-salary-bot.langchain.app" });

// Start a conversation
const result = await client.runs.stream(
  "thread-123", // The thread_id
  "my_agent",   // The graph name from langgraph.json
  { input: { messages: [{ role: "user", content: "Hi!" }] } }
);
```

強烈建議用 `@langchain/langgraph-sdk`，而不是直接打 raw HTTP request，三個主要原因：
- Streaming
- Types
- State 管理

- Python client 的用法見 [04-host-connecting-and-threads.md](04-host-connecting-and-threads.md)。

---
## 5. Localhost：`langgraph dev`

`langgraph dev` 是在 localhost host graph 的指令。

- 執行時，你的本機變成一個 host，啟動一個**本地 web server**（通常在 port 2024）。
- 這個 server 做兩件事：
  - **開放 API**：建立 endpoint，讓你透過 HTTP request 送 message、檢查 thread、更新 state。
  - **連接 UI**：提供 LangGraph Studio 網頁介面的「backend」。

---
### 5.1 Localhost 的「混合」架構

**① API（本機）**
- 位在 [http://localhost:2024](http://localhost:2024)。
- 可以完整存取 `agent.py` code、`.env` secret 和本地的 PostgreSQL database。

**② UI（LangSmith 的 server）**
- LangChain host 的 web app（在 [smith.langchain.com/studio](https://smith.langchain.com/studio)）。
- 可以把 LangSmith Studio 網站想成一個**遙控器**：
  - **連線**：打開網站時，它會問：「你的本地 API 在哪？」由你（或 URL 參數）告訴它 `http://localhost:2024`。
  - **溝通**：你的 **browser** 是橋樑。LangSmith 網站把指令送給 browser，browser 再送給本地 API。

---
### 5.2 HTTP 流程

1. **你在 LangSmith 網站按「Run」**。
2. **網站**送一個指令給你的 **browser**。
3. **browser** 送一個 POST request 到 `http://localhost:2024/runs`。
4. **本地 API** 執行 `agent.py`，連 **Postgres**、呼叫 **OpenAI**。
5. **本地 API** 把 response 串流回 **browser**。
6. **網站**即時更新 graph 的視覺化。

---
### 5.3 為什麼要用 Studio

`langgraph dev` 把你的 script 變成一個 **Service**，讓你可以：
- **視覺化**：看到 agent 走過的路徑。
- **Time Travel**：在 UI 點一個舊的 checkpoint，「fork」對話。
- **編輯**：透過友善的介面手動修改 DB 裡的變數，看 agent 怎麼反應。

---
## 6. 結構與步驟

### 6.1 目錄結構

```text
my-project/
├── studio/
│   ├── langgraph.json      <-- The configuration file
│   ├── agent.py             <-- Your LangGraph code
│   ├── requirements.txt     <-- Python dependencies
│   └── .env                 <-- Environment variables
```

- 資料夾通常命名為 `studio`。

---
### 6.2 在 localhost host 的流程

先安裝 CLI：

```bash
uv add "langgraph-cli[inmem]"
uv add "langgraph-cli[inmem]" --upgrade
```

1. 設定 `langgraph.json`。
2. 準備 `.env`（環境變數）。
3. 確認 Python code：
   - `agent.py` 要 export 一個 compile 好的 graph（例如 `graph = builder.compile()`）。
4. 啟動 development server：

```bash
cd path/to/your/studio
langgraph dev
```

5. 打開 Studio UI：
   - 複製 URL（例如 `https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024`）。
   - 在 browser 打開，用視覺化方式和 graph 互動。
