# Overview

| Feature | ASP.NET Core (.NET) | FastAPI (Python) | Why it matters for AI |
| :---- | :---- | :---- | :---- |
| **Startup / Entry** | Program.cs / Startup.cs | main.py (instantiating FastAPI()) | Where you initialize your Vector DB and LLM clients. |
| **Middleware** | app.UseMiddleware\<T\>() | @app.middleware("http") | Used for logging AI costs, latency, or API keys. |
| **Input Validation** | Data Annotations (e.g., \[Required\]) | **Pydantic Fields** (e.g., Field(...)) | Ensures the AI doesn't send "None" to a required database field. |
| **Background Tasks** | IHostedService / Hangfire | BackgroundTasks (built-in) | Essential for long-running AI generations (don't make the user wait). |
| **Global Exceptions** | UseExceptionHandler | @app.exception\_handler(Exc) | Catching "LLM Rate Limit" errors and returning clean JSON. |
| **Configuration** | appsettings.json / IOptions\<T\> | pydantic-settings / .env files | Managing sensitive OpenAI/Azure API Keys securely. |
| **Environments** | ASPNETCORE\_ENVIRONMENT | APP\_CONFIG\_MODE (Manual via .env) | Switching between "Local Llama" (Dev) and "GPT-4" (Prod). |
| **Documentation** | Swashbuckle / NSwag | **Auto-generated Swagger** (/docs) | Testing your AI endpoints instantly without a frontend. |
