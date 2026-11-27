---
title: "claude-gateway 疑難排解：驗證步驟與 VPN 問題"
aliases: ["claude-gateway troubleshooting", "tinyproxy HTTP 000"]
tags: [network, wsl2, openvpn, troubleshooting]
created: 2026-11-27
related:
  - "[[01-architecture]]"
  - "[[02-pac-and-tinyproxy]]"
  - "[[03-claude-code-cli-proxy]]"
---

# claude-gateway 疑難排解：驗證步驟與 VPN 問題

> [!info] 查證
> - 查證日期：2026-11-27
> - OpenVPN 2.7.0（CyberGhost `.ovpn`）、curl 8.18.0（WSL）、curl 8.22.0（Windows）
> - `<home-ip>` = 本機直連的香港出口 IP

**TL;DR**
- 從近到遠一段一段驗：服務狀態 → PAC → proxy → VPN 出口 IP → API（<u>Section 1</u>）。
- 經 proxy 回 `HTTP 000`，而且 CONNECT 已經回 200、卡在 TLS 的話，問題在 **VPN tunnel**，不是 tinyproxy（<u>Section 2</u>）。
- 實測遇過 VPN gateway 掉包 66.7%、RTT 3.9 秒。重連後雖然不掉包，RTT 還是有 2.7 秒，每個 API 請求要 10 秒左右。
- WSL 曾經在 10:06 整個重啟過，VPN 跟著換 IP，openvpn 要手動重跑。

---

## 1. 驗證步驟

### 1.1 圖解：從近到遠

```mermaid
flowchart TD
    A["① systemctl is-active tinyproxy claude-pac"] -->|"active active"| B["② curl.exe 127.0.0.1:8000/proxy.pac"]
    B -->|"200"| C["③ curl.exe -x 127.0.0.1:8888 https://ifconfig.me"]
    C -->|"67.215.177.10，不是 home-ip"| D["④ curl.exe -x 127.0.0.1:8888 api.anthropic.com/v1/models"]
    D -->|"401"| OK["正常"]
    C -->|"000，timeout"| V["看 Section 2：VPN"]
    D -->|"403"| R["沒走到 VPN：檢查 PAC 或 HTTPS_PROXY"]
```

- 哪一步失敗，就代表問題出在那一段之前，不用往後查。
- 第 ④ 步回 `401` 才是正常的：表示已經到了 API，只是沒帶 key。回 `403` 才是被擋。

---
### 1.2 指令

```bash
# WSL 端
systemctl is-active tinyproxy claude-pac
ss -ltnp | grep -E ':8000|:8888'
ip -4 addr show tun0 | grep inet

# 從 Windows 端測（在 WSL 裡呼叫 curl.exe 也算 Windows 端）
curl.exe -s -o NUL -w "PAC: %{http_code}\n" http://127.0.0.1:8000/proxy.pac
curl.exe -s -x http://127.0.0.1:8888 https://ifconfig.me          # 應該是 VPN IP
curl.exe -s https://ifconfig.me                                   # 應該是 home-ip
curl.exe -s -o NUL -w "api: %{http_code} %{time_total}s\n" -x http://127.0.0.1:8888 https://api.anthropic.com/v1/models
```

- `-x`：指定 proxy。
- `-w "%{http_code}"`：只印 HTTP 狀態碼。`000` 表示根本沒拿到回應，可能是 timeout 或連線失敗。
- `-o NUL`：Windows 版 curl 把 body 丟掉（Linux 是 `/dev/null`）。

---
### 1.3 claude.ai 回 403 不一定是被擋

```text
> curl.exe -sI -x http://127.0.0.1:8888 https://claude.ai
HTTP/1.1 200 Connection established
HTTP/1.1 403 Forbidden
Server: cloudflare
CF-RAY: a60d8ac5dc5353f5-MIA
```

- 第一行 `200 Connection established` 是 tinyproxy 回的：CONNECT 成功了。
- 403 是 Cloudflare 擋 curl 這類 bot 的機制，不是地區限制。
- `CF-RAY` 結尾的 `MIA` 表示從 Miami 的節點進來，和 VPN 出口一致。

> 測 Claude 時改用 `api.anthropic.com/v1/models`。它回的 `401` 和 `403 Request not allowed` 分得很清楚。

---

## 2. 經 proxy 回 HTTP 000

### 2.1 為什麼要注意

tinyproxy 和 claude-pac 都是 `active`，但所有經 proxy 的請求都回 `000`。這時候容易誤以為是 proxy 壞了。

---
### 2.2 實測：分段定位

```text
$ curl -v -x http://127.0.0.1:8888 https://api.anthropic.com/v1/models
> CONNECT api.anthropic.com:443 HTTP/1.1
< Proxy-agent: tinyproxy
* CONNECT tunnel established, response 200
* TLSv1.3 (OUT), TLS handshake, Client hello (1):
* closing connection #0            ← 等不到 Server hello，timeout
```

```text
$ curl -4 https://api.anthropic.com/v1/models   # 不經 proxy，直接從 WSL 連
000
$ ping -c3 10.18.5.1                            # VPN gateway
3 packets transmitted, 1 received, 66.6667% packet loss
rtt min/avg/max/mdev = 3885.381/3885.381/3885.381/0.000 ms
$ ping -c2 8.8.8.8
rtt min/avg/max/mdev = 1590.695/2109.624/2628.553/518.929 ms
```

```mermaid
flowchart LR
    A["curl"] -->|"CONNECT：200"| B["tinyproxy 正常"]
    B -->|"TCP 經 tun0"| C["VPN gateway 10.18.5.1"]
    C -->|"掉包 66.7%，RTT 3885 ms"| D["api.anthropic.com"]
    D -.->|"Server hello 回不來"| A
    E["WSL 直連，不經 proxy"] -->|"也是 000"| C
```

- 不經 proxy 也是 `000`，所以和 tinyproxy 無關。
- CONNECT 能成功，是因為只要 TCP 交握的幾個小封包有幾個通過就夠了。TLS 交握要來回更多次，掉包一多就會 timeout（推論）。

> 判斷原則：**直連也壞，就是 VPN 的問題**。

---
### 2.3 VPN 重連後

```text
tun0: 10.10.5.174/24
$ ping -c5 10.10.5.1
5 packets transmitted, 5 received, 0% packet loss
rtt min/avg/max/mdev = 2563.441/2729.109/2834.317/104.195 ms
$ ping -c3 -I eth0 172.20.16.1          # 本機到 Windows host，作為對照
rtt min/avg/max/mdev = 1.113/1.423/1.866/0.321 ms
```

- 不掉包了，但到 VPN gateway 的 RTT 還是有 2.7 秒，本機段只要 1.4 ms，所以慢的是 VPN server 那一段。
- API 請求每次 9.6–12.4 秒（見 [03-claude-code-cli-proxy.md](03-claude-code-cli-proxy.md) <u>Section 2.3</u>）。
- 長時間的 streaming 可能會 timeout（推論，未實測）。

---
### 2.4 怎麼處理

- 在 `cyberghost.ovpn` 換一台 server（改 `remote` 那一行），目標是 ping gateway 低於 300 ms。
- 重跑 openvpn：`sudo openvpn --config ~/vpn/cyberghost.ovpn --auth-user-pass ~/vpn/auth.txt`

---

## 3. WSL 重啟

### 3.1 實測

```text
Nov 27 10:06:04 systemd[1]: Stopping tinyproxy.service ...
Nov 27 10:06:23 systemd[1]: Started tinyproxy.service ...
Nov 27 10:06:23 (tinyproxy)[187]: ...
```

- tinyproxy 的 PID 從 3186 變成 187：PID 這麼小，代表整個 WSL VM 重開了，不只是服務重啟。
- 同一段時間，`tun0` 的 IP 從 `10.1.5.50` 換成 `10.18.5.63`，之後又變成 `10.10.5.174`。
- 原因不明：可能是閒置自動關機，或有人執行了 `wsl --shutdown`。沒有查證。

---
### 3.2 限制

- tinyproxy 和 claude-pac 是 systemd 服務，會自動起來。
- openvpn 是手動跑的，WSL 重開後要自己再跑一次。

> [!warning]
> VPN 沒起來時，tinyproxy 一樣是 `active`，流量會照 `default via eth0` 從 `<home-ip>` 出去。所以除了看服務狀態，一定要用 <u>Section 1.2</u> 的 `ifconfig.me` 確認出口 IP。

---

## 4. 附帶發現：登錄檔裡的舊 proxy

```text
ProxyEnable    REG_DWORD    0x0
ProxyServer    REG_SZ       176.46.159.146:48290
ProxyOverride  REG_SZ       <local>
AutoConfigURL  REG_SZ       http://127.0.0.1:8000/proxy.pac
```

- `ProxyServer` 指向一個公網 IP。這次改動前就存在，備份檔 `inet-settings-backup.reg` 裡也有。
- `ProxyEnable=0`，所以目前沒有作用。
- 來源不明。免費 VPN、「加速器」之類的軟體常會留下這種設定，建議查清楚再決定要不要刪。
