---
title: psql and pgAdmin
aliases: [psql, meta-command, backslash command, docker exec psql, pgAdmin]
tags: [database, postgresql, psql, cli, pgadmin, docker]
created: 2026-11-06
related: ["[[PostgreSQL Connection URL]]", "[[PostgreSQL Enum Types]]"]
---

# psql and pgAdmin

> 查證日期：2026-11-06 ｜ 本篇**未實測**：撰寫時沒有可用的 PostgreSQL 與 `psql`。指令與 flag 依 PostgreSQL 官方文件（psql reference）整理，沒有附輸出，以免寫出沒跑過的結果。

---

## TL;DR

- 在 Docker 裡進 psql：`docker exec -it <container> psql -U postgres -d loginapi_db`。
- 反斜線開頭的是 psql 自己的 **meta-command**，不是 SQL，不用 `;`。例如 `\l`、`\c`、`\dt`、`\d users`、`\dT+`、`\x`、`\q`。
- SQL 要以 `;` 結尾。沒打 `;` 時 prompt 會從 `=#` 變成 `-#`，代表還在等這一句打完。
- 跑 script 用 `psql -f file.sql`。⚠️ 預設**遇到錯誤會繼續跑下一句**，要加 `-v ON_ERROR_STOP=1` 才會停。
- pgAdmin 4：`Alt + Shift + Q` 開新的 Query Tool。

---

## 1. 進入 psql

### 1.1 這行指令在做什麼

本篇的例子：
- PostgreSQL 跑在名為 `postgres` 的 container 裡
- 裡面有 `loginapi_db`，存放 `users` 表和 Alembic 的 `alembic_version` 表

```bash
docker exec -it postgres psql -U postgres -d loginapi_db
```

這一行拆開來看：

| 片段 | 意思 |
|---|---|
| `docker exec` | 在已經在跑的 container 裡執行一個指令 |
| `-i` | 保持 stdin 開著，讓你可以輸入 |
| `-t` | 配一個 pseudo-terminal，讓你看到 prompt 和顏色 |
| `postgres` | container 名稱 |
| `psql` | PostgreSQL 內建的 CLI client（官方 image 已經裝好） |
| `-U postgres` | 用 `postgres` 這個 user 登入。它是官方 image 預設的管理員帳號 |
| `-d loginapi_db` | 直接連到 `loginapi_db`。省略時，會連到和 user 同名的 database（`postgres`） |

- 少了 `-t`，畫面上不會有 prompt。少了 `-i`，你打的字送不進去。

---

### 1.2 從 container 外面連

在 host 上裝了 `psql` 的話，可以直接用 connection URL：

```bash
psql "postgresql://app:S3cr%40t%239@localhost:5432/loginapi_db"
# 等同於
psql -h localhost -p 5432 -U app -d loginapi_db   # 密碼會另外詢問
```

- URL 的格式和密碼 encode 見 [01-connection-url.md](01-connection-url.md) <u>Section 2</u>。
- `-h` 不給的話，psql 走本機的 Unix socket 而不是 TCP。container 裡不用打密碼也能登入，常常就是因為這個（推論：官方 image 的 `pg_hba.conf` 對 local socket 設成 `trust`，未查證）。

---

## 2. Meta-command

### 2.1 meta-command 和 SQL 的差別

- **meta-command**：以 `\` 開頭，由 psql 自己處理。整行就是一個指令，不需要 `;`。
- **SQL**：送到 server 執行，以 `;` 結尾。

---

### 2.2 圖解：跑完 Alembic migration 後的檢查流程

```mermaid
flowchart TD
    A["docker exec -it postgres psql -U postgres"] --> B["\l：loginapi_db 有沒有被建立？"]
    B -->|"有"| C["\c loginapi_db"]
    B -.->|"⚠️ 沒有：DATABASE_URL 的 dbname 打錯，或 migration 連到別的 DB"| X["回頭檢查 URL"]
    C --> D["\dt：users、alembic_version 在不在？"]
    D -->|"在"| E["\d users：欄位、型別、index 對不對？"]
    E --> F["SELECT * FROM alembic_version;"]
    F --> G["比對 alembic heads 的 revision"]
    D -.->|"⚠️ 只看到 alembic_version：upgrade 失敗或跑到別的 schema"| Y["\dn 看 schema"]
```

- `\dt` 只列出 `search_path` 裡的 schema（預設是 `public`）。table 建在別的 schema 時看不到，要用 `\dt *.*` 或先 `\dn`（引自官方文件，未實測）。

---

### 2.3 常用指令

**切換與連線**

| 指令 | 作用 |
|---|---|
| `\l` | 列出所有 database |
| `\c loginapi_db` | 切換到 `loginapi_db` |
| `\conninfo` | 顯示現在連到哪個 database、哪個 user、哪個 host |
| `\q` | 離開 psql |

**看結構**

| 指令 | 作用 |
|---|---|
| `\dt` | 列出 table |
| `\d users` | 看 `users` 的欄位、型別、index、constraint |
| `\dn` | 列出 schema |
| `\du` | 列出 role（user） |
| `\di` | 列出 index |
| `\dT+` | 列出自訂型別。enum 的值會顯示在 `Elements` 欄，見 [04-enum-types.md](04-enum-types.md) |

**輸出格式**

| 指令 | 作用 |
|---|---|
| `\x` | 切換 expanded display：一個欄位一行。適合欄位很多的 table |
| `\x auto` | 寬度放不下時才自動切換成 expanded |
| `\timing` | 每個 query 執行完後顯示花了多少時間 |

**檔案與說明**

| 指令 | 作用 |
|---|---|
| `\i path/to/file.sql` | 執行一個 SQL 檔 |
| `\o out.txt` | 之後的輸出寫到檔案；再打一次 `\o` 就恢復輸出到畫面 |
| `\?` | 列出所有 meta-command |
| `\h ALTER TYPE` | 查某個 SQL 指令的語法 |

以上都引自 psql 官方文件，未實測。

---

## 3. 執行 SQL

### 3.1 常用查詢

```sql
-- 1. 看全部 user
SELECT * FROM users;

-- 2. 只看部分欄位，加條件
SELECT id, email, created_at
FROM users
WHERE is_active = true
LIMIT 5;

-- 3. 看 Alembic 目前套用到哪個 revision
SELECT * FROM alembic_version;
```

- `alembic_version` 只有一欄 `version_num`，存的是目前的 revision ID。如果和 `alembic heads` 不一樣，代表還有 migration 沒跑。

---

### 3.2 ⚠️ 忘了打 `;`

```
loginapi_db=# SELECT * FROM users
loginapi_db-#
```

- prompt 從 `=#` 變成 `-#`，代表 psql 還在等這一句結束（示意，未實測）。補一個 `;` 再按 Enter 就會執行。
- 想放棄這一句：`\r` 清掉 query buffer，或按 `Ctrl + C`。

---

## 4. 不進互動模式：`-c` 與 `-f`

### 4.1 為什麼要用

在 CI、健康檢查或 shell script 裡，只想跑一句 SQL 拿結果，不想進互動畫面。

---

### 4.2 怎麼寫

```bash
# 跑一句 SQL 就離開
docker exec postgres psql -U postgres -d loginapi_db -c "SELECT version_num FROM alembic_version;"

# 只要值：-A 不對齊、-t 不印欄名和筆數，方便給 shell 變數
REV=$(docker exec postgres psql -U postgres -d loginapi_db -At -c "SELECT version_num FROM alembic_version;")

# 跑 host 上的 SQL 檔：用 -i 把 stdin 接進 container，不要加 -t
docker exec -i postgres psql -U postgres -d loginapi_db -v ON_ERROR_STOP=1 < seed.sql
```

- 這裡的 `-t` 有兩個意思：`docker exec -t` 是配一個 terminal，`psql -t` 是 tuples only（只印資料列）。
- 從檔案導 stdin 時，`docker exec` 不要加 `-t`。否則 Docker 會報 `the input device is not a TTY`（引自 Docker 行為，未實測）。

---

### 4.3 ⚠️ `ON_ERROR_STOP`

psql 跑 script（`-f` 或 stdin）時，**預設遇到錯誤會印出 error，然後繼續跑下一句**，最後 exit code 仍然是 0（引自官方文件，未實測）。

```mermaid
flowchart LR
    S["seed.sql：① CREATE TABLE ② INSERT 打錯欄位 ③ INSERT"] -->|"預設"| D["② 報錯 → ③ 照跑 → exit 0"]
    S -->|"-v ON_ERROR_STOP=1"| E["② 報錯 → 停止 → exit 3"]
```

- 預設行為下，CI 會以為 script 成功了，但資料只寫了一半。
- 想要「全部成功，否則全部不寫」，再加上 `--single-transaction`（`-1`），讓整個檔案在一個 transaction 裡執行。transaction 的概念見 [../concept/connections-and-sessions/02-transactions-and-autocommit.md](../concept/connections-and-sessions/02-transactions-and-autocommit.md)。

---

## 5. pgAdmin 4

| 快捷鍵 | 作用 |
|---|---|
| `Alt + Shift + Q` | 開新的 Query Tool |

- 這筆快捷鍵來自原筆記，沒有標記 pgAdmin 版本，未重新查證。不同版本可以在 *File → Preferences → Keyboard shortcuts* 查看和修改。

---

## Self-Test

1. `docker exec -it postgres psql -U postgres` 裡的 `-i`、`-t`、`-U` 各是什麼意思？
2. `\dt` 和 `SELECT * FROM users;` 哪個需要 `;`？為什麼？
3. 跑完 Alembic upgrade 後，要確認 migration 真的套用了，可以看哪兩樣東西？
4. `psql -f seed.sql` 中間有一句失敗，後面的句子會跑嗎？exit code 是多少？要怎麼讓它停下來？
5. 為什麼 `docker exec -it postgres psql ... < seed.sql` 會失敗？

<details>
<summary>答案</summary>

1. `-i` 保持 stdin 開著，`-t` 配一個 terminal（這兩個是 `docker exec` 的 flag）；`-U postgres` 是 psql 的 flag，用 `postgres` user 登入。
2. 只有 SQL 需要 `;`。`\dt` 是 psql 自己處理的 meta-command，以換行結束。
3. `\dt` 看 table 是否存在、`\d users` 看欄位；`SELECT * FROM alembic_version;` 看目前的 revision，並和 `alembic heads` 比對。
4. 預設會繼續跑，exit code 仍是 0。加 `-v ON_ERROR_STOP=1` 讓它遇到錯誤就停；要全有或全無再加 `-1`。
5. stdin 已經接到檔案，不是 TTY，`-t` 會報 `the input device is not a TTY`。導入檔案時只用 `-i`。

</details>
