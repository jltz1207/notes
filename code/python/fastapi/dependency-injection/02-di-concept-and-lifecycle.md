---
title: Dependency Injection：概念與生命週期
aliases: [Depends, dependency injection, DI lifecycle]
tags: [python, fastapi, dependency-injection]
created: 2026-08-03
related: ["[[04-lifetime-scoped-vs-transient]]"]
---

# Dependency Injection：概念與生命週期

## 什麼時候用 DI

以下三種情況用 `Depends`，不要只用 import：

1. **Request 的生命週期**：object 要在 request **開始時建立**、**結束時關閉**（例如 database 連線）。
2. **執行邏輯**：要在 route 之前先跑 code（例如檢查 JWT token 是否有效）。
3. **測試 / mock**：unit test 時想把真的 email service 換成 mock（FastAPI 可以輕鬆 override dependency）。

---
## Dependency Injection (DI)

C# 用的是 constructor injection pattern 和 IServiceCollection（例如 `services.AddScoped<IMyService, MyService>()`）。

FastAPI 用另一種比較 functional 的做法：

- C#：由集中的 container 把 dependency「推」進 class。
- FastAPI：用 Depends()，由 route function 自己把 dependency「拉」進來。

FastAPI 沒有集中的 container 在全域保存 object instance。Dependency 的「儲存」分成兩個階段：啟動時的解析，和每個 request 的執行。

**1. 啟動時：建立藍圖**

App 啟動時，FastAPI 用 Python 的 `inspect` library 檢查每個 route。

- **尋找**：掃描 function signature 裡的 `Depends()`。
- **建立 graph**：建立 **Directed Acyclic Graph**（DAG，有向無環圖）。Route A 依賴 Service B，Service B 依賴 DB Connection C 時，FastAPI 只解析一次這個階層，存在 `APIRoute` object 的記憶體裡。
- **驗證**：預先編譯驗證邏輯。Dependency 需要 `int` 時，這個要求會寫進 route 的執行計畫。

**2. 執行時：每個 request 的 cache**

對 backend engineer 來說，這是最重要的部分。FastAPI 預設使用 **request-scoped cache**。

- **怎麼運作**：request 進到 `/ask-ai` 時，FastAPI 查看藍圖。三個不同的 sub-dependency 都需要 `get_settings()` 時，`get_settings()` **只會被呼叫一次**。
- **存在哪裡**：結果存在內部的暫時 dictionary，**只在這個 HTTP request 期間**存在。
- **清理**：送出 response 之後，dictionary 被清掉，用 `yield` 的 dependency（例如 DB session）會關閉。

  **對照 C#**：和 ASP.NET Core 的 **scoped service** 一樣。Cache 讓 `get_settings()` 在*同一個 request 裡*像 singleton，但和其他使用者隔離。

（DAG）

![DAG 範例：a 指向 b、c、d、e；b 指向 d；c 指向 d、e；d 指向 e，沒有循環](images/image16.png)

---
## 和 ASP.NET Core 對照

| 概念 | ASP.NET Core | FastAPI |
| :---- | :---- | :---- |
| **儲存策略** | 集中的 IoC container | 每個 route 的 graph + request cache |
| **Lifetime：Scoped** | `AddScoped<T>` | Depends(get_t, use_cache=True) |
| **Lifetime：Transient** | `AddTransient<T>` | Depends(get_t, use_cache=False) |
| **Lifetime：Singleton** | `AddSingleton<T>` | app.state 或全域的 module 變數 |
