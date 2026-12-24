---
title: 什麼時候用 singleton
aliases: [when to use singleton]
tags: [python, fastapi, singleton]
created: 2026-08-03
related: ["[[01-static-vs-singleton]]"]
---

# 什麼時候用 singleton

**適合用 singleton：**

* 包裝的是昂貴的外部資源：database connection pool、HTTP client session、Chroma client、Redis 連線。
* 建立時要花明顯的時間或記憶體。每個 request 都新建一個，會用完連線上限，或浪費資源重複連線。
* 文件寫明可以安全地並行共用（thread-safe）。這是前提：有了它，共用才安全，不會變成 race condition 的來源。

**避免用 singleton：**

* Class 放的是業務邏輯，不是稀少的資源。例如 `CollectionManager` 只是在共用 client 上面做命名 / 查詢 / 刪除，本身不是連線。
* 會讓測試變難：要換成 mock，就得處理跨測試保留的全域 state。`client.py` 需要 `reset_client_cache()` 才能繞過這個問題，本身就是 singleton 造成麻煩的跡象。
* 會隱藏應該明確寫出的 dependency。`CollectionManager(client=...)` 這樣的 constructor 參數，看 signature 就知道需要什麼；隱藏的全域查詢看不出來。
* 可能同時需要多個設定不同的 instance：不同環境用不同 backend、每個測試各自 override、multi-region。Singleton 一開始就排除這種可能，之後要拆掉，會比一開始就 inject dependency 的 refactor 更大。
