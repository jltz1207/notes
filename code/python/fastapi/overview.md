---
title: FastAPI 總覽
aliases: [FastAPI overview, ASP.NET Core vs FastAPI]
tags: [python, fastapi]
created: 2026-08-03
related: ["[[01-uvicorn-and-asgi]]", "[[API]]"]
---

# Overview

| 項目 | ASP.NET Core（.NET） | FastAPI（Python） | 對 AI 應用為什麼重要 |
| :---- | :---- | :---- | :---- |
| **啟動 / 進入點** | Program.cs / Startup.cs | main.py（建立 FastAPI()） | 在這裡初始化 vector DB 和 LLM client |
| **Middleware** | `app.UseMiddleware<T>()` | @app.middleware("http") | 記錄 AI 成本、latency 或 API key |
| **輸入驗證** | Data Annotations（例如 [Required]） | **Pydantic Fields**（例如 Field(...)） | 確保 AI 不會把 "None" 送進 database 的必填欄位 |
| **背景工作** | IHostedService / Hangfire | BackgroundTasks（內建） | 長時間的 AI 生成一定要用（不要讓使用者等） |
| **全域 exception** | UseExceptionHandler | @app.exception_handler(Exc) | 接住 "LLM Rate Limit" 錯誤，回傳乾淨的 JSON |
| **設定** | appsettings.json / `IOptions<T>` | pydantic-settings / .env 檔 | 安全管理 OpenAI / Azure API key |
| **環境** | ASPNETCORE_ENVIRONMENT | APP_CONFIG_MODE（自己用 .env 設定） | 在 "Local Llama"（Dev）和 "GPT-4"（Prod）之間切換 |
| **文件** | Swashbuckle / NSwag | **自動產生的 Swagger**（/docs） | 不用 frontend 就能立刻測試 AI endpoint |
