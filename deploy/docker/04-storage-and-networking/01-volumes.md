---
title: Volume：Docker 管理的獨立硬碟
aliases: [named volume, docker volume]
tags: [docker, volume, persistence]
created: 2026-08-04
related: ["[[02-bind-mounts]]", "[[03-what-to-store]]", "[[02-engine-architecture]]", "[[01-compose-file]]"]
updated: 2026-12-20
---
# Volume：Docker 管理的獨立硬碟

## 0. Big Picture

> 本節的圖未實測，查證日期 2026-11-05：路徑與自動建立規則引自官方文件與 <u>Section 2</u>、<u>Section 2.2</u>。

1 -> **兩種 mount：資料都是雙向同步**

>`bind mount:` 我指定的 host 路徑 → container 的資料夾（不複製，直接蓋住）
>
>`named volume:` 一個名字，實際位置由 Docker 管（Docker Desktop 上在 docker-desktop distro 裡）→ container 的資料夾（空的時候先複製 image 的內容）

同一個 `my-agent` image，log 寫到 container 的 `/app/logs`，分別用 volume 和 bind mount 接出來：

```mermaid
flowchart LR
    subgraph D["Docker 管理的區域（Windows 上在 docker-desktop distro 裡）"]
        V["volume agent_log：/var/lib/docker/volumes/agent_log/_data"]
    end
    subgraph H["host：你的專案資料夾"]
        B["./logs"]
    end
    subgraph C1["container A（my-agent）"]
        T1["/app/logs"]
    end
    subgraph C2["container B（my-agent）"]
        T2["/app/logs"]
    end
    V <-->|"volume：-v agent_log:/app/logs"| T1
    B <-->|"bind mount：-v $(pwd)/logs:/app/logs"| T2
```

- 兩條線都是雙向：container 寫進 `/app/logs` 的檔案會出現在另一端，另一端改了 container 也立刻看得到。
- 差別在左邊：volume 只寫名字 `agent_log`，位置由 Docker 決定；bind mount 寫的是 host 路徑，自己管理，見 [02-bind-mounts.md](02-bind-mounts.md)。
- Container 刪掉後，`agent_log` 和 `./logs` 都還在。

---
2 -> **建立 volume 的兩種做法：最後是同一個 `agent_log`**

```mermaid
flowchart TD
    subgraph M1["做法 1：先 create，再掛載"]
        A1["docker volume create agent_log"]
        A2["docker run -d -v agent_log:/app/logs my-agent"]
    end
    subgraph M2["做法 2：直接 run，Docker 自動建立"]
        B1["docker run -d -v agent_log:/app/logs my-agent"] --> B2{"agent_log 已存在？"}
    end
    A1 -->|"建立空的 volume"| V["volume agent_log（driver: local）"]
    B2 -->|"否：自動建立"| V
    B2 -->|"是：沿用舊資料"| V
    A2 -->|"已存在，直接掛"| V
    V -->|"mount"| T["my-agent 的 /app/logs"]
    X["Compose 寫 external: true，但沒先 create"] -->|"❌ docker compose up 報錯"| V
```

- 做法 1、做法 2 最後得到的 `agent_log` 一樣；日常用做法 2 就夠了。
- 要指定 driver（例如 NFS）或 Compose 用 `external: true` 時，才一定要走做法 1，見 <u>Section 2.2</u>。

---
## 1. 為什麼需要

Container 本質上是短暫的（transient）。

- Container 被刪除（`docker rm`）或崩潰時，它存活期間產生的所有新檔案、資料庫紀錄、log 都會立刻消失。

兩種保存策略：
- **Volume**：Docker 管理的獨立硬碟 → 正式環境、資料庫首選（本篇）
- **Bind Mount**：實體路徑直接對綁 → 本地開發、熱重載首選，見 [02-bind-mounts.md](02-bind-mounts.md)

什麼資料該放 volume、code 為什麼不該放，見 [03-what-to-store.md](03-what-to-store.md)。

---
## 2. Volume：Docker 管理的獨立硬碟

Volume 是由 `Docker engine 全面接管`的一塊專屬儲存空間。

- **特點**：非 Docker 的應用程式（例如本機的檔案總管）很難直接改動這塊區域，只有 Docker container 可以安全地讀寫它。
- **最佳場景（Production）**：掛載正式環境的資料庫（PostgreSQL、MySQL）或 Redis。
    - 安全、效能高、完全由 Docker 管理，容易備份與轉移。

<br/>

> **Windows（Docker Desktop + WSL2）上 volume 存在哪裡**（推論，未實測，查證日期 2026-11-04）：
>
> 存在 Docker Desktop 自己的 distro，不是你的 Ubuntu：
>
> ```text
> Windows
> └── WSL2
>     ├── Ubuntu            ← 你平常用的，這裡找不到 volume
>     └── docker-desktop    ← Docker Desktop 自己建的，volume 在這裡
>             └── /var/lib/docker/volumes/db_data/_data
> ```
>
> - Docker Desktop 安裝時會自己建立一個 distro，專門跑 Docker engine。你在 Ubuntu 裡執行的 `docker` 指令只是 client，會把請求送到那個 distro 裡的 daemon，見 [../01-fundamentals/02-engine-architecture.md](../01-fundamentals/02-engine-architecture.md)。
> - 所以在 Ubuntu 裡執行 `ls /var/lib/docker/volumes`，會找不到東西，或者看到的是空的。
> - 如果不是用 Docker Desktop，而是直接在 Ubuntu 裡安裝 Docker engine，volume 就在 Ubuntu 的 `/var/lib/docker/volumes/` 裡。

---
### 2.1 例子：用 volume 掛載資料庫資料

```bash
$ docker run -d \
  --name my-db \
  --mount type=volume,source=db_data,target=/var/lib/postgresql/data \
  postgres:latest
```

- **`type=volume`**：告訴 Docker 要用 Docker 管理的專屬 volume。
- **`source=db_data`**：這個 volume 的名字叫 `db_data`。Docker 發現它不存在時會自動建立。
- **`target=...`**：container 內資料庫儲存資料的官方路徑。

> 就算 `my-db` container 明天被砍了，只要 `db_data` 還在，下一個新 container 掛載它，所有使用者資料依然完好。

---
### 2.2 Create volume 的方式

> 本節引自官方文件，未實測，查證日期 2026-11-05。

不一定。兩種做法結果一樣：

**做法 1：先 create Named Volume，再掛載**

```bash
docker volume create agent_log #  => created => in /var/lib/docker/volumes/agent_log/_data
docker run -d -v agent_log:/app/logs my-agent
```

**做法 2：直接掛載，Docker 自動建立**

```bash
docker run -d -v agent_log:/app/logs my-agent
# agent_log 不存在 → Docker 自動建立，再掛上去
```

- 兩種做法最後都得到一個叫 `agent_log` 的 named volume，內容和位置都一樣。
- 日常用做法 2 就夠了；<u>Section 2.1</u> 的 `db_data` 就是這樣自動建立的。

**一定要先 create 的情況**：
- 要指定 driver 或選項時，例如把 volume 放到 NFS；自動建立的 volume 只能用預設設定。
- Compose 寫了 `external: true` 時：等於告訴 Compose「這個 volume 我自己管，你不要建立」。事先沒有 create，`docker compose up` 會報錯。

> Compose 也一樣：top-level 寫了 `db_data:`，`docker compose up` 時就會自動建立，不用先手動 create（<u>Section 2.4</u>）。

<u>Section 2.1</u> 的 `--mount` 和這裡的 `-v` 兩種寫法有什麼差別，見 [02-bind-mounts.md](02-bind-mounts.md) <u>Section 2</u>。

---
### 2.3 用 CLI 管理 volume

```bash
# 1. 手動建立一個名為 agent_log 的專屬資料卷
$ docker volume create agent_log

# 2. 列出目前這台電腦上所有由 Docker 託管的 Volumes 列表
$ docker volume ls
DRIVER    VOLUME NAME
local     db_data
local     agent_log

# 3. 查看某一個 Volume 的詳細資訊（包含它隱藏在你實體硬碟的哪個真實路徑）
$ docker volume inspect agent_log

# 4. 刪除一個不再使用的 Volume（注意：如果還有容器連著它，會拒絕刪除）
$ docker volume rm agent_log

# 5. 一鍵大掃除：刪除所有目前「沒有被任何容器使用」的孤兒 Volumes（清理硬碟空間大絕招）
$ docker volume prune
```

> 想知道 volume 在 host 上的確切路徑，用 `docker volume inspect <你的Volume名稱>`。

---
### 2.4 Compose 裡的 volume

> 本節 Compose 的命名與宣告規則引自官方文件，未實測，查證日期 2026-11-04。

延續 <u>Section 2.1</u> 的 `db_data`，改寫成 Compose（專案資料夾叫 `my-agent`）：

```yaml
services:
  my-postgres-db:
    image: postgres:latest
    volumes:                               # service 底下：這個 container 要掛什麼（list）
      - db_data:/var/lib/postgresql/data

volumes:                                   # top-level：宣告 named volume 存在（map）
  db_data:
```

下面依序看：① 兩個 `volumes:` → ② 冒號兩邊 → ③ 實際名稱的前綴 → ④ `docker compose up` 實際做了什麼。

---
**① 兩個 `volumes:`：一個建立、一個使用**

| 位置 | 格式 | 做什麼 | 等於 CLI 的 |
|---|---|---|---|
| top-level `volumes:` | map（`db_data:`） | 建立一個叫 `db_data` 的 volume | `docker volume create db_data` |
| service 底下的 `volumes:` | list（`- db_data:/...`） | 把它掛到這個 container 的某個路徑 | `docker run -v db_data:/var/lib/postgresql/data ...` |

- 用 CLI 也一樣分兩步：先有 volume（<u>Section 2.2</u>），再掛到 container 上（<u>Section 2.1</u>）。Compose 只是把兩步寫在同一個檔案裡。
- 只要用到 named volume，就算只有一個 service 用，也**必須**在 top-level 宣告，否則 Compose 會報 undefined volume 的錯誤。
- Top-level 宣告的規則見 [../05-compose/01-compose-file.md](../05-compose/01-compose-file.md) <u>Section 3.3</u>。

---
**② 冒號兩邊：左邊是名稱，右邊是 container 路徑**

這裡說的是 service 底下 `volumes:` 的那一行：

```yaml
services:
  my-postgres-db:
    volumes:
      - db_data:/var/lib/postgresql/data
      # └──┬──┘ └──────────┬───────────┘
      #   左邊            右邊
```

- **左邊 `db_data`**：volume 名稱，不是 host 上的路徑；實際放在哪裡由 Docker 決定。
- **右邊 `/var/lib/postgresql/data`**：container 內的路徑，volume 被掛載（mount）到這裡。

> 左邊寫路徑，就變成 bind mount：
>
> ```yaml
> - db_data:/var/lib/postgresql/data   # named volume：Docker 決定放哪，見 Section 3
> - ./data:/var/lib/postgresql/data    # bind mount：host 上的 ./data，見 02-bind-mounts.md
> ```
>
> - Compose 的判斷規則：左邊以 `/`、`./`、`../`、`~` 開頭是 bind mount，否則當成 named volume。
> - Bind mount 見 [02-bind-mounts.md](02-bind-mounts.md)；named volume 見 <u>Section 3</u>。

---
**③ 實際的 volume 名稱多了專案前綴**

```bash
$ docker volume ls
DRIVER    VOLUME NAME
local     my-agent_db_data
```

- Compose 會在 volume 名稱前加上專案名稱（預設是資料夾名稱）：`db_data` → `my-agent_db_data`（輸出為示意）。
- 所以 host 上的路徑是 `/var/lib/docker/volumes/my-agent_db_data/_data`。
    - Windows 上這是 Docker Desktop VM 內的路徑，見 <u>Section 2</u> 的補充。
- 用 `docker run` 建的 volume（<u>Section 2.1</u>）沒有前綴，就叫 `db_data`。

> 在 yaml 寫 `db_data`，`docker volume ls` 卻找不到同名的 volume，通常就是因為這個前綴。

---
### 2.5 Non-root user 寫得進 volume 嗎：看 image 裡那個目錄的擁有者

> [!note] 查證
> 實測日期 2026-12-20，Docker 29.6.2（Docker Desktop on Windows，WSL2），image `alpine:3.21`。原生 Linux 上的 bind mount 沒有實測。

Container 改用 non-root user 執行時（[../06-production/04-security-hardening.md](../06-production/04-security-hardening.md) <u>Section 1</u>），它只能寫自己擁有的目錄。

Named volume 第一次建立、還是空的時候，Docker 會把 image 裡那個目錄的內容**連同擁有者和權限**一起複製進去（內容的部分見 [03-what-to-store.md](03-what-to-store.md) <u>Section 1.2</u>）。所以要在 Dockerfile 先建好目錄並 `chown`：

```dockerfile
FROM alpine:3.21
RUN addgroup -g 10001 app && adduser -D -u 10001 -G app app \
    && mkdir -p /app/chroma_data && chown app:app /app/chroma_data
USER app
```

用 uid 10001 執行，對三種掛載各寫一個檔案：

```text
### A: named volume，掛在 image 裡已 chown 的目錄（-v ownerlab_chroma:/app/chroma_data）
10001
drwxr-xr-x app app
write OK

### B: named volume，掛在 image 裡沒有的目錄（-v ownerlab_other:/app/other）
10001
drwxr-xr-x root root
touch: /app/other/x.txt: Permission denied
write FAILED

### C: bind mount 一個 Windows 資料夾（-v <lab>\hostdir:/app/chroma_data）
10001
drwxrwxrwx root root
write OK
```

- **A**：volume 沿用了 image 裡 `app:app` 的擁有者，寫得進去。
- **B**：image 裡沒有這個目錄，volume 的根目錄屬於 `root`，non-root user **寫不進去**，而且 container 照樣會啟動，要到寫檔時才報錯。
- **C**：Docker Desktop 把 Windows 資料夾掛成 `root` 擁有、權限 `777`，所以寫得進去。

> [!note] 和常見說法的差異
> 常見說法是「bind mount 沿用 host 的擁有者，container user 可能寫不進去」。在 Docker Desktop + Windows 的資料夾上不成立（上面的 C）。原生 Linux 上，bind mount 顯示的是 host 檔案真正的 uid，這時 uid 10001 才可能寫不進去（推論，未實測）。

> named volume 要給 non-root user 寫，先在 image 裡建好那個目錄並 `chown`；volume 只在第一次建立時沿用，之後改 Dockerfile 不會影響已經存在的 volume（推論：依「有內容就不再複製」的規則）。

---
## 3. Named Volume & Anonymous Volume

> 本節引自官方文件，未實測，查證日期 2026-11-04。

Named volume 就是**自己取了名字的 volume**，<u>Section 2</u> 的 `db_data` 就是。

和它相對的是 **anonymous volume（匿名 volume）**：沒有取名字，Docker 自動給一個隨機 hash 當名字。

```bash
# named volume：名字是 db_data
docker run -v db_data:/var/lib/postgresql/data postgres

# anonymous volume：只寫 container 路徑，沒有名字
docker run -v /var/lib/postgresql/data postgres
```

`docker volume ls` 看起來像這樣（示意）：

```text
DRIVER    VOLUME NAME
local     db_data              ← named
local     3f9a1c7e2b...        ← anonymous（64 碼 hash）
```

| | named volume | anonymous volume |
|---|---|---|
| 名字 | 自己取，例如 `db_data` | Docker 隨機產生的 hash |
| 下一個 container 能不能重用 | 可以，寫同一個名字就好 | 很難，要先查出那串 hash |
| `docker run --rm` 結束時 | 保留 | 跟著 container 一起刪掉 |
| 適合 | 資料庫等要保留的資料 | 暫時的資料 |

**不小心產生 anonymous volume 的常見情況**：
- 很多官方 image 的 Dockerfile 寫了 `VOLUME` 指令，例如 `postgres` image 宣告了 `VOLUME /var/lib/postgresql/data`。
- `docker run postgres` 沒加 `-v` 時，Docker 會自動建一個 anonymous volume 存資料。
- 每跑一次就多一個，`docker volume ls` 堆滿 hash；這也是 `docker volume prune`（<u>Section 2.3</u>）常能清出大量空間的原因。

> `三種 mount`：named volume（有名字，Docker 管）、anonymous volume（沒名字，Docker 管）、bind mount（host 路徑，自己管）。

---
### 3.1 例子: Compose 裡的 named volume

> **回顧 <u>Section 2.4</u>**：named volume 在 Compose 要寫兩處，service 底下掛載、top-level 宣告：
>
> ```yaml
> services:
>   my-postgres-db:
>     image: postgres:latest
>     volumes:                               # service 底下：這個 container 要掛什麼（list）
>       - db_data:/var/lib/postgresql/data
>
> volumes:                                   # top-level：宣告 named volume 存在（map）
>   db_data:
> ```

---
### 3.2 例子：Compose 裡的 anonymous volume

同一個 `my-postgres-db`，冒號左邊不寫名字，只寫 container 路徑：

```yaml
services:
  my-postgres-db:
    image: postgres:latest
    volumes:
      - /var/lib/postgresql/data            # 沒有名字，也不用 top-level 宣告
```

- **不用 top-level 宣告**：沒有名字，就沒有東西可宣告；和 <u>Section 3.1</u> 的 named volume 寫法比，少了 top-level 那一段。
- **`docker compose up` 重建 container 時**：Compose 會沿用上一個 container 的 anonymous volume，資料不會馬上消失。
- **`docker compose down` 之後再 `up`**：會建立一個新的 anonymous volume，舊資料找不回來，只剩 `docker volume ls` 裡的一串 hash。

```mermaid
flowchart LR
    U1["第 1 次 up"] --> A1["anonymous volume 3f9a...（存了資料）"]
    U2["改設定後再 up（重建 container）"] -->|"沿用"| A1
    D["down 之後再 up"] -->|"建新的"| A2["anonymous volume 8c2d...（空的）"]
    A1 -.->|"⚠️ 還在硬碟上，但沒有 container 用它"| O["孤兒 volume"]
```

- 重建 container 會沿用舊的 volume；`down` 之後就換成新的空 volume。
- 舊的 volume 不會被自動刪除，只是變成孤兒，要靠 `docker volume prune`（<u>Section 2.3</u>）清掉。

**適合**：暫時性的資料，例如 [02-bind-mounts.md](02-bind-mounts.md) <u>Section 1.4</u> 用來保護 `.venv` 的 `- /app/.venv/`。

> [!warning] 資料庫不要用 anonymous volume
> `docker compose down` 再 `up` 之後，資料庫看起來像被清空了；資料其實還在舊的孤兒 volume 裡，但 Compose 不會再掛它。要長期保留的資料，用 <u>Section 3.1</u> 的 named volume。
