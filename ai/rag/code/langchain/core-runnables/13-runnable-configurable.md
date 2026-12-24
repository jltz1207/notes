---
title: 執行期可配置：configurable_fields 與 configurable_alternatives
aliases: [configurable_fields, configurable_alternatives, RunnableConfigurable]
tags: [rag, langchain, runnable, config]
created: 2026-08-31
related: ["[[02-runnable-serializable]]", "[[12-runnable-binding]]"]
---

# 執行期可配置：`configurable_fields` / `configurable_alternatives`

> `.bind()` 是建構時定死；這兩個是「先留一個旋鈕，`invoke()` 時才轉」。

---
## `configurable_fields` — 欄位可調

```python
from langchain_core.runnables import ConfigurableField

tunable = llm.configurable_fields(
    temperature=ConfigurableField(id="temp", name="Temperature")
)

tunable.invoke("...")                                           # 用預設 temperature
tunable.invoke("...", config={"configurable": {"temp": 0.9}})   # 這次改成 0.9
```

`id` 是之後在 `config["configurable"]` 裡用的 key；`name` / `description` 是給 LangServe playground 顯示用的。

---
## `configurable_alternatives` — 整個元件可換

```python
switchable = fast_llm.configurable_alternatives(
    ConfigurableField(id="model"),
    default_key="fast",
    strong=big_llm,          # key 'strong' -> big_llm
)

switchable.invoke("...")                                            # fast_llm
switchable.invoke("...", config={"configurable": {"model": "strong"}})  # big_llm
```

被當成替代品的元件必須是可序列化的（`RunnableSerializable`），因為 LangChain 要存下各個替代元件的建構參數 —— 見 [02-runnable-serializable.md](02-runnable-serializable.md)。

---
## 設定會往下傳

`config` 沿著整條 chain 傳遞，所以在最外層 `invoke` 一次就能調到深處某個元件的旋鈕：

```python
chain = prompt | switchable | StrOutputParser()
chain.invoke({"q": "..."}, config={"configurable": {"model": "strong"}})
```

只要 id 沒撞名，多個可配置元件可以同時出現在一條 chain 裡。

---
## 判準

> 主要為 **LangServe playground** 設計 —— 讓使用者在網頁上直接切模型、拉 temperature。

自己的程式碼裡直接建兩個 chain 通常更清楚：

```python
# ✅ 意圖明確，型別完整，測試好寫
fast_chain = prompt | fast_llm | parser
strong_chain = prompt | big_llm | parser
```

用 `configurable_*` 的代價是：型別退化成 `Any`、多一層間接、debug 時要追 config 從哪來。沒有 playground 需求就別用。

---
## 相關

- 建構時就定死的參數 → [12-runnable-binding.md](12-runnable-binding.md)
