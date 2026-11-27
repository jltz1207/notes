---
title: "Windows 版 Claude Code 不讀 PAC：用 HTTPS_PROXY"
aliases: ["Claude Code HTTPS_PROXY", "Claude Code 403 Request not allowed"]
tags: [network, wsl2, proxy, claude-code]
created: 2026-11-27
related:
  - "[[01-architecture]]"
  - "[[02-pac-and-tinyproxy]]"
  - "[[04-troubleshooting]]"
---

# Windows 版 Claude Code 不讀 PAC：用 HTTPS_PROXY

> [!info] 查證
> - 查證日期：2026-11-27
> - Claude Code 2.1.332（Windows，npm 安裝於 `C:\Users\jthlee\AppData\Roaming\npm\claude.cmd`）
> - curl 8.22.0（Windows）
> - `<home-ip>` = 本機直連的香港出口 IP

**TL;DR**
- 症狀：網頁版 Claude 能用，Windows 版 Claude Code 卻回 403。
- 原因：瀏覽器和桌面版讀系統的 PAC；Claude Code 是 Node.js CLI，**只認 `HTTPS_PROXY` 這類環境變數**，所以從 `<home-ip>` 直連而被擋。
- 解法：在 `C:\Users\jthlee\.claude\settings.json` 加上 `"env": {"HTTPS_PROXY": "http://127.0.0.1:8888"}`，然後**重開** Claude Code。
- WSL 裡的 Claude Code 不需要這個設定，它的流量本來就走 `tun0`。

---

## 1. 為什麼網頁可以、CLI 不行

### 1.1 圖解：同一台電腦，兩條路

```mermaid
flowchart LR
    subgraph before["修正前"]
        A1["瀏覽器開 claude.ai"] -->|"讀 PAC"| P1["127.0.0.1:8888"] --> V1["VPN 出口：正常"]
        B1["claude.cmd，env 為空"] -->|"不讀 PAC"| D1["DIRECT，home-ip"] --> X1["403 Request not allowed"]
    end
    subgraph after["修正後"]
        B2["claude.cmd，HTTPS_PROXY 已設"] -->|"讀環境變數"| P2["127.0.0.1:8888"] --> V2["67.215.177.10：401"]
    end
```

- 兩條路的差別只在「誰會讀 PAC」。proxy 和 VPN 本身都正常。
- 401 表示已經連到 API，只是 curl 測試沒帶 key。

---
### 1.2 實測

修正前，Windows 直連：

```text
> curl.exe -s https://api.anthropic.com/v1/models
{
  "error": {
    "type": "forbidden",
    "message": "Request not allowed"
  }
}
HTTP 403
```

當時的設定：

- `cmd.exe /c set` 裡沒有任何 `*_PROXY` 變數。
- `HKCU\Environment` 裡也沒有 proxy。
- `C:\Users\jthlee\.claude\settings.json` 的 `"env": {}` 是空的。

> CLI 不讀 PAC 是推論：設定裡完全沒有 proxy，而直連的 403 正好和使用者回報的症狀一致。我沒有另外去抓 CLI 本身的封包來確認。

---

## 2. 怎麼設定

### 2.1 持久設定（採用）

`C:\Users\jthlee\.claude\settings.json`：

```json
{
  "env": {
    "HTTPS_PROXY": "http://127.0.0.1:8888"
  },
  "worktree": {
    "baseRef": "head"
  }
}
```

- `settings.json` 裡的 `env` 會在 Claude Code 啟動時注入成環境變數。
- **要重開** Claude Code 才會生效，已經開著的 session 不會重新讀。
- 值是 `http://`，不是 `https://`：這是「連到 proxy 用的協定」。tinyproxy 只講 HTTP，HTTPS 流量是用 CONNECT 包在裡面送的。

---
### 2.2 一次性設定（測試用）

```powershell
$env:HTTPS_PROXY = "http://127.0.0.1:8888"; claude
```

- 只對這個 PowerShell 視窗有效。

---
### 2.3 實測（修正後）

```text
> curl.exe -s -x http://127.0.0.1:8888 https://ifconfig.me
67.215.177.10
> 連續 5 次 curl.exe -x http://127.0.0.1:8888 https://api.anthropic.com/v1/models
try 1: 401 9.577284s
try 2: 401 11.637967s
try 3: 401 12.445795s
try 4: 401 9.896364s
try 5: 401 10.570186s
```

- 5 次都連到了，但每次要 10 秒左右，原因是 VPN 延遲（見 [04-troubleshooting.md](04-troubleshooting.md) <u>Section 2</u>）。
- `claude` 本身的端到端測試是使用者自己跑的，回報可以用。為了不用到帳號額度，我沒有代跑。

---

## 3. 限制

- **影響範圍**：`HTTPS_PROXY` 會讓 Claude Code 的**所有** HTTPS 請求都經 tinyproxy，包括它呼叫的 MCP server 和 WebFetch。tinyproxy 沒開時，Claude Code 會整個連不上。
- **子 process**：Claude Code 跑的 Bash 指令會繼承這個環境變數（推論，未實測），所以在裡面執行的 `curl`、`npm` 也可能改走 proxy。
- **WSL 的 `.claude`**：這個 `settings.json` 放在 Windows 的家目錄。WSL 裡的 Claude Code 讀的是 `~/.claude`（Linux 家目錄），不受影響。
