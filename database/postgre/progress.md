# database/postgre — Progress

## 架構決策（2026-11-06）

- 原本的子資料夾 `async/`、`drivers-and-cli/` 和根目錄的零散檔案，改成單層的編號路徑 `01`–`05`。
- `async/async-connection-pools.md` 和 `concept/01-connections-and-sessions/03-connection-pooling.md` 主題重疊，所以搬到 concept 系列，成為 `06-async-engine-and-pool.md`。
- 原本 `troubleshooting.md` 裡的 pgAdmin 快捷鍵併入 `02-psql-and-pgadmin.md`。stale connection bug 經過通用化，獨立成 `05`。
- `images/`（image21–31.png）沒有被任何 note 引用，內容都是現有文字的截圖，已用 `git rm` 刪除。
- 每篇的結構：frontmatter → TL;DR → 編號章節（不加 Self-Test）。
- 這次重構**沒有 PostgreSQL 環境**，依使用者決定不另外架設。只做了離線檢查（libpq URL 解析、套件原始碼與 signature、SQLite 上的 SQLAlchemy session 行為、thread 記憶體量測）。其餘內容標「未實測」或「推論」。

---
## 狀態

| 檔案 | 狀態 |
|---|---|
| 00-calling-async-drivers.md | ✅ 完成（2026-11-26 新增）；呼叫方式離線實測 |
| 01-connection-url.md | ✅ 完成；URL 解析已離線實測 |
| 02-psql-and-pgadmin.md | ✅ 完成；全部未實測 |
| 03-asyncpg-vs-psycopg.md | ✅ 完成；benchmark 未跑 |
| 04-enum-types.md | ✅ 完成；<u>Section 2</u> 離線實測，其餘未實測 |
| 05-stale-singleton-connection.md | ✅ 完成；重現與修法未實測 |
| ../concept/01-connections-and-sessions/06-async-engine-and-pool.md | ✅ 完成；gather 用 SQLite 實測 |

---
## 待辦

- [ ] 有 PostgreSQL 環境時，依序實測並把「未實測」改成實際輸出：
    - [ ] [03-asyncpg-vs-psycopg.md](03-asyncpg-vs-psycopg.md) <u>Section 5.2</u> 的 benchmark，填入表格
    - [ ] [05-stale-singleton-connection.md](05-stale-singleton-connection.md) <u>Section 3.2</u> 的 `repro_stale.py`：確認 2nd / 3rd 的錯誤訊息
    - [ ] [05-stale-singleton-connection.md](05-stale-singleton-connection.md) <u>Section 4.1</u> 的 pool 版：用同樣的 `pg_terminate_backend()` 驗證 request 不會失敗
    - [ ] [04-enum-types.md](04-enum-types.md) <u>Section 4.2</u>、<u>Section 5.3</u> 的錯誤訊息
    - [ ] [04-enum-types.md](04-enum-types.md) <u>Section 6.1</u>：autogenerate 是否真的不偵測 enum 值的變化
    - [ ] [02-psql-and-pgadmin.md](02-psql-and-pgadmin.md) <u>Section 4.4</u> 的 `ON_ERROR_STOP` exit code
    - [ ] [../concept/01-connections-and-sessions/06-async-engine-and-pool.md](../concept/01-connections-and-sessions/06-async-engine-and-pool.md) <u>Section 3.2</u>：`AsyncAdaptedQueuePool` 的預設值
- [ ] [01-connection-url.md](01-connection-url.md) <u>Section 4.2</u>：確認 SQLAlchemy + asyncpg 用 `?ssl=require` 可以連上有 SSL 的 server。
