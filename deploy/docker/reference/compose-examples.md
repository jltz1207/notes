# YAML / Compose Examples

## 1\. langchain-academy

- image: redis: 6 (pulled from official redis, 6是指version 6\)  
- test: redis-cli ping (Redis 官方內建的CLI及指令)  
- ports:  \- "6379:6379" (左邊是Host, 右邊是Container)

![][image133]

---

## 2\. Postgres Example

- 在容器開機的那一瞬間，由 Docker 引擎直接灌入容器的 RAM（記憶體）中 

| PostgreSQL 軟件設定 PostgreSQL 官方的原始碼 （不局限于Docker) ![][image134] 【 強制修改 / 覆蓋」密碼 】 此時，PostgreSQL 內部的核心程式（PID 1）一開機，就會去讀取自己作業系統記憶體裡的 `POSTGRES_PASSWORD`。發現值是 `SecretPassword123`，它就會在內部自動執行 `ALTER USER jason WITH PASSWORD 'SecretPassword123';`。這一切都是在 RAM 裡面發生。   |
| :---- |

| To inspect ![][image135]   ![][image136] |
| :---- |

\- docker image (ex. postgres:16-alpine) [https://hub.docker.com/\_/postgres](https://hub.docker.com/_/postgres)

![][image137]

| Fix security problem ![][image138] 當我們執行 `docker compose up` 時，Docker Compose 引擎天生就內建了讀取 `.env` 檔案的超能力。它不需要像 Python 一樣還得特地去寫 `import os` 或呼叫 `load_dotenv()`。  |
| :---- |

---

[image133]: ../images/image133.png
[image134]: ../images/image134.png
[image135]: ../images/image135.png
[image136]: ../images/image136.png
[image137]: ../images/image137.png
[image138]: ../images/image138.png
