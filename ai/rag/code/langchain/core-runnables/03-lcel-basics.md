---
title: LCEL (LangChain Expression Language)
aliases: [LCEL, LangChain Expression Language, pipe operator]
tags: [rag, langchain, lcel]
created: 2026-08-03
related: ["[[04-runnable-sequence]]", "[[05-runnable-parallel]]", "[[06-runnable-each]]", "[[07-runnable-lambda-and-tools]]"]
---

# LCEL (LangChain Expression Language)

LangChain 宣告式的元件串接方式，用 pipe 運算子 `|` 串接多個 `Runnable`。開箱即用支援 streaming、平行處理、async，不用額外寫這些邏輯。

---
## 資料流

```text
[使用者輸入: Dict]
      ↓
   (Prompt)
      ↓
[提示詞物件: PromptValue]
      ↓
   (LLM)
      ↓
[模型回傳訊息: ChatMessage]
      ↓
   (Parser)
      ↓
[最終結果: String/JSON]
```

![LCEL 的資料流：chain = prompt | model | parser，prompt 的輸出是 model 的 input，model 的輸出是 parser 的 input，最後由 parser 產生 output](images/image39.png)

---
## 範例

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

prompt = ChatPromptTemplate.from_template("請幫我寫一首關於 {topic} 的五言絕句。")
model = ChatOpenAI(model="gpt-4o-mini")
output_parser = StrOutputParser()

# 左邊的輸出自動變成右邊的輸入
poem_chain = prompt | model | output_parser

# chain 本身也是 Runnable，一樣用 .invoke()
result = poem_chain.invoke({"topic": "秋天的楓葉"})
print(result)
```

---
## LCEL 提供的元件一覽

`|` 只是最基本的一種組合。整個 Runnable 家族按用途分成五類：

| 類別 | 代表 | 筆記 |
|---|---|---|
| 組合 | `RunnableSequence`、`RunnableParallel`、`RunnableEach` | [04-runnable-sequence.md](04-runnable-sequence.md)、[05-runnable-parallel.md](05-runnable-parallel.md)、[06-runnable-each.md](06-runnable-each.md) |
| 包裝 | `RunnableLambda`、`RunnableGenerator` | [07-runnable-lambda-and-tools.md](07-runnable-lambda-and-tools.md)、[08-runnable-generator.md](08-runnable-generator.md) |
| 資料流 | `RunnablePassthrough`、`RunnablePick` | [09-runnable-passthrough.md](09-runnable-passthrough.md)、[10-runnable-pick.md](10-runnable-pick.md) |
| 分支與容錯 | `RunnableBranch`、`with_fallbacks`、`with_retry` | [11-runnable-branch.md](11-runnable-branch.md)、[../resilience-and-routing/](../resilience-and-routing/) |
| 設定 | `.bind()`、`.with_config()`、`configurable_*` | [12-runnable-binding.md](12-runnable-binding.md)、[13-runnable-configurable.md](13-runnable-configurable.md) |

選用判準與共通陷阱見 [README.md](README.md)。
