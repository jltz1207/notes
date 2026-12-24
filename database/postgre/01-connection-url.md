---
title: PostgreSQL Connection URL
aliases: [database URL, DSN, connection string, sslmode, postgresql+psycopg]
tags: [database, postgresql, connection-url, sqlalchemy, psycopg, asyncpg]
created: 2026-11-06
related: ["[[psql and pgAdmin]]", "[[asyncpg vs psycopg]]", "[[Stale Singleton Connection]]", "[[Connection and Session]]"]
---

# PostgreSQL Connection URL

> 查證日期：2026-11-06 ｜ 本篇**沒有連線到 PostgreSQL 實測**。標「實測（離線）」的輸出只做 URL 解析，不連線：Python 3.14.4、psycopg 3.3.8（`conninfo_to_dict()`，走 libpq 的解析器）、SQLAlchemy 2.1.8、psycopg2-binary 2.9.13、asyncpg 0.32.0、pydantic-settings 2.16.2、python-dotenv 1.2.4。其餘標「未實測」或「引自官方文件」。

---

## TL;DR

- 格式：`postgresql://user:password@host:port/dbname?key=value`。`postgres://` 也接受。
- 密碼裡的 `@`、`#`、`:`、`/`、`%` **一定要 percent-encode**。不 encode 時 libpq **不報錯**，而是靜默地解析錯：`S3cr@t#9` 會變成 password `S3cr`、host `t#9@localhost`。
- `postgresql+psycopg://` 是 **SQLAlchemy 專用**的寫法。直接交給 psycopg / libpq 會報錯：`missing "=" after ... in connection info string`。
- SQLAlchemy 2.1.8 裡，不寫 driver 的 `postgresql://` 預設用 **psycopg（3）**，不是常說的 psycopg2。
- `sslmode` 預設是 `prefer`，不驗證憑證。正式環境用 `verify-full`。
- 走 SQLAlchemy + asyncpg 時，`?sslmode=` 會原封不動傳給 `asyncpg.connect()`，結果得到 `TypeError`。要改寫成 `?ssl=`。

---

## 0. 什麼是 libpq

> libpq 是 PostgreSQL 官方的 C client library，負責解析連線字串、建立連線、送 SQL。

只要你用的 driver 或工具是建在 libpq 上面，就會用到它。你自己幾乎不會直接呼叫 libpq，都是透過這些工具間接用到。

**有用 libpq 的**：

| 工具 | 怎麼用到 libpq |
|---|---|
| psycopg 3 | 實測：`psycopg.pq.__impl__` 是 `binary`，`psycopg.pq.version()` 是 `180006`（自帶 libpq 18.6） |
| psycopg2 | 實測：`psycopg2.extensions.libpq_version()` 是 `170011`（自帶 libpq 17.11） |
| `psql`、`pg_dump`、`pg_restore` | PostgreSQL 官方的 CLI，用 libpq 寫的（引自官方文件，未實測） |
| LangGraph `AsyncPostgresSaver` | 底層用 psycopg，所以也用到 libpq（推論：它只依賴 psycopg） |

**沒用 libpq 的**：

- **asyncpg**：實測它的套件裡沒有自帶 libpq。它自己實作 PostgreSQL 的網路協定，所以：
    - 連線 URL 由 asyncpg 自己解析，規則和 libpq 不完全一樣，這就是 <u>Section 4</u> 講的 `sslmode` 問題。
    - 詳細說明見 [03-asyncpg-vs-psycopg.md](03-asyncpg-vs-psycopg.md)。
- **SQLAlchemy 本身**：它不連線，連線交給它選的 driver。所以 `+psycopg` 會用到 libpq，`+asyncpg` 不會。

**這和 URL 格式有什麼關係**：

- URL 字串最後被 psycopg 或 psycopg2 讀取時，就是照 libpq 的規則解析。
    - 例如 `psycopg.connect()`，或 LangGraph 的 `from_conn_string()`。
    - 所以開頭只能是 `postgresql://` 或 `postgres://`。
- URL 先交給 SQLAlchemy 時，由 SQLAlchemy 先解析，`+driver` 在這一步就被讀掉，見 <u>Section 3.2</u>。

> **兩份 libpq**：psycopg 3 和 psycopg2 各自自帶一份 libpq，版本不同（18.6 vs 17.11）。所以它們不會用到系統另外裝的 libpq，兩個 driver 的行為也可能有些微差異（推論，未實測行為差異）。

---

## 1. URL 的每一段

### 1.1 格式

```
postgresql://[user[:password]@][host][:port][/dbname][?param1=value1&...]
```

每一段都可以省略，省略的部分用預設值：
- host 預設是本機的 Unix socket
- port 預設是 `5432`
- dbname 預設等於 user

---
**例子**

本篇用同一個例子貫穿：`loginapi_db` 的 app 帳號，密碼是 `S3cr@t#9`。

> postgresql://app:S3cr%40t%239@localhost:5432/loginapi_db?sslmode=verify-full

| URL 的那一段 | 是什麼 | 說明 |
|---|---|---|
| `postgresql://` | scheme | 也可以寫 `postgres://`，libpq 只認這兩種 |
| `app` | user | 登入 PostgreSQL 的帳號 |
| `S3cr%40t%239` | password（已 encode） | 原本是 `S3cr@t#9`。`@` 編成 `%40`，`#` 編成 `%23` |
| `localhost` | host | server 在哪台機器 |
| `5432` | port | PostgreSQL 的預設 port |
| `loginapi_db` | dbname | 要連哪個 database |
| `?sslmode=verify-full` | query string | 附加的 libpq 參數，這裡要求 SSL 並驗證憑證 |

- 分隔符號依序是 `://`、`:`、`@`、`:`、`/`、`?`。這幾個字元一旦出現在密碼裡，parser 就分不清楚了，見 <u>Section 2</u>。

<br/>

> **`[?param1=value1&...]`**
>- 這是 URL 最後的 query string，用來**附加連線參數**。
>
> | 符號 | 意思 |
> |---|---|
> | `[ ]` | 格式說明裡的「可省略」，實際 URL 不寫方括號 |
> | `?` | query string 從這裡開始 |
> | `param1=value1` | 一個參數，寫成 `名稱=值` |
> | `&` | 隔開多個參數 |
> | `...` | 後面可以接任意多個 |
>
> 實測（離線）：三個參數用 `&` 串起來，libpq 解析後和 user、host 等欄位放在同一個 dict 裡：
>
> ```python
> conninfo_to_dict("postgresql://app:x@localhost:5432/loginapi_db"
>                  "?sslmode=verify-full&connect_timeout=5&application_name=loginapi")
> # -> {'user': 'app', 'password': 'x', 'connect_timeout': '5', 'dbname': 'loginapi_db',
> #     'host': 'localhost', 'port': '5432', 'application_name': 'loginapi',
> #     'sslmode': 'verify-full'}
> ```
>
> - **參數名稱由 libpq 定義**：打錯不會被忽略，解析時就報錯。實測 `?ssl_mode=require` 得到 `ProgrammingError - invalid URI query parameter: "ssl_mode"`。
> - **值裡有空白、`=`、`&` 要 percent-encode**：實測 `?options=-c%20timezone%3DUTC` 解析後是 `'options': '-c timezone=UTC'`。
> - 常用參數見 <u>Section 5</u>；經過 SQLAlchemy + asyncpg 時，query string 會變成 keyword argument，見 <u>Section 4.2</u>。

<br/>

> **`conninfo_to_dict()` 是什麼**：psycopg 提供的工具函式，把 connection string 拆成 Python dict，**不會真的連線**。
>
> - 名稱：`conninfo` 是 connection info 的縮寫，也就是 PostgreSQL 說的 connection string；`to_dict` 就是轉成 dict。
> - import：`from psycopg.conninfo import conninfo_to_dict`
>
> 依 psycopg 3.3.8 原始碼，它做三件事：
> 1. 把字串交給 `pq.Conninfo.parse()`。`pq` 是 psycopg 包裝 libpq 的那一層，所以解析的是 **libpq**，也就是真正連線時用的同一個解析器（推論：依 `pq` 這一層的角色判斷，未追到 C 程式碼）。
> 2. 把解析出的參數放進 dict，空值略過。
> 3. 字串不合法時，拋出 `ProgrammingError`。
>
> 除了 URL，它也接受 PostgreSQL 的另一種 `key=value` 格式。實測（離線）：
>
> ```python
> conninfo_to_dict("host=db port=5432 dbname=loginapi_db user=app")
> # -> {'user': 'app', 'dbname': 'loginapi_db', 'host': 'db', 'port': '5432'}
> ```
>
> 本篇用它在沒有 PostgreSQL 的情況下，驗證 URL 會被「怎麼拆」。它只能說明解析結果，不能說明連不連得上，所以這類輸出都標「實測（離線）」。

---

### 1.2 本機與正式環境的例子

```
# 本機
postgresql://postgres:password@localhost:5432/my_db

# 正式環境（AWS RDS）
postgresql://admin:secret_key@db-instance.cluster-xyz.us-east-1.rds.amazonaws.com:5432/production_db?sslmode=verify-full
```

---

### 1.3 Unix socket 與 Docker

- **Unix socket**：host 留空，改用 `?host=` 指向 socket 目錄。
- **Docker Compose**：app container 裡的 `localhost` 指的是 app container 自己。
    - 要連 db container，host 要寫 compose 的 **service 名稱**（例如 `db`）（推論：依 Docker 網路的運作方式，本篇未實測）。

<br/>

> **Unix socket 是什麼**：**同一台機器上**兩個程式之間的通訊管道。它是檔案系統上的一個特殊檔案，不經過網路，也就不經過 TCP/IP。
>
> - 透過 TCP 連線：`localhost:5432` → 網路 stack → PostgreSQL
> - 透過 Unix socket 連線：`/var/run/postgresql/.s.PGSQL.5432` 這個檔案 → PostgreSQL
>
> URL 裡的寫法 `postgresql:///loginapi_db?host=/var/run/postgresql`：
> - `///`：host 留空，`//` 後面直接接 `/dbname`。
> - `?host=/var/run/postgresql`：值以 `/` 開頭時，libpq 把它當成 **socket 所在的目錄**，不是主機名稱。
> - 檔名 `.s.PGSQL.5432` 由 port 決定，所以不用寫出來（引自 libpq 文件，未實測）。
>
> 在 container 裡用 `docker exec -it postgres psql -U postgres`、沒有加 `-h` 時，走的就是 Unix socket，見 [02-psql-and-pgadmin.md](02-psql-and-pgadmin.md) <u>Section 1.1</u>。

實測（離線）：

```python
# Unix socket：host 留空，用 ?host= 指定 socket 目錄
conninfo_to_dict("postgresql:///loginapi_db?host=/var/run/postgresql")
# -> {'dbname': 'loginapi_db', 'host': '/var/run/postgresql'}

# Unix socket + 指定 user 和 port：port 決定 socket 檔名（.s.PGSQL.5433）
conninfo_to_dict("postgresql://app@/loginapi_db?host=/var/run/postgresql&port=5433")
# -> {'user': 'app', 'dbname': 'loginapi_db', 'host': '/var/run/postgresql', 'port': '5433'}

# Docker Compose：host 寫 service 名稱 db，不是 localhost
conninfo_to_dict("postgresql://app:x@db:5432/loginapi_db")
# -> {'user': 'app', 'password': 'x', 'dbname': 'loginapi_db', 'host': 'db', 'port': '5432'}
```

- 這裡只驗證了 libpq 的**解析**結果，沒有實際連線。`.s.PGSQL.5433` 這個檔名、`db` 能不能被解析成 container 的位址，都未實測。

---

## 2. ⚠️ 密碼裡的特殊字元

### 2.1 為什麼要注意

密碼 `S3cr@t#9` 裡有 `@` 和 `#`，這兩個都是 URL 的分隔符號。直接拼進 URL 的話，parser 會從錯的位置切開。

---

### 2.2 圖解：同一個密碼，encode 前後

```mermaid
flowchart TB
    subgraph BAD["❌ 直接拼字串"]
        B0["postgresql://app:S3cr@t#9@localhost:5432/loginapi_db"] -->|"libpq 解析"| B1["password = S3cr"]
        B0 -->|"libpq 解析"| B2["host = t#9@localhost"]
        B2 -->|"連線時"| B3["⚠️ DNS 查不到 host，錯誤訊息完全不提密碼"]
    end
    subgraph GOOD["✅ quote_plus 之後"]
        G0["postgresql://app:S3cr%40t%239@localhost:5432/loginapi_db"] -->|"libpq 解析"| G1["password = S3cr@t#9"]
        G0 -->|"libpq 解析"| G2["host = localhost"]
    end
```

- 不 encode 時，libpq **不會報 parse error**。
    - 密碼和 host 會一起解析錯，等到連線時才失敗，而且**錯誤看起來像是 host 的問題**。
- 差別只在 `@` 變成 `%40`、`#` 變成 `%23`。

<br/>

> **`quote_plus` 是什麼**：Python 標準庫 `urllib.parse` 的函式，把特殊字元換成 `%XX`（percent-encode）。它只負責 encode，decode 用 `unquote_plus`。
>
> 它是照 query string 的規則設計的，所以空白會變成 `+`，不是 `%20`。`urllib.parse` 裡有兩組函式：
>
> | encode | decode | 空白 | 用在哪 |
> |---|---|---|---|
> | `quote_plus` | `unquote_plus` | `+` | query string，例如 `?q=my+pass` |
> | `quote` | `unquote` | `%20` | URL 的其他部分，例如路徑、密碼 |
>
> 密碼不屬於 query string，libpq 解碼密碼時不會把 `+` 換回空白。實測（離線，Python 3.14.4、psycopg 3.3.9）：
>
> ```python
> quote_plus("my pass/1")       # -> 'my+pass%2F1'
> quote("my pass/1", safe="")   # -> 'my%20pass%2F1'
>
> # 兩種 encode 結果放進 URL，libpq 解析出的 password：
> # quote_plus    -> 'my+pass/1'   ❌ 空白變成 +
> # quote safe="" -> 'my pass/1'   ✅
> ```
>
> - 本篇的 `S3cr@t#9` 沒有空白，兩個函式的結果都是 `S3cr%40t%239`。
> - 密碼可能有空白時，改用 `quote(pw, safe="")`。`safe=""` 是讓 `/` 也被編碼，`quote` 預設不編 `/`。

---

### 2.3 實測（離線）

```python
from urllib.parse import quote_plus, urlsplit
from psycopg.conninfo import conninfo_to_dict

pw = "S3cr@t#9"
quote_plus(pw)
# -> 'S3cr%40t%239'

conninfo_to_dict(f"postgresql://app:{pw}@localhost:5432/loginapi_db")
# -> {'user': 'app', 'password': 'S3cr', 'dbname': 'loginapi_db',
#     'host': 't#9@localhost', 'port': '5432'}

conninfo_to_dict(f"postgresql://app:{quote_plus(pw)}@localhost:5432/loginapi_db")
# -> {'user': 'app', 'password': 'S3cr@t#9', 'dbname': 'loginapi_db',
#     'host': 'localhost', 'port': '5432'}

# Python 標準庫的 urlsplit 也一樣被騙，而且切法和 libpq 不同
urlsplit(f"postgresql://app:{pw}@localhost:5432/loginapi_db")
# -> hostname='t', fragment='9@localhost:5432/loginapi_db', port=None
```

- `urlsplit` 把 `#` 之後全部當成 fragment，所以 host 只剩 `t`。兩個 parser 對同一個錯誤 URL 的解析結果不同，這也是不要手動拼 URL 的原因。

---

### 2.4 從 `.env` 讀出來，交給 SQLAlchemy 連線

從 `.env` 到連上 DB，有兩種寫法。差別只在**誰負責 encode 密碼**：

**寫法一：整條 URL**

`.env` 只有一行，密碼要自己先 encode（`@` → `%40`、`#` → `%23`）：

```bash
DATABASE_URL=postgresql+psycopg://app:S3cr%40t%239@localhost:5432/loginapi_db
```

讀出來，直接交給 `create_engine()`：

```python
# app/core/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str


settings = Settings()
```

```python
# app/db.py
from sqlalchemy import create_engine

from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

# 實測（離線）：
engine.url.password
# -> 'S3cr@t#9'            ← SQLAlchemy 把 %40、%23 轉回來了
```

> 適合 URL 已經是一整條給你的情況，例如雲端服務提供的 connection string。

---
**寫法二：拆成欄位**

`.env` 分成五行，密碼寫原始值：

```bash
DB_USER=app
DB_PASSWORD=S3cr@t#9
DB_HOST=localhost
DB_PORT=5432
DB_NAME=loginapi_db
```

讀出來，用 `URL.create()` 組成 URL：

```python
# app/core/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DB_USER: str
    DB_PASSWORD: str
    DB_HOST: str
    DB_PORT: int = 5432
    DB_NAME: str


settings = Settings()
```

```python
# app/db.py
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from app.core.config import settings

url = URL.create(
    "postgresql+psycopg",
    username=settings.DB_USER,
    password=settings.DB_PASSWORD,   # 原始值，不用自己 encode
    host=settings.DB_HOST,
    port=settings.DB_PORT,
    database=settings.DB_NAME,
)
engine = create_engine(url, pool_pre_ping=True)

# 實測（離線）：
url.render_as_string(hide_password=False)
# -> 'postgresql+psycopg://app:S3cr%40t%239@localhost:5432/loginapi_db'   ← 自動 encode 了
engine.url.password
# -> 'S3cr@t#9'
```

> 改密碼時只要改 `DB_PASSWORD`，不用自己再 encode 一次。

---
**連線**

兩種寫法建出 `engine` 之後，連線的方式一樣：

```python
from sqlalchemy import text

with engine.connect() as conn:
    print(conn.execute(text("SELECT current_database(), current_user")).one())
    # 預期：('loginapi_db', 'app')（未實測：沒有 PostgreSQL）
```

- `create_engine()` 不會馬上連線，第一次 `engine.connect()` 時才真的連，見 [../concept/01-connections-and-sessions/04-sqlalchemy-session.md](../concept/01-connections-and-sessions/04-sqlalchemy-session.md) <u>Section 2</u>。
    - 所以 URL 寫錯，要到第一個 query 才會報錯。
- 想把 URL 印出來除錯時，直接印 `engine.url`，密碼會被遮住。實測：`repr(engine.url)` 是 `'postgresql+psycopg://app:***@localhost:5432/loginapi_db'`。
- 不用 pydantic-settings 的話，可以用 python-dotenv 的 `load_dotenv()`，再 `os.getenv("DATABASE_URL")`。實測讀到的字串相同。

<br/>

> **⚠️ 陷阱 1：用 f-string 自己拼 URL**：
>
> 把寫法二的欄位直接用 f-string 拼起來，密碼沒有被 encode：
>
> ```python
> bad = f"postgresql+psycopg://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
> create_engine(bad).url
> # 實測：host='t#9@localhost', password='S3cr'
> ```
>
> - SQLAlchemy 不報錯，只是靜默解析錯，和 <u>Section 2.3</u> 的 libpq 一樣。
>
> 用欄位組 URL，一定要用 `URL.create()`。

<br/>

> **⚠️ 陷阱 2：`.env` 裡 `#` 前面有空格**：
>
> 沒有加引號時，「空格 + `#`」會被當成註解。實測（python-dotenv 1.2.4；pydantic-settings 讀 `.env` 時也是用它）：
>
> | `.env` 裡寫的 | 讀到的值 |
> |---|---|
> | `DB_PASSWORD=S3cr@t#9` | `'S3cr@t#9'`：`#` 前面沒有空格，不受影響 |
> | `DB_PASSWORD=S3cr@t #9` | `'S3cr@t'`：空格之後被當成註解截掉 |
> | `DB_PASSWORD="S3cr@t #9"` | `'S3cr@t #9'` |
>
> 密碼裡有空格或 `#` 時，在 `.env` 裡用雙引號包起來。

---

## 3. 誰認得哪一種 scheme

### 3.1 為什麼要注意

同一個 `DATABASE_URL` 常常同時交給兩種程式用：
- SQLAlchemy 要的是 `postgresql+psycopg://...`
- LangGraph 的 `AsyncPostgresSaver.from_conn_string()` 底層呼叫 `psycopg.AsyncConnection.connect()`，只認得 libpq 格式

[05-stale-singleton-connection.md](05-stale-singleton-connection.md) 裡的 `.replace("postgresql+psycopg://", "postgresql://")` 就是為了這件事。

---

### 3.2 為什麼 SQLAlchemy, LangGraph要的格式不一樣 (兩者在不同的層)

> `你的程式呼叫 SQLAlchemy，SQLAlchemy 再呼叫 driver`，真正連到 PostgreSQL 的是 driver。

```mermaid
flowchart TD
    A["你的程式：engine.connect()"] --> B["SQLAlchemy 2.1.8<br>讀 postgresql+psycopg://app:x@localhost:5432/loginapi_db"]
    B -->|"+psycopg：import psycopg"| C["psycopg.connect(host='localhost', dbname='loginapi_db', user='app', port=5432)"]
    C --> E["PostgreSQL server"]
    F["AsyncPostgresSaver.from_conn_string('postgresql://...')"] -->|"不經 SQLAlchemy，直接交給 psycopg"| C
```

- SQLAlchemy 自己不碰網路，它把 URL 拆成參數，再呼叫 driver 的 `connect()`。
- `+driver` 只決定 **import 哪個模組**；LangGraph 跳過 SQLAlchemy，URL 直接進 psycopg，所以不能有 `+driver`。

<br/>

> **libpq 看到的是什麼**：`postgresql+psycopg://` 不是原封不動交給 libpq。
>
> - **走 SQLAlchemy**：URL 在 SQLAlchemy 就被拆成上面的參數；psycopg 再用 `make_conninfo()` 組成 `key=value` 字串交給 libpq（psycopg 3.3.8 `connection.py:107`）。
>     - 實測：`make_conninfo("", host="localhost", dbname="loginapi_db", user="app", password="x", port=5432)` → `'host=localhost dbname=loginapi_db user=app password=x port=5432'`
> - **走 LangGraph**：`from_conn_string("postgresql://...")` 不經 SQLAlchemy，整條 URL 直接交給 libpq 解析。
>
> libpq 從頭到尾看不到 `+psycopg`；只有直接交給 psycopg 的 URL，才需要符合 libpq 格式。

<br/>

> **兩邊的格式為什麼不同**：
>
> - **SQLAlchemy 在 driver 上一層**：同一個 PostgreSQL 可以接 `psycopg2`、`psycopg`、`asyncpg` 等 driver。
>     - 所以 URL 寫成 `dialect+driver://`：`postgresql` 決定 SQL 語法，`+psycopg` 決定 import 哪個 driver。
>     - `+driver` 是 SQLAlchemy 自己的格式，不是 PostgreSQL 標準。
> - **psycopg（libpq）本身就是 driver**：再往下就是 PostgreSQL，沒有 driver 可選，直接照 libpq 的 URI 規格解析。
>     - 這個規格只接受 `postgresql://` 和 `postgres://`；傳 `postgresql+psycopg://` 會出錯，見 <u>Section 3.3</u>。

<br/>

> **為什麼 driver 可以互換**：它們都遵守 **DB-API**（PEP 249），提供同樣的 `connect()`、`cursor()`、`execute()`。SQLAlchemy 只呼叫這套共同介面。

---
#### 📌 SQLAlchemy 怎麼處理 URL?
- 它會先把 URL 拆成參數，再交給 driver 去連線 (已實測)

**`+psycopg`**：

```python
e = create_engine("postgresql+psycopg://app:x@localhost:5432/loginapi_db")

e.dialect.dbapi.__name__
# 'psycopg'

e.dialect.create_connect_args(e.url)[1]
# {'host': 'localhost',
#  'dbname': 'loginapi_db',
#  'user': 'app',
#  'password': 'x',
#  'port': 5432,
#  'context': <psycopg.adapt.AdaptersMap ...>}
```

**`+psycopg2`**：

```python
e = create_engine("postgresql+psycopg2://app:x@localhost:5432/loginapi_db")

e.dialect.dbapi.__name__
# 'psycopg2'

e.dialect.create_connect_args(e.url)[1]
# {'host': 'localhost',
#  'dbname': 'loginapi_db',
#  'user': 'app',
#  'password': 'x',
#  'port': 5432}
```

> 同一條 URL，`+psycopg` 和 `+psycopg2` 只差在 import 哪個模組，拆出來的參數一樣。

---

### 3.3 實測

```python
conninfo_to_dict("postgresql+psycopg://app:x@localhost:5432/loginapi_db")
# ProgrammingError - missing "=" after "postgresql+psycopg://app:x@localhost:5432/loginapi_db"
#                    in connection info string
```

- libpq 看到不認識的 scheme，就把整個字串當成 `key=value` 格式解析，所以錯誤訊息說的是缺少 `=`，不是 scheme 錯。

SQLAlchemy 2.1.8 各寫法實際選用的 driver：

| URL 開頭 | `engine.dialect.driver` | pool 類別 |
|---|---|---|
| `postgresql://` | `psycopg` | `QueuePool` |
| `postgresql+psycopg://` | `psycopg` | `QueuePool` |
| `postgresql+psycopg2://` | `psycopg2` | `QueuePool` |
| `postgresql+asyncpg://`（`create_async_engine`） | `asyncpg` | `AsyncAdaptedQueuePool` |

<br/>

> **這些 URL 會直接送到 PostgreSQL 嗎**：不會。任何連線 URL（包括 `postgresql://`）都只在 client 端被讀。
>
> ```
> postgresql+psycopg://...   → SQLAlchemy 拆成參數 → psycopg  → libpq        → 網路 → PostgreSQL
> postgresql+psycopg2://...  → SQLAlchemy 拆成參數 → psycopg2 → libpq        → 網路 → PostgreSQL
> postgresql+asyncpg://...   → SQLAlchemy 拆成參數 → asyncpg（自己實作協定） → 網路 → PostgreSQL
> ```
>
> - **SQLAlchemy**：讀掉 `+driver` 決定 import 哪個模組，其餘拆成 `host`、`dbname`、`user` 等參數（實測，見 <u>Section 3.2</u>）。
> - **driver**：拿參數真正連線；psycopg / psycopg2 交給 libpq，asyncpg 自己連。
> - **server 收到的**（引自 PostgreSQL protocol 文件，未實測）：
>     - `host`、`port` 只給 client 決定連去哪台機器，不會送給 server。
>     - 連上後 client 送一個 startup message，只有 `user`、`database` 等參數，不是 URL 字串。
>     - 密碼在之後的認證步驟才送出。
>
> 所以 server 不知道你寫的是 `postgresql+psycopg://` 還是 `postgresql://`；scheme 和 `+driver` 的規則全是 client 端的事。

<br/>

> [!note] 和常見說法的差異
> 常見說法（以及 SQLAlchemy 2.0 的文件）是「`postgresql://` 預設用 psycopg2」。在 SQLAlchemy 2.1.8 實測，預設已經是 `psycopg`。如果環境裡只裝了 psycopg2，升級到 2.1 後，不寫 driver 的 URL 會改去 import psycopg（推論，未實測 import 失敗的情況）。保險的做法是永遠寫明 `+driver`。

---

### 3.4 判斷流程

```mermaid
flowchart TD
    Q["這個 URL 要交給誰？"] -->|"create_engine"| S1["postgresql+psycopg://app:...@localhost/loginapi_db"]
    Q -->|"create_async_engine"| S2["postgresql+asyncpg:// 或 postgresql+psycopg://"]
    Q -->|"psycopg.connect / AsyncPostgresSaver.from_conn_string"| S3["postgresql://app:...@localhost/loginapi_db"]
    Q -->|"asyncpg.connect"| S4["postgresql:// 或 postgres://"]
    S3 -.->|"⚠️ 誤傳 postgresql+psycopg://"| E1["ProgrammingError：missing = after ..."]
```

- 只有 SQLAlchemy 認得 `+driver`；其他程式一律用不含 `+` 的 scheme。

---

## 4. `sslmode` (連線參數)

### 4.1 這個設定在決定什麼

`sslmode` 決定兩件事：
- 要不要加密
- 要不要驗證 server 的憑證

各個值的意思（引自 PostgreSQL 官方文件，未實測）：

| 值 | 加密 | 驗證 CA | 驗證 hostname | 備註 |
|---|---|---|---|---|
| `disable` | ❌ | ❌ | ❌ | |
| `allow` | 看 server | ❌ | ❌ | 先試不加密 |
| `prefer`（預設） | 看 server | ❌ | ❌ | 先試加密，失敗就退回不加密 |
| `require` | ✅ | ❌ | ❌ | 可能被中間人攻擊 |
| `verify-ca` | ✅ | ✅ | ❌ | |
| `verify-full` | ✅ | ✅ | ✅ | 正式環境建議 |

- `verify-ca` / `verify-full` 需要 CA 憑證，用 `sslrootcert=/path/to/ca.pem` 指定。RDS 要下載 AWS 提供的 CA bundle。
- `require` 只保證「有加密」，不保證「連到的是對的 server」。

---

### 4.2 ⚠️ SQLAlchemy + asyncpg 不認得 `sslmode`

`sslmode` 是 libpq 的參數。asyncpg 不用 libpq，它的 `connect()` 用的是 `ssl=` 參數。

實測（離線）：SQLAlchemy 2.1.8 的 asyncpg dialect 會把 URL 上的 `?sslmode=require` 原封不動轉成 keyword argument：

```python
create_async_engine("postgresql+asyncpg://u:p@h/db?sslmode=require")
# dialect.create_connect_args() -> {'host': 'h', 'database': 'db', 'user': 'u',
#                                    'password': 'p', 'sslmode': 'require'}

await asyncpg.connect("postgresql://u:p@127.0.0.1:1/db", sslmode="require")
# TypeError - connect() got an unexpected keyword argument 'sslmode'
```

- 修法：SQLAlchemy + asyncpg 的 URL 寫 `?ssl=require`（引自 SQLAlchemy 文件，未實測連線）。
- asyncpg 自己解析 DSN 字串時認得 `sslmode`（引自 asyncpg 文件，未實測），所以 `asyncpg.connect("postgresql://...?sslmode=require")` 沒問題。只有經過 SQLAlchemy 時會出錯。

---

## 5. 其他常用參數

這些參數都放在 query string 裡。以下引自 libpq 文件，未實測：

| 參數 | 用途 | 例子 |
|---|---|---|
| `connect_timeout` | 建立連線最多等幾秒 | `connect_timeout=5` |
| `application_name` | 顯示在 `pg_stat_activity.application_name`，方便追是哪個 app 的連線 | `application_name=loginapi` |
| `options` | 連線建立時就設定 session 參數 | `options=-c%20timezone%3DUTC` |
| `keepalives_idle` | TCP 閒置幾秒後開始送 keepalive | `keepalives_idle=30` |

- `options` 的用法和「為什麼要在連線時就固定」見 [../concept/01-connections-and-sessions/03-connection-pooling.md](../concept/01-connections-and-sessions/03-connection-pooling.md) <u>Section 4</u>。
- keepalive 和閒置連線被切斷的關係見 [05-stale-singleton-connection.md](05-stale-singleton-connection.md) <u>Section 4.3</u>。

---

## Self-Test

1. 密碼是 `S3cr@t#9`，直接拼成 `postgresql://app:S3cr@t#9@localhost:5432/loginapi_db`，libpq 會解析出什麼？會在什麼時候報錯？
2. 為什麼 `AsyncPostgresSaver.from_conn_string("postgresql+psycopg://...")` 會失敗？錯誤訊息長什麼樣子？
3. SQLAlchemy 2.1 裡，`create_engine("postgresql://...")` 用的是哪個 driver？
4. `sslmode=require` 和 `sslmode=verify-full` 差在哪？
5. 用 `create_async_engine("postgresql+asyncpg://...?sslmode=require")` 會怎樣？要怎麼改？

<details>
<summary>答案</summary>

1. password 是 `S3cr`，host 是 `t#9@localhost`。解析時不報錯，要等到連線時才失敗，而且錯誤看起來像 host 找不到。修法是用 `quote_plus()` 或 `URL.create()`。
2. `from_conn_string()` 直接把字串交給 `psycopg.AsyncConnection.connect()`，libpq 不認得 `+psycopg`，就把整串當 `key=value` 解析，報 `missing "=" after "postgresql+psycopg://..." in connection info string`。
3. `psycopg`（psycopg 3）。實測 `engine.dialect.driver == "psycopg"`，和 SQLAlchemy 2.0 時代「預設 psycopg2」的說法不同。
4. `require` 只加密、不驗證憑證，可能被中間人攻擊；`verify-full` 會驗證 CA 和 hostname。
5. SQLAlchemy 把 `sslmode` 原封不動傳給 `asyncpg.connect()`，得到 `TypeError: connect() got an unexpected keyword argument 'sslmode'`。改成 `?ssl=require`。

</details>
