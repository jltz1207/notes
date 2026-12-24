---
title: Container 檢查與診斷
aliases: [docker logs, docker inspect, docker stats]
tags: [docker, cli, container, debugging]
created: 2026-08-04
related: ["[[05-resources-and-logging]]", "[[02-container-lifecycle]]"]
updated: 2026-10-29
---
# Container 檢查與診斷

## 1. 觀察：`docker ps` / `docker logs`

### 1.1 `docker ps`

- **`docker ps`**：列出正在執行的 container，可以查到 Container ID、名稱、對應的 port。
- **`docker ps -a`**：列出所有 container（`-a` 代表 all），包含已停止（Exited）的。

---
### 1.2 `docker logs <my-container>`

查看 container 的 log，也就是程式印在螢幕上的 `console.log` 或 `print` 內容。Debug 必備。

```bash
$ docker logs -f my-container
```

- **`-f`（follow）**：即時追蹤 log。
    - 畫面會停住，container 一有新的 log 就立刻刷出來。

> Docker 其實沒有進 container 讀 log，而是讀它在 host 上自動存的 `-json.log` 檔，見 [../06-production/05-resources-and-logging.md](../06-production/05-resources-and-logging.md) <u>Section 2</u>。

---
## 2. 細部檢查：`docker inspect`

```bash
docker inspect <container-name_or_id>
```

針對某個 image 或 container，回傳一份非常大的 JSON 報告（通常好幾百行），記錄了它的一切：
- IP 位址
- 環境變數
- 掛載的資料夾路徑
- 健康檢查狀態

輸出節錄：

```json
[
  {
    "Id": "4b23c1a99f12df38e...",
    "Created": "2026-05-21T09:14:22.123456789Z",
    "Path": "nginx",
    "Args": ["-g", "daemon off;"],
    "State": {
      "Status": "running",
      "Running": true,
      "Paused": false,
      "Restarting": false,
      "OOMKilled": false,
      "Dead": false,
      "Pid": 24890,
      "ExitCode": 0,
      "Error": "",
      "StartedAt": "2026-05-21T09:14:23.987654321Z",
      "FinishedAt": "0001-01-01T00:00:00Z"
    },
    "Image": "sha256:7b89c3d4e5f6...",
    "Name": "/my-web-server",
    "RestartCount": 0,
    "Driver": "overlay2",
    "Mounts": [
      {
        "Type": "bind",
        "Source": "/Users/pjchender/my-website",
        "Destination": "/usr/share/nginx/html",
        "Mode": "",
        "RW": true,
        "Propagation": "rprivate"
      }
    ],
    "Config": {
      "Hostname": "4b23c1a99f12",
      "Env": [
        "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "NGINX_VERSION=1.25.0"
      ],
      "Cmd": ["nginx", "-g", "daemon off;"],
      "Image": "nginx"
    },
    "NetworkSettings": {
      "Bridge": "",
      "SandboxID": "8e3c7a...",
      "Ports": {
        "80/tcp": [{ "HostIp": "0.0.0.0", "HostPort": "8080" }]
      },
      "Gateway": "172.17.0.1",
      "IPAddress": "172.17.0.2",
      "IPPrefixLen": 16,
      "MacAddress": "02:42:ac:11:00:02"
    }
  }
]
```

- `State.OOMKilled`：container 是否因超過記憶體上限被殺，見 [../06-production/05-resources-and-logging.md](../06-production/05-resources-and-logging.md) <u>Section 1</u>。
- `Mounts`：bind mount／volume 的 host 路徑（`Source`）與 container 路徑（`Destination`）。
- `NetworkSettings.Ports`：port mapping，這裡是 host `8080` → container `80/tcp`。

JSON 太長時，只看特定資訊（例如 IP）可以用 `--format` 過濾（或搭配 `grep`）：

```bash
$ docker inspect --format='{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' my-container
```

---
## 3. 即時監控：`docker top`

```bash
docker top <container-name_or_id>
```

Linux 的 `top` 用來看電腦上有哪些 process 在跑、誰最佔 CPU；`docker top` 則是從外面看某個 container 內部有哪些 process，不干擾 container。

| PID（host 上的 process ID） | USER（執行者） | TIME（執行時間） | COMMAND（正在執行的程式） |
| --- | --- | --- | --- |
| `24890` | `root` | `00:00:00` | `nginx: master process nginx -g daemon off;` |
| `24935` | `101` | `00:00:02` | `nginx: worker process` |

- 這個 Nginx container 內部開了兩個 process：一個 master、一個 worker。

---
## 4. 該用哪一個

- 想知道 container 的**設定值、IP、掛載路徑、網路配置**（靜態規格）→ `docker inspect`
- 想知道 container **現在有沒有在跑程式、是不是有程式在吃 CPU**（動態狀態）→ `docker top`
- 想看 container 內部的**所有環境變數** → 進 container 後執行 `printenv`：

```bash
docker exec -it my-container sh
printenv
```
