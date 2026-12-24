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
- pgAdmin 4 是 GUI client：pgAdmin 跑在 container 裡時，Host 要填 container 名稱 `postgres`，不是 `localhost`。Query Tool 用 `Alt + Shift + Q` 開、`F5` 執行，但不能用 meta-command。

---

## 1. 進入 psql

**psql 是什麼**：PostgreSQL 官方的終端機 client，在 terminal 裡打 SQL、看結果。

- **它是 client，不是 server**：psql 只負責把你打的 SQL 送出去、把結果印出來；存資料、執行 SQL 的是 PostgreSQL server。
- **它建在 libpq 上**：連線字串照 libpq 的規則解析，見 [01-connection-url.md](01-connection-url.md) <u>Section 0</u>（引自官方文件，未實測）。
- **除了 SQL，還有自己的 meta-command**：反斜線開頭，由 psql 自己處理，不用 `;`。完整清單見 <u>Section 2</u>。
- **和 pgAdmin 的差別**：兩者都是 client；`psql 是指令列，pgAdmin 是 GUI`，見 <u>Section 5</u>。

> 官方 Docker image 裡已經裝好 psql，所以不用在 host 上另外安裝也能用（<u>Section 1.1</u>）。

---

### 1.1 這行指令在做什麼

- 在名為 `postgres` 的 container 裡, 跑 PostgreSQL
- 直接連到 database: `loginapi_db`
   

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
| `-d loginapi_db` | 直接連到 `loginapi_db`。***省略時，會連到和 user 同名的 database（`postgres`）*** |

- 少了 `-t`，畫面上不會有 prompt。少了 `-i`，你打的字送不進去。
- 這行沒給 `-h`，container 裡的 psql 走本機的 Unix socket 而不是 TCP（引自 psql 官方文件，未實測）。
    - 不用打密碼也能登入，常常就是因為這個（推論：官方 image 的 `pg_hba.conf` 對 local socket 設成 `trust`，未查證）。

---

### 1.2 從 host 直接連

<u>Section 1.1</u> 用的是 container 裡的 psql；這裡用的是 **host 自己裝的 psql**，經過網路連進 container。

```mermaid
flowchart LR
    subgraph H["host（Windows）"]
        T1["方法 1<br>終端機：docker exec -it postgres psql -U postgres -d loginapi_db"]
        T2["方法 2<br>終端機：psql postgresql://app:...@localhost:5432/loginapi_db"]
        P2["host 上的 psql"]
    end
    subgraph C["container：postgres"]
        P1["container 內的 psql"]
        S["PostgreSQL server :5432"]
    end
    T1 -->|"1.1：docker exec，不經網路"| P1
    P1 -->|"Unix socket"| S
    T2 --> P2
    P2 ==>|"1.2：TCP localhost:5432，經 ports 5432:5432"| S
    P2 -.->|"⚠️ 沒設 ports：connection refused（未實測）"| X["連不到"]
```

- 1.1 的 psql 和 server 在同一個 container，不用開 port。
- 1.2 要經過 Docker 的 port mapping，少了它 `localhost:5432` 在 host 上什麼都沒有。

<br/>

> **方法 2 -> 要成立有兩個前提**：
>
> 1. **host 上裝了 psql**。
> 2. **container 把 5432 開放給 host**：`docker run -p 5432:5432 ...`，或 compose 的 `ports`：
>
> ```yaml
> # docker-compose.yml（示意，未實測）
> services:
>   postgres:
>     image: postgres
>     container_name: postgres
>     ports:
>       - "5432:5432"   # host port : container port
> ```
>
> 兩個前提都滿足後，可以直接用 connection URL：
>
> ```bash
> psql "postgresql://app:S3cr%40t%239@localhost:5432/loginapi_db"
> # 等同於
> psql -h localhost -p 5432 -U app -d loginapi_db   # 密碼會另外詢問
> ```
>
> - URL 的格式和密碼 encode 見 [01-connection-url.md](01-connection-url.md) <u>Section 2</u>。
> - Windows 沒有 Unix socket，不給 `-h` 時 libpq 會直接連 `localhost`（引自 libpq 官方文件，未實測）。

---

## 2. Meta-command

### 2.1 meta-command 和 SQL 的差別

- **meta-command**：以 `\` 開頭，由 psql 自己處理。整行就是一個指令，不需要 `;`。
- **SQL**：送到 server 執行，以 `;` 結尾。

<br/>

> **meta-command 轉化過程**：
> - server 從不會收到 `\dt` 這幾個字，但大部分 meta-command 會由 psql 轉成 SQL 再送去 server（引自官方文件，未實測）。
>
> | 類型 | 例子 | 有沒有用到 server |
> |---|---|---|
> | 查資料的 | `\l`、`\dt`、`\d users`、`\dn` | **有**：psql 轉成查詢 `pg_catalog`（system catalog）的 SQL，送去 server，再把結果排成表格 |
> | 管理連線的 | `\c loginapi_db` | **有**：斷開目前的連線，開一條新的 |
> | 純 client 端的 | `\x`、`\q`、`\timing`、`\?` | **沒有**：只改 psql 自己的顯示或狀態 |
>
> - 啟動時加 `-E`（`psql -E -U postgres -d loginapi_db`），之後每個 `\dt` 都會先印出 psql 實際送出的 `SELECT ... FROM pg_catalog.pg_class ...`。
>
> 差別不在「有沒有連 server」，而在「你打的那一行由誰處理」；所以 meta-command 只能在 psql 裡用，pgAdmin 和程式碼裡都不行（推論，未實測）。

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

### 4.1 什麼是互動模式

互動模式就是 **psql 開著不結束，一直等你打字**：打一句、執行一句，直到你打 `\q` 才離開。

```text
$ docker exec -it postgres psql -U postgres -d loginapi_db
loginapi_db=#               ← prompt：psql 在等你輸入
loginapi_db=# SELECT 1;     ← 你打一句，按 Enter
 ?column?
----------
        1
(1 row)
loginapi_db=#               ← 執行完回到 prompt，繼續等下一句
loginapi_db=# \q            ← 你決定離開
$
```

互動模式才有的東西：

- **prompt**：`loginapi_db=#` 告訴你現在連的是哪個 database；SQL 還沒打 `;` 時會變成 `-#`，見 <u>Section 3</u>。
- **方便打字的功能**：
    - 上下鍵叫出打過的指令（history）。
    - Tab 補完 table 名稱和欄位名稱（tab completion）。

---
**psql 怎麼判斷要不要進互動模式：**

| 啟動方式 | 模式 | 指令從哪裡來 |
|---|---|---|
| `psql -U postgres -d loginapi_db` | 互動 | 你的鍵盤 |
| `psql ... -c "SELECT 1;"` | 不互動 | `-c` 後面的字串，跑完就離開 |
| `psql ... -f seed.sql` | 不互動 | 檔案，跑到結尾就離開 |
| `psql ... < seed.sql` | 不互動 | stdin 導進來的檔案 |

> 這也是 <u>Section 1.1</u> 的 `docker exec` 要加 `-it` 的原因：`-i` 讓你打的字送得進 container，`-t` 讓 psql 覺得自己連著一個 terminal，才會顯示 prompt。跑 script 時（<u>Section 4.3</u>）沒有人在打字，所以不加 `-t`。

---

### 4.2 為什麼要用

在 CI、健康檢查或 shell script 裡，只想跑一句 SQL 拿結果，不想進互動畫面。

---

### 4.3 怎麼寫

`-c` 和 `-f` 都讓 psql 不進互動模式，差別在**指令從哪裡來**：

| flag | 全名 | 指令從哪裡來 | 適合 | 細節 |
|---|---|---|---|---|
| `-c` | `--command` | command line 上的一段字串 | 一兩句的短指令：健康檢查、查 revision | 可以給多個 `-c` 依序執行；一個字串裡的多句 SQL 包在同一個 transaction；一個字串裡不能混 meta-command 和 SQL |
| `-f` | `--file` | 一個 SQL 檔（`-f -` 代表 stdin） | 長 script：seed 資料、手寫 migration | 出錯時訊息帶檔名和行號，例如 `psql:seed.sql:12: ERROR: ...`；`psql < seed.sql` 沒有 |

```bash
# 跑一句 SQL 就離開
docker exec postgres psql -U postgres -d loginapi_db -c "SELECT version_num FROM alembic_version;"

# 只要值：-A 不對齊、-t 不印欄名和筆數，方便給 shell 變數
REV=$(docker exec postgres psql -U postgres -d loginapi_db -At -c "SELECT version_num FROM alembic_version;")

# 跑 host 上的 SQL 檔：用 -i 把 stdin 接進 container，不要加 -t
docker exec -i postgres psql -U postgres -d loginapi_db -v ON_ERROR_STOP=1 < seed.sql
```

<br/>

---
最後一行的參數各屬於誰：以 container 名稱 `postgres` 為界，前面是 Docker 的，後面是 psql 的，`< seed.sql` 是 host shell 的。

```text
docker exec  -i   postgres   psql -U postgres -d loginapi_db -v ON_ERROR_STOP=1   < seed.sql
└──────── Docker ───────┘   └──────────────── psql（在 container 裡跑）───────┘   └ host shell ┘
             ↑ option   ↑ container 名稱
```

- 這裡的 `-t` 有兩個意思：`docker exec -t` 是配一個 terminal，`psql -t` 是 tuples only（只印資料列）。
- 從檔案導 stdin 時，`docker exec` 不要加 `-t`。否則 Docker 會報 `the input device is not a TTY`（引自 Docker 行為，未實測）。

---

### 4.4 ⚠️ `ON_ERROR_STOP`

psql 跑 script（`-f` 或 stdin）時，**預設遇到錯誤會印出 error，然後繼續跑下一句**，最後 exit code 仍然是 0（引自官方文件，未實測）。

```mermaid
flowchart LR
    S["seed.sql：① CREATE TABLE ② INSERT 打錯欄位 ③ INSERT"] -->|"預設"| D["② 報錯 → ③ 照跑 → exit 0"]
    S -->|"-v ON_ERROR_STOP=1"| E["② 報錯 → 停止 → exit 3"]
```

- 預設行為下，CI 會以為 script 成功了，但資料只寫了一半。
- 想要「全部成功，否則全部不寫」，再加上 `--single-transaction`（`-1`），讓整個檔案在一個 transaction 裡執行。transaction 的概念見 [../concept/01-connections-and-sessions/02-transactions-and-autocommit.md](../concept/01-connections-and-sessions/02-transactions-and-autocommit.md)。

---

## 5. pgAdmin 4

> 本節全部**引自 pgAdmin 官方文件，未實測**：撰寫時沒有可用的 pgAdmin 與 PostgreSQL。

---

### 5.1 pgAdmin 是什麼

pgAdmin 4 是 PostgreSQL 的 **GUI client**：和 psql 一樣只負責送 SQL、顯示結果，資料存在 PostgreSQL server。

- **它其實是一個 web app**：後端是 Python，畫面在瀏覽器裡。有兩種跑法：
    - **desktop mode**：在自己電腦上安裝，開起來像一般桌面程式，內部仍是瀏覽器畫面。
    - **server mode**：跑成一個網站，最常見的是 Docker image `dpage/pgadmin4`，用瀏覽器開 `http://localhost:<port>` 登入。
- **和 psql 的分工**：
    - psql 適合快速查詢和寫 script（<u>Section 4</u>）。
    - pgAdmin 適合用滑鼠瀏覽 table 結構、看資料、看 `EXPLAIN` 圖。

> pgAdmin 有兩組帳密，不要搞混：一組是登入 pgAdmin 本身（server mode 的 email + 密碼），另一組是 pgAdmin 連 PostgreSQL 用的 user + 密碼（例如 `postgres`）。

---

### 5.2 圖解：pgAdmin 跑在 container 裡時，host 要填什麼

最常卡住的是 pgAdmin 和 PostgreSQL 都跑在 Docker 裡，host 卻填了 `localhost`：

```mermaid
flowchart LR
    subgraph P["container：pgadmin"]
        A["pgAdmin<br>Host = localhost"]
    end
    subgraph C["container：postgres"]
        S["PostgreSQL :5432"]
    end
    A -.->|"⚠️ localhost 指向 pgadmin container 自己，5432 沒有東西"| A
    A ==>|"Host = postgres：同一個 Docker network 裡用 container 名稱"| S
```

- container 裡的 `localhost` 是那個 container 自己，不是 host，也不是別的 container。
- 同一個 compose 裡，host 填 service 名稱 `postgres`，和 [01-connection-url.md](01-connection-url.md) <u>Section 1.3</u> 的 Docker URL 規則一樣。
- pgAdmin 是 desktop mode、裝在 host 上時，才填 `localhost`，而且 container 要開 port，見 <u>Section 1.2</u>。

---

### 5.3 怎麼連：Register Server 的欄位

在左邊 Object Explorer 對 *Servers* 按右鍵 → *Register → Server*，填的欄位就是 connection URL 拆開：

| 分頁 / 欄位 | 填什麼 | 對應 URL 的哪一段 |
|---|---|---|
| General → Name | 自己取的顯示名稱，例如 `loginapi local` | 無，只給 pgAdmin 顯示用 |
| Connection → Host name/address | `postgres`（pgAdmin 在 container）或 `localhost`（pgAdmin 在 host） | `@host` |
| Connection → Port | `5432` | `:port` |
| Connection → Maintenance database | `postgres` | 無：pgAdmin 先連這個 database 讀出所有 database 清單 |
| Connection → Username | `postgres` 或 `app` | `user` |
| Connection → Password | 原始密碼，例如 `S3cr@t#9` | `:password` |

- 密碼欄填**原始值**，不用 percent-encode：這裡不是 URL，沒有 `@`、`#` 被誤解析的問題（推論：欄位是分開傳的，和 [01-connection-url.md](01-connection-url.md) <u>Section 2.4</u> 的 `URL.create()` 同理）。
- 連上之後，*Databases → loginapi_db → Schemas → public → Tables* 底下就是 `users`、`alembic_version`，相當於 psql 的 `\c loginapi_db` + `\dt`。

---

### 5.4 Query Tool 與快捷鍵

Query Tool 是 pgAdmin 裡打 SQL 的地方：選好 database 後開啟，打 SQL、執行、在下方看結果。

| 快捷鍵 | 作用 |
|---|---|
| `Alt + Shift + Q` | 開新的 Query Tool |
| `F5` | 執行目前的 SQL；有選取時只執行選取的部分 |
| `F7` | `EXPLAIN`，用圖顯示執行計畫 |
| `Shift + F7` | `EXPLAIN ANALYZE`：真的執行一次再顯示計畫 |

- `Alt + Shift + Q` 來自原筆記，沒有標記 pgAdmin 版本；`F5`、`F7` 引自官方文件。不同版本可以在 *File → Preferences → Keyboard shortcuts* 查看和修改。
- ⚠️ `Shift + F7` 會真的執行 SQL。對 `DELETE`、`UPDATE` 用它，資料就真的改了。

---

### 5.5 限制：Query Tool 不是 psql

- **meta-command 不能用**：`\dt`、`\d users` 在 Query Tool 裡會報 syntax error，因為 Query Tool 把整段直接送給 server，沒有 psql 幫你翻譯，見 <u>Section 2.1</u>。
    - 要看結構，用左邊的 Object Explorer，或直接查 `information_schema` / `pg_catalog`。
    - 新版 pgAdmin 另有 **PSQL Tool**，在瀏覽器裡開一個真正的 psql，裡面才能用 meta-command。
- **預設是 auto-commit**：每句 SQL 執行完就 commit。要先試再決定，關掉 auto-commit 或自己包 `BEGIN` … `ROLLBACK`。transaction 的概念見 [../concept/01-connections-and-sessions/02-transactions-and-autocommit.md](../concept/01-connections-and-sessions/02-transactions-and-autocommit.md)。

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
