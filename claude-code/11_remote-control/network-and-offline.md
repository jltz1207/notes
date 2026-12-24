---
title: Remote Control 的網路流量和離線行為
aliases: [Remote Control network, 離線行為]
tags: [claude-code, remote-control, networking]
created: 2026-11-30
related: ["[[claude-code/11_remote-control/concept]]", "[[claude-code/11_remote-control/usecases]]"]
---

# Remote Control 的網路流量和離線行為

這篇回答兩個問題：
- 開了 Remote Control 後，資料**怎麼在手機和電腦之間傳**？
- 那部電腦**關掉 app** 之後，session 會怎樣？

> [!note] 查證
> - **實測**：在一個開了 Remote Control 的 Desktop session 裡，用 session 管理 tool `get_session` 查到的欄位值（Windows，2026-11-28）。路徑以 `<repo>`、`<home>` 代表。
> - **網路流量那節是概念說明，沒有量過實際流量。** 確實的 hostname、通訊協定（例如是不是 WebSocket）和 data retention，以 Anthropic 官方文件為準。

---
## 1. 怎麼確認 session 開了 Remote Control

實測 `get_session` 的結果：

| 欄位 | 值 | 意思 |
| :-- | :-- | :-- |
| `remoteControlState` | `"on"` | Remote Control 開著 |
| `isRemote` | `false` | 這仍然是**本機 session**，所有工作都在這部 Windows 電腦上跑 |
| `isRunning` | `true` | session 正在運作，路徑是 `<home>\...` |

> 開了 Remote Control 不會把 session 搬到別的地方，只是讓別的裝置也能操作它。

---
## 2. 網路流量怎麼走

### 2.1 圖解

```mermaid
flowchart TD
    P["手機 / 瀏覽器"] -->|"HTTPS outbound"| S["claude.ai / Anthropic 伺服器<br>中轉站 + model inference"]
    PC["這部 Windows 電腦<br>Desktop app + Claude Code"] -->|"HTTPS outbound<br>由本機主動連出"| S
    PC --> L["本機檔案、repo 資料夾、sqlcmd、公司內網 DB"]
```

- 兩條箭頭都是**往外連到 Anthropic**，沒有一條是連進你的電腦。

---
### 2.2 四個重點

- **兩邊都只有 outbound 連線**
  - 電腦和手機各自連到 Anthropic 的伺服器，由伺服器中轉。
  - 電腦**不用開 port**，不會有 inbound 連線。
  - 兩部裝置之間**沒有** peer-to-peer 直連。
- **所有 tool 都在電腦上跑**
  - 讀檔、`grep`、`sqlcmd` 都在這部電腦上執行，用的是它所在的網路。
  - 所以公司內網的 DB 或 repo，只要電腦連得到就能用。手機**不需要**連公司網路或 VPN。
- **手機只負責收發對話**
  - 送出你打的訊息，接收回覆和 tool 結果的顯示內容。
  - 手機不會直接存取電腦的檔案或網路。
- **哪些資料會經過 Anthropic**
  - 對話內容和 tool 結果本來就要送到 Anthropic 做 inference。Remote Control 只是讓另一部裝置也看到同一份 transcript。
  - 所以讀過的 code、SQL 查詢結果，一樣會經過 Anthropic 的伺服器。

> 公司 firewall 只需要允許這部電腦用 HTTPS（port 443）連出到 Anthropic / claude.ai。

---
## 3. 關掉 app 之後

### 3.1 session 還在跑，代表 app 其實沒關

如果 `get_session` 還是 `isRunning: true`，Claude 的回覆也照常出現，那部電腦上的 Desktop app 一定還在跑。通常是下面其中一種：

1. **只關了視窗，app 還在背景跑**
   - 在 Windows 按 X，Desktop app 可能只是縮到 system tray。
   - 檢查方法：右下角 tray 有沒有 Claude 圖示，或在 Task Manager 找 `Claude`。
2. **關掉的是別的東西**
   - 例如 terminal 裡的 `claude` CLI。
   - Desktop app Code tab 的 session 和 CLI 是**不同的 process**，關一個不會影響另一個。

---
### 3.2 真的完全關掉時

app 完全退出、電腦關機或**進入睡眠**，Remote Control 就斷線：
- 手機還看得到之前的對話，但送出訊息**不會有回應**。
- 要等那部電腦重新打開 app，session 才會繼續。
- 對話紀錄存在那部電腦上，重開 app 之後可以接回這個 session。

> [!warning]
> 想在離開時保持連線：電腦要開著、**不能睡眠**，Desktop app 也要一直在跑。
