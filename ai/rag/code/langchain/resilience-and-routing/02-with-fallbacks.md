---
title: with_fallbacks
aliases: [with_fallbacks, fallback, model fallback]
tags: [rag, langchain, resilience]
created: 2026-08-03
related: ["[[12-runnable-binding]]", "[[11-runnable-branch]]", "[[03-circuit-breaker]]"]
---

# Resilience & Dynamic Routing

---
# Resilience & Dynamic Routing

## Background

雲端 API 隨時可能因為各種原因（如 `429 Too Many Requests`、`503 Service Unavailable` 或信用卡突然卡刷不過）而瞬間斷線。 

為了確保系統的**高可用性（High Availability）**，LangChain 在 LCEL 中提供了一個非常優雅的內建武器：`.with_fallbacks()`。 

---
# with\_fallbacks

## Fallback原理

在傳統開發中，要做到「A 模型壞了換 B 模型」，你必須寫一堆髒髒的 `try-except` 巢狀判斷。而在 LCEL 的世界裡，**任何一個 Runnable 物件（包括 Model、Prompt、甚至整條 Chain）都可以透過 `.with_fallbacks()` 綁定一組「備胎清單」**。

當主要的 Runnable 丟出異常（Exception）時，LangChain 的核心引擎會自動在幕後攔截這個錯誤，並立刻將一模一樣的輸入（Input）無縫轉發給備胎清單中的下一個模型，使用者端完全不會察覺到系統曾經崩潰過。

---
## Code實演

假設我們在生產環境中的主力大腦是 **GPT-4o**（昂貴、聰明、但有頻率限制），而我們在公司機房內網部署了一台 **Ollama (Llama 3\)** 作為完全免費、無限次數的備用基地。 

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from langchain_community.chat_models import ChatOllama

# 1. 定義主力模型（主發電機）
primary_model = ChatOpenAI(
    model="gpt-4o",
    max_retries=1,   # 降低內部重試次數，好讓錯誤能快點觸發 Fallback
    timeout=5.0      # 超過 5 秒沒回應就視為當機
)

# 2. 定義備援模型（本地備用發電機）
fallback_model = ChatOllama(
    model="llama3",
    base_url="http://localhost:11434"  # 指向你的本地 Ollama 實例
)

# 3. 核心魔法：將備援機制綁定到主力模型上
# .with_fallbacks() 接收一個 Runnable 列表作為備胎
resilient_model = primary_model.with_fallbacks([fallback_model])

# 4. 組裝標準 LCEL 管線
prompt = ChatPromptTemplate.from_template("請簡短解釋什麼是 {concept}")
chain = prompt | resilient_model | StrOutputParser()

# 5. 測試執行
# 如果你的 OpenAI API 正常，它會由 GPT-4o 回答。
# 如果你拔掉網路線、或者刻意觸發 API 錯誤，這條鏈依然能成功吐出答案（由 Ollama 接手）！
try:
    result = chain.invoke({"concept": "LCEL"})
    print(result)
except Exception as e:
    print(f"如果連備胎都壞了，才會走到這裡：{e}")
```

---
## 控制Exception

- with properties (feature)

在預設情況下，`.with_fallbacks()` 只要遇到「任何錯誤」都會觸發切換（例如：Prompt 參數帶錯這種程式碼錯誤也會觸發）。但在生產環境中，**我們只想在遇到網路崩潰或 Rate-Limiting 時才換模型**。

你可以透過 `exceptions_to_handle` 參數，指定只有遇到哪些特定異常時，才啟動備用發電機：

```python
import openai
from langchain_core.runnables import RunnableParallel

# 精準捕捉：只有遇到 OpenAI 的 RateLimitError (429) 或 APITimeoutError 才會觸發備援
resilient_model_precise = primary_model.with_fallbacks(
    fallbacks=[fallback_model],
    exceptions_to_handle=(
        openai.RateLimitError,
        openai.APITimeoutError
    )
)
```

---
## 對Retriever進行with\_fallbacks

- fallbacks \-\> 用了local 的file searcher

```python
from langchain_community.retrievers import BM25Retriever
from langchain_core.runnables import RunnablePassthrough

# 1. 主力向量檢索器（可能因為網路或雲端服務僑間而失敗）
primary_retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

# 2. 備援本地檢索器（完全離線、在自己記憶體跑，絕對不會斷線）
# 假設用本地的歷史文件先建立一個簡單的 BM25 搜尋器
fallback_retriever = BM25Retriever.from_texts(["LangChain 核心元件包含 Runnable...", "LangGraph 是基於狀態的圖架構..."])

# 3. 幫 Retriever 買保險！
# 如果向量資料庫死機或連不上，立刻無縫切換到本地的全文本搜尋
resilient_retriever = primary_retriever.with_fallbacks([fallback_retriever])

# 4. 完美融入主鏈
main_rag_chain = {
    "context": resilient_retriever | format_docs,  # 這裡的檢索器自己會自癒！
    "question": RunnablePassthrough()
} | prompt | primary_model
```

---
## 對Chain進行 with\_fallbacks

- 任何 Chain內出現的error，也會觸chain的fallbacks  
- 最外層的try catch

```python
# 主鏈：需要去資料庫撈 Context
main_rag_chain = {
    "context": retriever | format_docs,
    "question": RunnablePassthrough()
} | prompt | primary_model

# 備援鏈：如果資料庫死了，至少讓 AI 純靠內建知識盲答，而不讓網頁噴出 500 錯誤
backup_chain = {
    "context": lambda x: "（系統目前無法取得參考資料，請盲答）",
    "question": RunnablePassthrough()
} | prompt | fallback_model

# 幫整條生產流水線買保險！
ultimate_safe_chain = main_rag_chain.with_fallbacks([backup_chain])
```


---
## 為什麼有時候我們不只單做 Retriever 的 Fallback，還要保留「全鏈 Fallback」 

**A) 局部 Fallback 只能解決「該零件本身」的故障，但無法防禦「跨零件的連鎖效應」或「全面性的毀滅災難」**

| 雖然 Retriever 活下來了，但卻會引發下一個連鎖災難： Token 暴增與費用失控： 本地 BM25 這種傳統檢索器，因為沒有向量語意理解，為了確保撈到答案，它通常必須撈出體積更大、雜訊更多的文本。 撐爆後方 LLM： 當這些未經精煉的巨大文本傳給主鏈後方的 `primary_model`（如 GPT-4o）時，可能會瞬間觸發 LLM 的 Context Window 限制，或者直接因為 Token 數量太大而觸發雲端 AI 的 Rate Limit (429 錯誤)。 |
| :---- |

\- \- \- \- \-

**B) 防禦人為改動Code導致的 Bug (run time error)**

局部 Fallback（不論是 Retriever 還是 Model 的 Fallback）都有一個前提：它們只會攔截特定組件拋出的連線或硬體錯誤（如 Timeout, ConnectionError）。

| 但如果今天遇到的炸開原因，是人為改動程式碼導致的邏輯 Bug 呢？ 例如： 同事在更新程式碼時，不小心把 Prompt 裡面的變數名稱從 `{context}` 拼錯成了 `{ctx}`。 或者自訂的 `format_docs` 函數在處理某個特殊字元時，突然噴出 `AttributeError`。 這個時候： Retriever 運作完全正常，順利撈出資料（不會觸發 Retriever Fallback）。 資料流傳到 Prompt 組裝站，因為變數拼錯，Python 當場噴出 `KeyError` 炸開！ 由於資料根本還沒傳到 LLM，所以 Model Fallback 也不會醒過來。  |
| :---- |

