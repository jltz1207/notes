---
title: Agentic Routing（用 LLM 決定 RAG 策略）
aliases: [agentic routing, semantic router, intent classification, query routing]
tags: [rag, routing, orchestration, llm]
created: 2026-08-17
related:
  - "[[01-rule-based-routing]]"
  - "[[02-semantic-routing]]"
  - "[[03-when-to-use]]"
---
# Agentic Routing

> [!summary] TL;DR
> - 在 runtime 用 LLM 判斷這個 query 該走哪種 RAG 策略（`DIRECT_LLM` / `SPARSE_ONLY` / `HYBRID_SEARCH` / `FULL_PIPELINE`），又叫 semantic router、intent classification。
> - 優點是彈性與 context 感知；代價是每個 request 在檢索前多一次 LLM 呼叫（原筆記估 100–500 ms+，未實測）、多花 token、輸出不確定。
> - 四個做法：**用小模型**、**強制 structured output**、**prompt 只講分類規則**、**先跑 deterministic 規則、沒命中才問 LLM**。
> - 在 [cascade](00-cascade-routing.md) 裡是最後一層：前面先跑 [rule-based](01-rule-based-routing.md)（實測約 0.85 µs）和 [semantic routing](02-semantic-routing.md)（實測約 3.2 ms），兩層都沒把握的 query 才進 LLM router。
> - 實測：Pydantic `Literal` 會擋掉 `"hybrid"` 這種不在清單裡的輸出。
> - 實測陷阱：「少於 2 個詞 → DIRECT_LLM」這條規則用 `split()` 數詞，**中文問句「如何重設密碼？」會被當成問候語**直接繞過檢索。修正版（問候語 allowlist）見 [01-rule-based-routing.md](01-rule-based-routing.md) <u>Section 2.2</u>。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、pydantic 2.x（隨 langchain-core 1.6.11 安裝）。
> - <u>Section 4</u> 的規則層和 <u>Section 2</u> 的 schema 是實測；LLM router 本身**未實測**。
> - <u>Section 4</u> 的 regex 是本篇補上的範例，原筆記只寫「matches exact ID pattern」。

---
## 1. 取捨

### 1.1 這個設定在決定什麼

不是每個 query 都需要同一條 pipeline。對一句問候語跑完整的 hybrid search + rerank 只是浪費延遲；對錯誤代碼只跑 dense search 又會漏抓。Router 決定每個 request 走哪條路。和 [contextual-retrieval/03](../contextual-retrieval/03-when-to-use.md) <u>Section 4</u> 用固定規則 gating 相比，agentic routing 把一部分判斷交給 LLM。三種 router（規則 / semantic / LLM）的延遲與錯誤型態對照見 [01-rule-based-routing.md](01-rule-based-routing.md) <u>Section 1.1</u>。

| 優點 | 缺點 |
| :-- | :-- |
| **彈性高**：能處理死板的 regex / 規則接不住的模糊自然語言 | **多一段延遲**：檢索開始前多一次 LLM 呼叫（100–500 ms+） |
| **context 感知**：可以參考對話歷史判斷到底需不需要檢索 | **成本**：每個 request 都消耗 token，連簡單的也是 |
| **好調整**：改 prompt 就能新增路由規則，不必寫新 code | **不確定性**：可能選錯路，或輸出格式不合法 |

---
## 2. 做法

### 2.1 用輕量快速的模型

**不要**用主力的高能力模型做路由。改用小而快、只負責分類的模型（例如 Claude Haiku、GPT-4o-mini，或本地的小模型如 Llama-3-8B、Qwen-2.5-7B）。

---
### 2.2 強制 structured output

要求 router 回傳嚴格的 JSON / schema（Pydantic、function / tool calling），避免 parse 錯誤：

```python
from typing import Literal
from pydantic import BaseModel

class RAGStrategyDecision(BaseModel):
    strategy: Literal["DIRECT_LLM", "SPARSE_ONLY", "HYBRID_SEARCH", "FULL_PIPELINE"]
    reasoning: str
```

實測 schema 會擋掉不合法的值：

```python
RAGStrategyDecision.model_validate_json('{"strategy": "HYBRID_SEARCH", "reasoning": "concept query"}')
RAGStrategyDecision.model_validate_json('{"strategy": "hybrid", "reasoning": "x"}')
```

```text
strategy='HYBRID_SEARCH' reasoning='concept query'
ValidationError: Input should be 'DIRECT_LLM', 'SPARSE_ONLY', 'HYBRID_SEARCH' or 'FULL_PIPELINE'
```

驗證失敗時要有 fallback（例如預設走 `HYBRID_SEARCH`），不能讓整個 request 失敗（**推論**）。

---
### 2.3 Prompt 只講分類規則

> You are a query router. Categorize the user's input into one of these strategies:
> - `DIRECT_LLM`: Greetings, meta-questions, or general knowledge requiring no internal docs.
> - `SPARSE_ONLY`: Exact IDs, error codes, specific source file names, or precise key-value lookups.
> - `HYBRID_SEARCH`: General semantic queries asking for explanations or concept searches.
> - `FULL_PIPELINE`: Complex, multi-part analytical queries where top-tier precision is required.

---
## 3. 先規則、後 LLM

### 3.1 判斷流程

不要把**每個** query 都送進 router LLM。先跑 deterministic、零延遲的檢查：

邊上的例子是 <u>Section 4</u> 的實測結果：

```mermaid
flowchart TD
    Q["User query"] --> R1{"1. Regex（~0 ms）<br>符合精確 ID 格式？"}
    R1 -->|"是：JIRA-4802 status?<br>what does ERR_404_AUTH mean<br>Error 0x80070005 on install"| SP["SPARSE_ONLY"]
    R1 -->|"否"| R2{"split() 後少於 2 個詞？"}
    R2 -->|"是：hi、你好<br>⚠️ 如何重設密碼？也被分到這裡"| DL["DIRECT_LLM<br>不檢索"]
    R2 -->|"否：how do I reset my credentials?"| LLM["2. LLM router（~100 ms，未實測）<br>判斷策略並分派"]
```

- 只有規則沒命中的 query 才付 LLM router 的延遲和 token。
- ⚠️ 那一條是 bug：中文問句沒有空白，被當成問候語，見 <u>Section 4.2</u>。
- 規則和 LLM 之間還可以再插一層 semantic router（約 3.2 ms），把「意思明確但用詞不同」的 query 先接走；三層串起來的實測見 [02-semantic-routing.md](02-semantic-routing.md) <u>Section 6</u>。

---
## 4. 實測：規則層

### 4.1 code

```python
import re

ID_PATTERN = re.compile(r"\b(?:[A-Z]{2,}[-_]\d+|ERR_\w+|0x[0-9A-Fa-f]{4,}|SKU-\d+)\b")

def rule_route(query: str) -> str | None:
    if ID_PATTERN.search(query):
        return "SPARSE_ONLY"
    if len(query.split()) < 2:
        return "DIRECT_LLM"
    return None   # 交給 LLM router

for q in ["hi", "JIRA-4802 status?", "what does ERR_404_AUTH mean", "Error 0x80070005 on install",
          "how do I reset my credentials?", "你好", "如何重設密碼？"]:
    print(f"{q!r:34} -> {rule_route(q) or 'LLM router'}")
```

---
### 4.2 輸出

```text
'hi'                               -> DIRECT_LLM
'JIRA-4802 status?'                -> SPARSE_ONLY
'what does ERR_404_AUTH mean'      -> SPARSE_ONLY
'Error 0x80070005 on install'      -> SPARSE_ONLY
'how do I reset my credentials?'   -> LLM router
'你好'                               -> DIRECT_LLM
'如何重設密碼？'                          -> DIRECT_LLM
```

> [!warning] 「詞數」規則在中文會誤判
> 「如何重設密碼？」是需要查文件的真問題，但中文沒有空白，`split()` 只得到 1 個詞，被規則直接送去 `DIRECT_LLM`，**完全跳過檢索**，而且沒有任何錯誤訊息。要用字元數、或先做語言偵測再決定怎麼數（見 [chunking/01-cjk-basics.md](../chunking/01-cjk-basics.md) <u>Section 4</u>）。更簡單的修法是不數詞，改用問候語 allowlist，實測見 [01-rule-based-routing.md](01-rule-based-routing.md) <u>Section 3.3</u>。

---
## Self-Test

1. Agentic routing 的三個主要缺點是什麼？
2. 為什麼 router 要強制 structured output？Pydantic `Literal` 能擋掉什麼？
3. 「先規則、後 LLM」省下的是什麼？
4. 「少於 2 個詞就走 DIRECT_LLM」這條規則對中文有什麼問題？

<details>
<summary>答案</summary>

1. 檢索前多一次 LLM 延遲；每個 request 都花 token；輸出不確定（選錯路、格式不合法）。
2. 避免 parse 錯誤、保證輸出是有限的幾個策略之一。`Literal` 會讓 `"hybrid"` 這種不在清單裡的值丟 `ValidationError`。
3. 符合規則的 query（ID、空字串、問候）不必等 LLM，省下那次呼叫的延遲和 token。
4. 中文沒有空白，`split()` 把整句當成 1 個詞，真正的問題會被當成問候語、跳過檢索。

</details>
