---
title: Keyword-only 與 positional-only 參數
aliases: [keyword-only, positional-only]
tags: [python, arguments]
created: 2026-08-25
related: ["[[args-kwargs]]", "[[unpacking]]"]
---

## keyword-only arguments marker（僅限關鍵字參數分隔符）

`*` 之後的所有參數，呼叫時一律只能用 keyword 傳入，不能用 positional
```python
class RoutedAgentState(BaseGraphFactory):
    def build(
        *,
        router: BaseRouter | None = None,
        resolver: QueryResolver | None = None
    )
```
```python
# ✅ 合法 —— 全部用 keyword
RoutedAgentState.build(router=my_router, resolver=my_resolver)

# ❌ 報錯 —— 試圖 positional 傳入
RoutedAgentState.build(my_router, my_resolver)
# TypeError: build() takes 0 positional arguments but 2 were given
```

---
## Positional-only parameters（僅限位置參數）

`/` 是一個分隔符，標記「在我之前的參數，呼叫時只能用 positional，不能用 keyword」

```python
def f(a, b, /):
    ...

f(1, 2)          # ✅ positional
f(a=1, b=2)      # ❌ TypeError: f() got some positional-only arguments passed as keyword arguments
```