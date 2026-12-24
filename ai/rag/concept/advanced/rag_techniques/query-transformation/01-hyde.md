---
title: HyDE（Hypothetical Document Embeddings）
aliases: [HyDE, hypothetical document embeddings, answer-to-answer retrieval]
tags: [rag, query-transformation, hyde, retrieval]
created: 2026-08-17
related:
  - "[[02-sub-query-decomposition]]"
  - "[[03-agentic-routing]]"
---
# HyDE（Hypothetical Document Embeddings）

> [!summary] TL;DR
> - HyDE 把問題從 **question-to-answer 比對** 換成 **answer-to-answer 比對**：先讓 LLM 生成出一段理想答案，embed 這段答案，再拿它去 vector DB 搜尋，取代原始問題。
> - 用途是檢索（找 chunk），不是拿假答案回答使用者。
> - 實測（bge-small，用手寫的假設答案代替 LLM 輸出）：原始 query 把 **MySQL** 的 duplicate key 文件排第一（0.847），正確的 PostgreSQL 文件第二（0.809）；改用假設答案後 PostgreSQL 文件升到第一（0.875）。
> - 代價：檢索前多一次 LLM 呼叫（原筆記估 300–800 ms，未實測）。最大風險：query 需要 LLM 沒學過的私有知識時，假答案是「盲目幻覺」，會把搜尋帶偏。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、fastembed 0.9.0（`BAAI/bge-small-en-v1.5`）。
> - <u>Section 3</u> 的 embedding 對照是實測；假設答案是**手寫的**，模擬 LLM 會產生的內容，所以這個實驗只驗證「answer-like 文字的 embedding 比較接近答案 chunk」這一步。
> - <u>Section 2</u> 的 LangChain code（呼叫 OpenAI）**未實測**（環境沒有 OpenAI key）。
> - 方法出處：Gao et al., 2022, *Precise Zero-Shot Dense Retrieval without Relevance Labels*。

---
## 1. 流程

### 1.1 為什麼需要

使用者的問題通常`短`又`模糊`；document chunk 則是長篇、細節豐富的「答案形狀」文字。兩者在 embedding 空間裡分屬不同區域（question-space ≠ answer-space），直接比對常常不夠準。

---
### 1.2 圖解

兩條路對照，分數是 <u>Section 3</u> 的實測：

```mermaid
flowchart TD
    Q["User query<br>Why does PostgreSQL throw duplicate key errors on insert?"]
    Q -->|"一般做法：直接 embed query"| R1["排名<br>1. mysql 0.847 ❌ 錯的資料庫<br>2. target 0.809"]
    Q -->|"HyDE：先請 LLM 寫一段假設答案"| H["Hypothetical doc<br>PostgreSQL raises a duplicate key value violates<br>unique constraint error when an INSERT … ON CONFLICT …"]
    H -->|"embed 假設答案，拿去搜"| R2["排名<br>1. target 0.875 ✅<br>2. mysql 0.825"]
```

- 左邊：短問題和 MySQL 那段字面最像。
- 右邊：假設答案帶進 `violates unique constraint`、`ON CONFLICT` 這些「答案才會出現的詞」，向量就靠近正確文件。
- 實測的假設答案是手寫的，不是 LLM 產生的（見查證 callout）。

1. **使用者輸入 query**：例如「Why does PostgreSQL throw duplicate key errors on insert?」
2. **LLM 寫一段假 chunk**：用小模型（例如 GPT-4o-mini、Claude Haiku）寫出像技術文件的回答：「PostgreSQL raises a duplicate key value violates unique constraint error when an INSERT statement attempts to insert a record into a column with a UNIQUE constraint or PRIMARY KEY that already holds that value...」
3. **Embed 假 chunk**：embedding model 處理的是這段**生成的文字**，不是原始問題。
4. **Vector DB 檢索**：假答案讀起來像真正的技術文件，它的 embedding 比短 query 更接近真正的 chunk。

> [!note] 和論文版本的差異（引自論文，未實測）
> 原論文會產生**多份**假設文件，把它們的 embedding 和原 query 的 embedding 取平均後再搜尋，降低單一幻覺的影響。原筆記的 code 是只用一份假文件的簡化版。

---
## 2. Code（未實測）

```python
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

hyde_prompt = PromptTemplate.from_template(
    "Write a detailed passage or documentation page that answers this question:\nQuestion: {query}"
)
llm = ChatOpenAI(model="gpt-4o-mini")

def execute_hyde_retrieval(user_query: str, vector_store):
    # Step A：產生假設答案
    hypothetical_doc = (hyde_prompt | llm).invoke({"query": user_query}).content
    # Step B：用假設答案的文字去搜（vector_store 內部會把它 embed）
    return vector_store.similarity_search(query=hypothetical_doc, k=5)
```

原筆記另外建立了 `OpenAIEmbeddings()` 卻沒有用到；embedding 由 `vector_store` 建立時傳入的 embedding model 負責，這裡刪掉。

---
## 3. 實測：query vs 假設答案的 embedding 排名

### 3.1 code

```python
import numpy as np
from fastembed import TextEmbedding

m = TextEmbedding("BAAI/bge-small-en-v1.5")
corpus = {
    "target": "ERROR: duplicate key value violates unique constraint \"users_email_key\". This error occurs when an INSERT or UPDATE would create a row whose value already exists in a column covered by a UNIQUE index or PRIMARY KEY. Use INSERT ... ON CONFLICT to handle it.",
    "sequence": "If a table's serial sequence falls behind the max id, for example after a manual data import, new inserts reuse existing ids. Reset it with SELECT setval(pg_get_serial_sequence('users','id'), MAX(id)) FROM users.",
    "deadlock": "A deadlock occurs when two transactions each hold a lock the other needs. PostgreSQL detects this and aborts one transaction with ERROR: deadlock detected.",
    "vacuum": "VACUUM reclaims storage occupied by dead tuples. Autovacuum runs it automatically based on table activity thresholds.",
    "mysql": "In MySQL, error 1062 Duplicate entry for key PRIMARY is raised when inserting a duplicate value into a primary key column.",
}
query = "Why does PostgreSQL throw duplicate key errors on insert?"
hypo = ("PostgreSQL raises a 'duplicate key value violates unique constraint' error when an INSERT statement "
        "attempts to insert a record into a column with a UNIQUE constraint or PRIMARY KEY that already holds that value. "
        "Common causes include an out-of-sync sequence after bulk imports. You can use INSERT ... ON CONFLICT DO NOTHING.")
names = list(corpus)
D = np.array(list(m.embed(list(corpus.values()))))

def rank(text):
    v = np.array(list(m.embed([text])))[0]
    s = D @ v / (np.linalg.norm(D, axis=1) * np.linalg.norm(v))
    return sorted(zip(names, s.round(3)), key=lambda x: -x[1])

print("query:", rank(query))
print("hyde :", rank(hypo))
```

---
### 3.2 輸出

```text
query: [('mysql', 0.847), ('target', 0.809), ('deadlock', 0.723), ('sequence', 0.715), ('vacuum', 0.478)]
hyde : [('target', 0.875), ('mysql', 0.825), ('sequence', 0.737), ('deadlock', 0.717), ('vacuum', 0.431)]
```

（`np.float32(...)` 外殼已省略。）

- **原始 query**：短問題和 MySQL 那段「duplicate … inserting … primary key」字面最像，把錯的資料庫排第一。
- **HyDE**：假設答案含有 `violates unique constraint`、`UNIQUE`、`PRIMARY KEY`、`ON CONFLICT` 等「答案才會出現的詞」，正確文件升到第一。
- `sequence` 從第 4 升到第 3：因為假設答案提到「out-of-sync sequence」。這正是「LLM 幻想出相關概念，幫忙擴展搜尋詞」的效果；但這段是我手寫進去的，真實 LLM 會不會寫出這句**未實測**。

---
## 4. 什麼時候用

### 4.1 判斷表

| 條件 | 用 HyDE | 跳過 HyDE |
| :-- | :-- | :-- |
| Query 類型 | 短、模糊、或多步驟、缺少 context 的問題 | 精確 keyword、產品 SKU、錯誤代碼（如 `ERR_404_AUTH`） |
| 領域 | 複雜領域（法律、金融、深度工程） | 簡單 FAQ 查找或精確比對 |
| 延遲預算 | 非同步或批次，可以接受多 300–800 ms 的 LLM 呼叫 | 即時 autocomplete 或 sub-second 搜尋 |
| 風險 | LLM 幻想出的**相關概念**能幫忙擴充搜尋詞 | LLM 幻想出的**錯誤事實**會讓 vector search 完全偏題 |

---
### 4.2 限制：私有知識的盲目幻覺

> [!warning] 私有領域會把搜尋帶偏
> 如果 query 需要高度私有的領域知識（內部 API schema、專屬財務模型、機密筆記），而 base LLM 從沒學過，要它寫「假設答案」等於逼它**盲目幻覺**。它會編出假細節，embed 這些假細節可能讓 vector search 完全偏離正確文件。

---
## Self-Test

1. HyDE 把什麼比對換成了什麼比對？為什麼這樣比較準？
2. 假設答案最後會給使用者看嗎？
3. 實測裡原始 query 為什麼把 MySQL 文件排第一？HyDE 怎麼修正它？
4. 原論文和簡化版 code 的差別是什麼？
5. 什麼情況下 HyDE 會讓結果變差？

<details>
<summary>答案</summary>

1. 從 question-to-answer 換成 answer-to-answer。假設答案和真正的 chunk 一樣是「答案形狀」的文字，embedding 落在相近的區域。
2. 不會，它只用來產生檢索向量。
3. 短 query 和 MySQL 那段字面最像（duplicate、inserting、primary key）。假設答案加入了 `violates unique constraint`、`ON CONFLICT` 等答案才會出現的詞，正確的 PostgreSQL 文件得分最高。
4. 論文產生多份假設文件，把 embedding 和原 query 一起平均；簡化版只用一份。
5. 需要私有知識時（LLM 只能盲目幻覺）、以及精確詞彙 / 錯誤代碼查詢（假答案可能稀釋或改寫掉精確詞彙）。

</details>
