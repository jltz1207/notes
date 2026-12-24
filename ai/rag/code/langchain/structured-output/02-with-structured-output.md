---
title: with_structured_output
aliases: [with_structured_output, structured output]
tags: [rag, langchain, structured-output]
created: 2026-08-03
related: ["[[01-output-parsers]]"]
---

# with\_structured\_output

## 傳統 JsonOutputParser / PydanticOutputParser的痛點

- 靠 Prompt 威脅利誘：在 Prompt 裡塞入一段密密麻麻的 JSON Schema 指令  
  （get\_format\_instructions()），求大模型一定要遵守。

- 大模型偶爾會多吐了 \`\`\`\`json的標記，或者少吐了一個大括號}\`，導致程式碼在解析階段噴出 Exception Error

- it is a Runnable

---
## Code

```python
from langchain_core.pydantic_v1 import BaseModel, Field

class TaskClassifier(BaseModel):
    category: str = Field(description="任務類別，必須是 'DB', 'Frontend', 'DevOps' 其中之一")
    priority: int = Field(description="優先級，1-5 分，5 分最緊急")
```

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

# 1. 正常的 Prompt，完全不需要理會任何 JSON 格式指令！
prompt = ChatPromptTemplate.from_template("請分析以下任務並分類。任務：{task}")

# 2. 初始化大模型
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# 3. 核心魔法：直接讓 llm 擁有結構化輸出能力
# 這會回傳一個全新的 Runnable 物件，它已經跟 Pydantic 結構深度綁定了
structured_llm = llm.with_structured_output(TaskClassifier)

# 4. 組裝新版鏈（簡潔優雅）
new_chain = prompt | structured_llm

# 5. 執行：回傳直接就是 TaskClassifier 的 Pydantic 物件！
result = new_chain.invoke({"task": "HRMIS2 系統的 MSSQL 資料庫連線超時，需要優化索引。"})

print(type(result))       # 輸出: <class '__main__.TaskClassifier'>
print(result.category)    # 輸出: DB
print(result.priority)    # 輸出: 5 (因為資料庫超時很嚴重)
```
