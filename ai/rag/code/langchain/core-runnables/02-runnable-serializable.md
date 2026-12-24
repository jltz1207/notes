---
title: RunnableSerializable
aliases: [RunnableSerializable, lc_serializable]
tags: [rag, langchain, runnable, pydantic]
created: 2026-08-31
related: ["[[13-runnable-configurable]]", "[[01-runnable-basics]]"]
---

# RunnableSerializable

> `Runnable` + Pydantic `BaseModel` + 可存成 JSON 再重建。LangChain 核心元件幾乎都是它的子類。

---
## 繼承鏈

```text
pydantic.BaseModel
   └─ Serializable                    # to_json / lc_id / lc_secrets
        └─ RunnableSerializable ──── Runnable[In, Out]   # invoke / | / batch
             ├─ BaseRetriever         [str, list[Document]]
             ├─ BaseChatModel         [LanguageModelInput, BaseMessage]
             ├─ BasePromptTemplate    [dict, PromptValue]
             └─ RunnableSequence / RunnableParallel / ...
```

---
## 關鍵事實：它是 Pydantic `BaseModel`

這比「可序列化」影響更大 —— 繼承它等於接受整套 Pydantic 的規矩：

| 影響 | 後果 |
|---|---|
| 欄位宣告 | 用 class-level annotation，不是 `self.x = x` |
| `__init__` | 由 Pydantic 接管，**只吃 keyword arguments** |
| 型別驗證 | 建構時自動驗證，型別不符直接拋 `ValidationError` |
| Mutation | 預設受 Pydantic config 管制 |
| 任意物件當欄位 | 需 `model_config = ConfigDict(arbitrary_types_allowed=True)` |

---
## 序列化 API

| 成員 | 型別 | 作用 |
|---|---|---|
| `is_lc_serializable()` | classmethod → `bool` | **預設 `False`**，必須自己覆寫成 `True` |
| `get_lc_namespace()` | classmethod → `list[str]` | 模組路徑，反序列化靠它找回類別 |
| `lc_secrets` | property → `dict[str, str]` | 欄位名 → 環境變數名，避免明文寫入 JSON |
| `lc_attributes` | property → `dict` | 額外要一起存的衍生屬性 |
| `lc_id()` | classmethod → `list[str]` | namespace + class name，即 JSON 裡的 `id` |

---
### 完整例子

```python
from typing import Optional
from langchain_core.runnables import RunnableSerializable, RunnableConfig


class Prefixer(RunnableSerializable[str, str]):
    prefix: str                          # Pydantic 欄位（class-level）
    api_key: Optional[str] = None

    @classmethod
    def is_lc_serializable(cls) -> bool:
        return True                      # 預設 False，不開就存不了

    @classmethod
    def get_lc_namespace(cls) -> list[str]:
        return ["myapp", "runnables"]

    @property
    def lc_secrets(self) -> dict[str, str]:
        return {"api_key": "MYAPP_API_KEY"}

    def invoke(self, input: str, config: Optional[RunnableConfig] = None) -> str:
        return f"{self.prefix}{input}"


p = Prefixer(prefix=">> ", api_key="sk-real")   # 只能 keyword，不能 Prefixer(">> ")
p.invoke("hello")        # '>> hello'
p.batch(["a", "b"])      # ['>> a', '>> b']
(p | p).invoke("x")      # '>> >> x'
```

---
### 序列化 / 反序列化

```python
from langchain_core.load import dumpd, load

blob = dumpd(p)
# {'lc': 1,
#  'type': 'constructor',
#  'id': ['myapp', 'runnables', 'Prefixer'],        ← get_lc_namespace() + class name
#  'kwargs': {'prefix': '>> ',
#             'api_key': {'lc': 1, 'type': 'secret',
#                         'id': ['MYAPP_API_KEY']}}}  ← 明文被換掉

restored = load(blob, secrets_map={"MYAPP_API_KEY": "sk-real"})
```

三個要點：

1. **存的是建構參數 `kwargs`，不是執行狀態** —— 重建的是一個全新、乾淨的物件
2. **`id` 必須在 import path 上找得到** —— class 搬家 / 改名 → 舊的 JSON 反序列化失敗
3. **secret 只存佔位符** —— `load()` 時靠 `secrets_map` 或環境變數填回

---
## 誰在用序列化

| 使用者 | 用途 |
|---|---|
| LangSmith | 在 UI 上畫出 chain 結構圖 |
| LangServe | playground 自動生成、`/input_schema` endpoint |
| `configurable_alternatives` | 存下各個替代元件的建構參數（見 [13-runnable-configurable.md](13-runnable-configurable.md)） |

> 這三者之外，序列化在自己的程式碼裡幾乎用不到。

---
## 該不該繼承？

| | 繼承 `RunnableSerializable` | 純 class + `RunnableLambda` |
|---|---|---|
| Runnable 方法 | ✅ | ✅（lift 後） |
| `to_json()` / `load()` | ✅ | ❌ |
| Pydantic 限制 | 有 | 無 |
| unit test | 要 mock LangChain 物件 | 純 Python |
| 樣板碼 | 4 個 method / property | 0 |

```python
# 不繼承的等價寫法
class Prefixer:
    def __init__(self, prefix: str):
        self.prefix = prefix

    def run(self, text: str) -> str:
        return f"{self.prefix}{text}"

r = RunnableLambda(Prefixer(">> ").run).with_config(run_name="prefix")
r.invoke("hello")     # '>> hello'，一樣有 batch / | / tracing
```

**判準：需不需要把這個物件存成 JSON 再重建？** LangServe playground 需要；自己的 `RerankedRetriever` 不需要 → 別繼承，付了 Pydantic 的代價卻買不到東西。

---
## 別拿它當回傳型別標註

```python
# ❌ 承諾了序列化契約（沒人會用），又丟失 OUT 型別
def create_grade_chain(llm) -> RunnableSerializable: ...

# ✅ 只承諾呼叫端真正用到的介面
def create_grade_chain(llm) -> Runnable[dict, GradeSource]: ...
```

`prompt | llm` 產出的 `RunnableSequence` **確實**是 `RunnableSerializable`，所以第一種寫法不算錯 —— 但過寬的標註會綁死實作。見 [01-runnable-basics.md](01-runnable-basics.md)。
