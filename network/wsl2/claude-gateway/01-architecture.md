---
title: "Claude 流量經 WSL2 VPN 出去：整體架構"
aliases: ["claude-gateway 架構", "WSL2 VPN gateway"]
tags: [network, wsl2, proxy, pac, tinyproxy, openvpn, claude]
created: 2026-11-27
related:
  - "[[02-pac-and-tinyproxy]]"
  - "[[03-claude-code-cli-proxy]]"
  - "[[04-troubleshooting]]"
---

# Claude 流量經 WSL2 VPN 出去：整體架構

> [!info] 查證
> - 查證日期：2026-11-27
> - Windows 11 + WSL 2.7.13.0（kernel 6.18.33.2-2），NAT 模式（沒有 `.wslconfig`）
> - Ubuntu 26.04 LTS、tinyproxy 1.11.3、OpenVPN 2.7.0、Python 3.14.4
> - curl 8.18.0（WSL）、curl 8.22.0（Windows，Schannel）、Claude Code 2.1.332
> - `<home-ip>` 代表本機直連時的香港出口 IP（`42.200.x.x`）

**TL;DR**
- 問題：從香港直連 `api.anthropic.com` 回 `403 {"type":"forbidden","message":"Request not allowed"}`。
- VPN（OpenVPN）只跑在 WSL2 裡，Windows 本身沒有 VPN。
- 解法：WSL 開 tinyproxy（`:8888`）當 HTTP proxy，再用 PAC 檔（`:8000`）讓 Windows **只把 Claude 相關網域**送進 tinyproxy，其他流量照舊直連。
- Windows 透過 WSL2 的 **localhost forwarding** 連 `127.0.0.1:8888`，WSL 端看到的來源也是 `127.0.0.1`，所以 tinyproxy 不用對外開放（<u>Section 2.3</u>）。
- 瀏覽器和桌面版讀 PAC；**Claude Code CLI 不讀 PAC**，要另外設 `HTTPS_PROXY`（見 [03-claude-code-cli-proxy.md](03-claude-code-cli-proxy.md)）。

> [!warning] 使用條款
> `Request not allowed` 通常是地區限制。用 VPN 繞過，可能違反 Anthropic 的 Supported Regions 和使用條款，帳號有被停用的風險。這篇只記錄技術做法，是否採用請自行判斷。

---

## 1. 要解決的問題

### 1.1 為什麼要注意

同一台 Windows 電腦，從兩個地方出去的 IP 不一樣：

| 從哪裡發出 | 出口 IP（實測） | 連 `api.anthropic.com/v1/models` |
|---|---|---|
| Windows 直連 | `<home-ip>` | `403 Request not allowed` |
| WSL（流量走 `tun0`） | `84.17.40.90`，VPN 重連後變成 `67.215.177.10` | `401`（已經連到，只是沒帶 key） |

- VPN client（`openvpn --config ~/vpn/cyberghost.ovpn`）跑在 WSL 裡，只改了 WSL 的路由表。
- Windows 的 app 完全不會經過這個 VPN。

> 要解決的是：**讓 Windows 上的 Claude 流量借用 WSL 的 VPN**，其他流量不受影響。

---
### 1.2 WSL 的路由長怎樣（實測）

```text
0.0.0.0/1 via 10.18.5.1 dev tun0
128.0.0.0/1 via 10.18.5.1 dev tun0
default via 172.20.16.1 dev eth0 proto kernel
67.215.176.18 via 172.20.16.1 dev eth0
```

<br/>

> **為什麼是 `0.0.0.0/1` + `128.0.0.0/1`**：
>
> - OpenVPN 不改 `default` route，改成加兩條 `/1` 合起來涵蓋整個 IPv4。
> - `/1` 比 `default`（`/0`）更精確，所以會優先被選中，所有流量都走 `tun0`。
> - `67.215.176.18` 是 VPN server 本身，必須繼續走 `eth0`，否則 tunnel 的封包會繞進 tunnel 自己。

---

## 2. 架構

### 2.1 圖解：一個請求怎麼走

```mermaid
flowchart LR
    A["Claude 桌面版 / 瀏覽器（Windows）"] -->|"① 讀 AutoConfigURL"| B["127.0.0.1:8000/proxy.pac"]
    B -->|"② host = claude.ai"| C["PROXY 127.0.0.1:8888"]
    B -->|"② host = google.com"| D["DIRECT，出口 home-ip"]
    C -->|"③ localhost forwarding"| E["tinyproxy（WSL）"]
    E -->|"④ 走 tun0"| F["VPN 出口 67.215.177.10"]
    F --> G["api.anthropic.com：401"]
    D -.->|"若 Claude 也走這條"| H["403 Request not allowed"]
```

- ② 是唯一的分流點：PAC 只把 Claude 的網域交給 proxy。
- ③ 讓 Windows 連 `127.0.0.1` 就能進到 WSL，不用知道 WSL 的 `172.20.25.54`。
- 虛線是沒走 proxy 時的結果。PAC 讀不到，或者 app 不讀 PAC 時，都會走到這裡（見 [03-claude-code-cli-proxy.md](03-claude-code-cli-proxy.md)）。

---
### 2.2 為什麼不直接設系統 proxy

Windows 有兩種設定方式：

- **`ProxyServer` + `ProxyEnable=1`**：所有流量都走 proxy。
    - WSL 一關、VPN 一斷，整台電腦就上不了網。
    - 所有網站都會經 VPN 出去，慢，也沒必要。
- **`AutoConfigURL`（PAC）**：每個 URL 由 PAC 裡的 JavaScript 決定要不要走 proxy。
    - 只影響 Claude 網域。

> 選 PAC：出事時影響範圍只有 Claude。

---
### 2.3 為什麼 tinyproxy 不需要對外開放

PAC server 的 log 記錄了 Windows 讀取 PAC 的請求（實測，`/tmp/pac.log`）：

```text
127.0.0.1 - - [27/Nov/2026 09:43:23] "GET /proxy.pac HTTP/1.1" 200 -
```

- 來源是 `127.0.0.1`，不是 Windows 在 WSL 虛擬網路上的 `172.20.16.1`。
- 原因是 WSL2（NAT 模式）預設開著 localhost forwarding：Windows 連 `localhost:port`，由 `wslrelay` 轉進 VM 的 loopback。
- 所以 tinyproxy 預設的 `Allow 127.0.0.1` 就夠了。一開始加的 `Allow 172.16.0.0/12` 是多餘的（見 [02-pac-and-tinyproxy.md](02-pac-and-tinyproxy.md) <u>Section 2.2</u>）。

---

## 3. 改了哪些東西

### 3.1 最終狀態

| 位置 | 路徑 | 內容 |
|---|---|---|
| Windows 登錄檔 | `HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings` → `AutoConfigURL` | `http://127.0.0.1:8000/proxy.pac` |
| Windows | `C:\Users\jthlee\inet-settings-backup.reg` | 改登錄檔前整個 `Internet Settings` key 的備份 |
| Windows | `C:\Users\jthlee\.claude\settings.json` | `env.HTTPS_PROXY = http://127.0.0.1:8888` |
| WSL | `/etc/tinyproxy/tinyproxy.conf` | **維持套件預設**（曾經改過，後來還原） |
| WSL | `/etc/tinyproxy/tinyproxy.conf.bak-20261127` | 預設 config 的備份 |
| WSL | `~/claude-gateway/pac/proxy.pac` | PAC 檔 |
| WSL | `~/claude-gateway/pac-server.sh` | `python3 -m http.server 8000 --bind 127.0.0.1` |
| WSL | `/etc/systemd/system/claude-pac.service` | 讓 PAC server 開機自啟、掛掉自動重啟 |
| WSL | tinyproxy 套件 | apt 安裝，`systemctl enable` |

---
### 3.2 圖解：開機順序

```mermaid
flowchart TD
    A["Windows 開機"] --> B["打開 WSL terminal 或執行 wsl.exe"]
    B --> C["WSL VM 開機，systemd=true"]
    C --> D["tinyproxy.service，:8888"]
    C --> E["claude-pac.service，127.0.0.1:8000"]
    C --> F["openvpn（手動 sudo 啟動）"]
    A -.->|"B 之前"| G["PAC 讀不到，推論：Claude 走 DIRECT"]
```

- systemd 只在 **WSL VM 開機時**才啟動服務，Windows 開機時不會自動開 WSL。
- openvpn 目前是手動用 `sudo` 跑的，不是 systemd 服務。WSL 重開之後要自己再跑一次。
- PAC 讀不到時，Windows 會退回 DIRECT，這是推論，沒有實測。

---

## 4. 限制

- **WSL 重開，所有東西都會斷**：2026-11-27 10:06 實測到 WSL 整個重啟過（tinyproxy 的 PID 變成 187），VPN 也換了 IP（`10.1.5.50` 變成 `10.18.5.63`）。
- **VPN 品質決定一切**：proxy 正常，不代表連得上。詳見 [04-troubleshooting.md](04-troubleshooting.md)。
- **只限 IPv4**：PAC 寫死 `127.0.0.1`。WSL 雖然有 `2000::/3 dev tun0` 的 IPv6 route，但這個架構不依賴 IPv6。
