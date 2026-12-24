---
title: langgraph.json 與 agent.py
aliases: [langgraph.json, agent.py, langgraph config]
tags: [langgraph, agent, deployment, langgraph-json, langsmith]
created: 2026-08-17
related: ["[[03-deployment-cloud]]", "[[01-message-pruning]]", "[[01-deployment-localhost]]"]
updated: 2026-10-28
---
# langgraph.json 與 agent.py

## 1. langgraph.json

`langgraph.json` 是專案的 manifest，是 Python code 和 LangGraph 基礎設施之間的橋樑。

Server 從它知道：
- 要安裝哪些 dependency
- 哪個變數是你的 graph
- 去哪裡找 API key

---
### 1.1 範例

```json
{
  "dependencies": ["."],
  "graphs": {
    "salary_bot": "./agent.py:app"
  },
  "env": ".env",
  "python_version": "3.11",
  "dockerfile_lines": [
    "RUN apt-get update && apt-get install -y libpq-dev"
  ]
}
```

---
### 1.2 逐欄位說明

**① `dependencies`**
- `["."]` 是最常見的設定：告訴 LangGraph 去看目前資料夾的 `pyproject.toml`、`setup.py` 或 `requirements.txt`，把裡面列的全部安裝。
- 有特定的本地 package 時，可以列在這裡。

**② `graphs`**

這是最關鍵的部分：把一個**唯一名稱**對應到 code 裡的**特定變數**。
- **Key**（`"salary_bot"`）：之後在 URL 或 Client 裡用的名稱。
- **Value**（`"./agent.py:app"`）：
  - `./agent.py` 是 Python 檔的路徑。
  - `:app` 是你呼叫 `builder.compile()` 的那個變數名稱。
  - 如果變數叫 `graph`，就寫 `./agent.py:graph`。

**③ `env`**
- 指向存 API key（OpenAI、Anthropic、Tavily）的檔案。
- 指向 `.env` 後，LangGraph Studio 就知道要把那些 key 載入背景 process，node 才能真的呼叫 LLM。

**④ `python_version`**
- 選填，但建議填。可以指定 `3.11` 或 `3.12`。
- 留空的話，預設是 LangGraph Cloud 支援的目前穩定版本。

**⑤ `dockerfile_lines`（進階設定）**
- 有時 Python code 需要「系統層級」的工具（例如特定的 database driver 或 PDF 處理 library）。
- 因為 LangGraph 跑在 Docker container 裡，可以用這個 array 在 build container 時執行 `apt-get install` 指令。

---
## 2. agent.py 的結構要求

### 2.1 定義並 export graph

部署 server 需要確切知道哪個 object 代表你的 graph。

- **Compile graph**：script 裡一定要呼叫 `builder.compile()`。
- **命名慣例**：compile 好的 graph 通常指派給叫 `graph` 或 `app` 的變數。
- **可被存取的 object**：變數必須能被存取，`langgraph.json` 才能指向它（例如 `"graphs": {"agent": "./agent.py:graph"}`）。

---
### 2.2 Dependency 管理

`agent.py` 通常會依賴外部 library（LangChain、OpenAI 等）。

- **Requirements 檔**：確認 `agent.py` 用到的所有 package，都列在同一個目錄的 `requirements.txt` 或 `pyproject.toml` 裡。
- **環境變數**：不要把 API key 寫死。
  - 用 `os.getenv()`，並確認 key 已經設定在部署環境裡（本地用 Studio 時放在 `.env`）。

```python
# 1. Load environment variables
load_dotenv()
```

---
### 2.3 Deployment 架構

部署後，`agent.py` 會成為 **3 層架構**的一部分：
1. **API Server**：接收 request。
2. **Worker**：執行 `agent.py` 裡的 Python code。
3. **Postgres Database**：存 state（checkpoint），讓 agent 能跨不同 API 呼叫「記住」對話。

---
### 2.4 Persistence

LangGraph API 自己處理 persistence。

> [!warning]
> 部署到 LangGraph API 時，必須拿掉你自訂的 checkpointer（`compile(checkpointer=...)`）。

- 需要自己的 Postgres / Redis 時怎麼重新 compile，見 [03-deployment-cloud.md](03-deployment-cloud.md)。

---
## 3. LangSmith UI

### 3.1 查看 State

![LangSmith Studio 的 Interact 畫面：Thread 的 Turn 3 依序是 __start__、call_model、summary_messages（summary_notes 有摘要文字，messages 底下 4 筆 Deleted Message），右下角的 checkpoint 面板顯示 summary_notes 與保留下來的 Human / AI messages，並圈出「View state」按鈕](images/langsmith-studio-interact.png)

- 從 `summary_messages` node 底下的 4 筆 Deleted Message，可以確認 pruning 真的有把 message 刪掉（見 [01-message-pruning.md](../05-memory/01-message-pruning.md) <u>Section 4</u> 的「可見性」）。

---
### 3.2 在 Trace 看 model 的輸出

![LangSmith Trace 畫面：左側列出 4 個 agent turn 的耗時與 token / 成本（例如 Turn 3：22.48s、10.4K tokens、$0.0121），Turn 3 底下展開 call_model、check_lengh_summarize、summary_messages 等子步驟；右側是選中的 ChatGoogleGenerativeAI（gemini-2.5-flash）呼叫的 Output，內容是 LangGraph 學習摘要](images/langsmith-trace.png)

- 右上角切到「Trace」分頁，點左側某一步的 model 呼叫，就能在右側 Output 看到 model 的完整輸出，以及每一步的耗時和 token 數。
