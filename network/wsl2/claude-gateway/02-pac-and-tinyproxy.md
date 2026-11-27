---
title: "PAC 檔、tinyproxy 與 PAC server 的 systemd 化"
aliases: ["proxy.pac", "tinyproxy 設定", "claude-pac.service"]
tags: [network, wsl2, pac, tinyproxy, systemd]
created: 2026-11-27
related:
  - "[[01-architecture]]"
  - "[[03-claude-code-cli-proxy]]"
  - "[[04-troubleshooting]]"
---

# PAC 檔、tinyproxy 與 PAC server 的 systemd 化

> [!info] 查證
> - 查證日期：2026-11-27
> - 環境同 [01-architecture.md](01-architecture.md)：WSL 2.7.13.0（NAT 模式）、Ubuntu 26.04、tinyproxy 1.11.3、Python 3.14.4
> - `~` = `/home/jasonltz1207`

**TL;DR**
- `proxy.pac` 只把 `claude.ai`、`claude.com`、`anthropic.com`、`claudeusercontent.com`（含子網域）交給 `PROXY 127.0.0.1:8888`，其他一律 `DIRECT`。
- tinyproxy **用套件預設 config 就夠了**。一開始加的 `Listen 0.0.0.0` 和 `Allow 172.16.0.0/12` 都是多餘的，後來已還原。
- 改了 config 卻**沒有重啟**，所以那兩行其實從來沒生效過。這反過來證明了預設 config 就能用（<u>Section 2.2</u>）。
- PAC server 一停，Windows 就讀不到 PAC，Claude 流量會**靜靜退回 DIRECT**（推論）。所以改用 systemd 管理，並設 `Restart=always`（<u>Section 3</u>）。

---

## 1. PAC 檔

### 1.1 這個檔在決定什麼

Windows 每次連線前，會呼叫 PAC 裡的 `FindProxyForURL(url, host)`。函式的回傳值決定這個連線怎麼走：

- `"PROXY 127.0.0.1:8888"`：交給 tinyproxy
- `"DIRECT"`：直連

---
### 1.2 內容（`~/claude-gateway/pac/proxy.pac`）

```javascript
// PAC for Claude desktop via WSL2 VPN.
// Only Claude/Anthropic domains go through tinyproxy; everything else DIRECT.
function FindProxyForURL(url, host) {
  var claudeDomains = [
    "claude.ai",
    "claude.com",
    "anthropic.com",
    "claudeusercontent.com"
  ];
  host = host.toLowerCase();
  for (var i = 0; i < claudeDomains.length; i++) {
    var d = claudeDomains[i];
    if (host === d || dnsDomainIs(host, "." + d)) {
      return "PROXY 127.0.0.1:8888";
    }
  }
  return "DIRECT";
}
```

---
### 1.3 圖解：比對邏輯

```mermaid
flowchart TD
    A["host"] --> B{"完全等於 claude.ai？"}
    B -->|"是：claude.ai"| P["PROXY 127.0.0.1:8888"]
    B -->|"否"| C{"結尾是 .claude.ai？"}
    C -->|"是：api.claude.ai"| P
    C -->|"否：evilclaude.ai"| N["DIRECT"]
    C -->|"否：www.google.com"| N
```

- `dnsDomainIs(host, ".claude.ai")` 比的是字尾。前面加 `.` 是為了不讓 `evilclaude.ai` 被誤判成 Claude 的網域。
- 光靠字尾比對，會漏掉 `claude.ai` 本身（它不以 `.claude.ai` 結尾），所以要多加一個 `host === d`。
- 4 個網域都套用同一套規則。圖裡只畫 `claude.ai`。

---
### 1.4 細節

- **沒有 fallback**：回傳值是 `"PROXY 127.0.0.1:8888"`，沒有寫 `; DIRECT`。tinyproxy 掛掉時 Claude 會直接連不上，不會偷偷改走直連。這樣是刻意的。
- **MIME type**（實測）：`python3 -c "import mimetypes;print(mimetypes.guess_type('x.pac'))"` 印出 `('application/x-ns-proxy-autoconfig', None)`，Python 的 `http.server` 會回正確的 Content-Type。
- **行尾**：LF（`cat -A` 確認），Windows 讀得了。

---

## 2. tinyproxy

### 2.1 這個設定在決定什麼

tinyproxy 是 HTTP proxy。對 HTTPS 流量，它只處理 `CONNECT host:443` 這一步：

- 開一條 TCP 到目標主機。
- 之後的 TLS 原封不動轉送，tinyproxy 看不到內容。
- 這條 TCP 照 WSL 的路由表走 `tun0`，所以會經 VPN 出去。

會用到的設定（套件預設）：

```text
User tinyproxy
Group tinyproxy
Port 8888
Timeout 600
LogFile "/var/log/tinyproxy/tinyproxy.log"
MaxClients 100
Allow 127.0.0.1
Allow ::1
```

- 預設沒有 `Listen`：tinyproxy 會 listen 所有介面（`0.0.0.0:8888` 和 `[::]:8888`）。
- `Allow` 才是存取控制：只放行從本機來的連線。
- `ConnectPort` 全部被註解掉：允許 CONNECT 到任何 port。只有本機能用時影響不大，想收緊可以加上 `ConnectPort 443`。

---
### 2.2 實測：改了 config 卻沒生效

一開始以為 Windows 是從 WSL 的虛擬網路連進來的（`172.x`），所以在 config 加了兩行：

```diff
 Port 8888
+Listen 0.0.0.0
 ...
 Allow 127.0.0.1
 Allow ::1
+Allow 172.16.0.0/12
```

檢查時間點：

```text
ActiveEnterTimestamp=Fri 2026-11-27 09:36:45 CST     # tinyproxy 啟動時間
2026-11-27 09:37:29 /etc/tinyproxy/tinyproxy.conf    # config 修改時間
```

```mermaid
sequenceDiagram
    participant T as tinyproxy
    participant C as tinyproxy.conf
    participant W as Windows curl.exe
    Note over T: 09:36:45 啟動，讀到預設 config
    C->>C: 09:37:29 加了 Listen 和 Allow 172.16.0.0/12
    Note over T: 沒有 restart，新的兩行沒被讀到
    W->>T: 09:43 經 127.0.0.1:8888 連進來
    T-->>W: 成功，來源是 127.0.0.1
    Note over T: 09:59:29 還原 config 後 restart
```

- 用預設 config 跑了 20 多分鐘，Windows 一直連得上。
- 所以 `Allow 172.16.0.0/12` 從來沒派上用場。Windows 走 localhost forwarding，來源就是 `127.0.0.1`（見 [01-architecture.md](01-architecture.md) <u>Section 2.3</u>）。
- `172.16.0.0/12` 包含 Docker 等 NAT 網段，加了只會擴大誰能用這個 proxy。

> tinyproxy 讀 config 只發生在啟動時。改完一定要 `sudo systemctl restart tinyproxy`，用 `ActiveEnterTimestamp` 對照 config 的 mtime 就能確認有沒有生效。

---
### 2.3 怎麼設定（最終做法）

```bash
sudo cp /etc/tinyproxy/tinyproxy.conf.bak-20261127 /etc/tinyproxy/tinyproxy.conf
sudo systemctl restart tinyproxy
```

- `.bak-20261127` 的 mtime 是 `2022-06-06`。它是用 `cp -p` 保留了原檔時間的備份，內容就是套件原本的 config。
- 還原後用 `diff` 比對沒有差異，`ActiveEnterTimestamp` 變成 `09:59:29`。

---

## 3. PAC server

### 3.1 為什麼要一直在跑

```mermaid
flowchart LR
    A["Claude 桌面版要連 claude.ai"] --> B{"讀得到 127.0.0.1:8000/proxy.pac？"}
    B -->|"讀得到"| C["PROXY 127.0.0.1:8888，經 VPN"]
    B -->|"讀不到：WSL 沒開，或 server 掛了"| D["推論：退回 DIRECT，出口 home-ip"]
    D --> E["403，而且不會報 proxy 錯誤"]
```

- Windows 不是只讀一次 PAC。`/tmp/pac.log` 在 09:43:23–09:43:25 之間就有 5 次讀取（實測）。
- 讀不到時 Windows 不會報錯，這才是危險的地方。「會退回 DIRECT」是推論，沒有實測。

---
### 3.2 怎麼設定

`~/claude-gateway/pac-server.sh`：

```bash
#!/usr/bin/env bash
cd "$HOME/claude-gateway/pac" || exit 1
exec python3 -m http.server 8000 --bind 127.0.0.1
```

- `cd` 到 `pac/`：`http.server` 會把目前目錄整個公開出去，所以只讓它看得到 `pac/` 裡的檔案。
- `exec`：讓 python 直接取代 bash process，systemd 才追得到正確的 PID，收到 stop 訊號時也會直接送給 python。
- `--bind 127.0.0.1`：原本是 `0.0.0.0`，改掉的理由和 <u>Section 2.2</u> 一樣。

`/etc/systemd/system/claude-pac.service`：

```ini
[Unit]
Description=PAC file server for Claude gateway
After=network.target

[Service]
Type=simple
User=jasonltz1207
ExecStart=/home/jasonltz1207/claude-gateway/pac-server.sh
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
```

| 設定 | 作用 |
|---|---|
| `After=network.target` | 網路起來之後才啟動 |
| `User=jasonltz1207` | 用一般帳號跑，不用 root；systemd 會一併設好 `$HOME`，腳本裡的 `cd "$HOME/..."` 才找得到路徑 |
| `Restart=always` + `RestartSec=2` | 不論怎麼結束，2 秒後都會重啟 |
| `WantedBy=multi-user.target` | `enable` 後開機自動啟動 |

安裝：

```bash
pkill -u jasonltz1207 -f 'http.server 8000'   # 先停掉手動跑的那一個
sudo install -m 644 claude-pac.service /etc/systemd/system/claude-pac.service
sudo systemctl daemon-reload
sudo systemctl enable --now claude-pac.service
```

---
### 3.3 實測

```text
$ ss -ltnp | grep -E ':8000|:8888'
LISTEN 0  1024      0.0.0.0:8888  0.0.0.0:*
LISTEN 0  5       127.0.0.1:8000  0.0.0.0:*  users:(("python3",pid=3293,fd=3))
LISTEN 0  1024         [::]:8888     [::]:*
```

Windows 端讀 PAC：

```text
> curl.exe -s -o NUL -w "PAC from Windows: %{http_code}\n" http://127.0.0.1:8000/proxy.pac
PAC from Windows: 200
```

- 只 bind `127.0.0.1`，Windows 一樣讀得到。localhost forwarding 會把流量轉到 VM 的 loopback。

自動重啟測試：

```text
$ kill 3293; sleep 3; systemctl show claude-pac -p MainPID -p NRestarts
MainPID=3393
NRestarts=1
PAC after kill: 200
```

---
### 3.4 常用指令與限制

```bash
systemctl status claude-pac
journalctl -u claude-pac -f                 # PAC server 的 log 改進 journal，不再寫 /tmp/pac.log
sudo systemctl disable --now claude-pac     # 停用並取消開機自啟
```

- systemd 只在 WSL VM 開機時啟動服務，Windows 開機時不會自動開 WSL（見 [01-architecture.md](01-architecture.md) <u>Section 3.2</u>）。
- 另一個做法是把 `AutoConfigURL` 設成 `file://`，就不需要 server。但 Windows 10/11 預設已不支援 `file://` 的 PAC，Electron app 認不認也不確定（推論，未實測），所以沒有採用。
