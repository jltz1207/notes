# Resilience & Dynamic Routing

# Resilience & Dynamic Routing

## Background

雲端 API 隨時可能因為各種原因（如 `429 Too Many Requests`、`503 Service Unavailable` 或信用卡突然卡刷不過）而瞬間斷線。 

為了確保系統的**高可用性（High Availability）**，LangChain 在 LCEL 中提供了一個非常優雅的內建武器：`.with_fallbacks()`。 

\- \- \- \- \-

# with\_fallbacks

## Fallback原理

在傳統開發中，要做到「A 模型壞了換 B 模型」，你必須寫一堆髒髒的 `try-except` 巢狀判斷。而在 LCEL 的世界裡，**任何一個 Runnable 物件（包括 Model、Prompt、甚至整條 Chain）都可以透過 `.with_fallbacks()` 綁定一組「備胎清單」**。

當主要的 Runnable 丟出異常（Exception）時，LangChain 的核心引擎會自動在幕後攔截這個錯誤，並立刻將一模一樣的輸入（Input）無縫轉發給備胎清單中的下一個模型，使用者端完全不會察覺到系統曾經崩潰過。

\- \- \- \- \-

## Code實演

假設我們在生產環境中的主力大腦是 **GPT-4o**（昂貴、聰明、但有頻率限制），而我們在公司機房內網部署了一台 **Ollama (Llama 3\)** 作為完全免費、無限次數的備用基地。 

![][image62]

\- \- \- \- \-

## 控制Exception

- with properties (feature)

在預設情況下，`.with_fallbacks()` 只要遇到「任何錯誤」都會觸發切換（例如：Prompt 參數帶錯這種程式碼錯誤也會觸發）。但在生產環境中，**我們只想在遇到網路崩潰或 Rate-Limiting 時才換模型**。

你可以透過 `exceptions_to_handle` 參數，指定只有遇到哪些特定異常時，才啟動備用發電機：

![][image63]

\- \- \- \- \-

## 對Retriever進行with\_fallbacks

- fallbacks \-\> 用了local 的file searcher

![][image64]

\- \- \- \- \-

## 對Chain進行 with\_fallbacks

- 任何 Chain内出現的error，也會觸chain的fallbacks  
- 最外層的try catch

![][image65]

## 

## ---

## 為什麼有時候我們不只單做 Retriever 的 Fallback，還要保留「全鏈 Fallback」 

**A) 局部 Fallback 只能解決「該零件本身」的故障，但無法防禦「跨零件的連鎖效應」或「全面性的毀滅災難」**

| 雖然 Retriever 活下來了，但卻會引發下一個連鎖災難： Token 暴增與費用失控： 本地 BM25 這種傳統檢索器，因為沒有向量語意理解，為了確保撈到答案，它通常必須撈出體積更大、雜訊更多的文本。 撐爆後方 LLM： 當這些未經精煉的巨大文本傳給主鏈後方的 `primary_model`（如 GPT-4o）時，可能會瞬間觸發 LLM 的 Context Window 限制，或者直接因為 Token 數量太大而觸發雲端 AI 的 Rate Limit (429 錯誤)。 |
| :---- |

\- \- \- \- \-

**B) 防禦人為改動Code導致的 Bug (run time error)**

局部 Fallback（不論是 Retriever 還是 Model 的 Fallback）都有一個前提：它們只會攔截特定組件拋出的連線或硬體錯誤（如 Timeout, ConnectionError）。

| 但如果今天遇到的炸開原因，是人為改動程式碼導致的邏輯 Bug 呢？ 例如： 同事在更新程式碼時，不小心把 Prompt 裡面的變數名稱從 `{context}` 拼錯成了 `{ctx}`。 或者自訂的 `format_docs` 函數在處理某個特殊字元時，突然噴出 `AttributeError`。 這個時候： Retriever 運作完全正常，順利撈出資料（不會觸發 Retriever Fallback）。 資料流傳到 Prompt 組裝站，因為變數拼錯，Python 當場噴出 `KeyError` 炸開！ 由於資料根本還沒傳到 LLM，所以 Model Fallback 也不會醒過來。  |
| :---- |

[image62]: ../images/image62.png
[image63]: ../images/image63.png
[image64]: ../images/image64.png
[image65]: ../images/image65.png
