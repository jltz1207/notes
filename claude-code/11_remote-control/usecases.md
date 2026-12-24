---
title: Remote Control 的使用情境
aliases: [Remote Control usecases]
tags: [claude-code, remote-control, usecase]
created: 2026-11-30
related: ["[[claude-code/11_remote-control/concept]]", "[[claude-code/12_cloud/concept]]", "[[01-all-tools]]", "[[claude-code/12_cloud/usecases]]"]
---

# Remote Control 的使用情境

Remote Control 的強項是：**session 在你的電腦上跑，但你可以離開座位操作它**（見 [concept.md](concept.md) <u>Section 2</u>）。所以它適合兩類情況：
- 任務需要**本機才有的東西**：本機檔案、DB、私有網路、你自己的 MCP server / hooks
- 你想**離開電腦**，但不想讓 session 停下來

代價只有一個：電腦要開著，`claude` 也要一直跑。

> [!note] 查證
> 標「實測 help」的指令來自 `claude remote-control --help`（Claude Code 2.1.332，2026-11-28）。實際從手機操作的結果未實測。

---
## 1. 開會時用手機繼續本機的工作

**情境**：在本機 debug 到一半，要去開 30 分鐘的會。

- 離開前在 Desktop 打開 session 的 **Remote Control** 開關，或在 session 裡輸入 `/remote-control`。
- 開會時用手機打開 claude.ai/code 的同一個 session，回答 Claude 的問題、批准下一步。

> 對話、讀過的檔案、跑到一半的狀態全部都在。這點跟 Continue in → Cloud 只帶摘要不同（見 [12_cloud/concept.md](../12_cloud/concept.md) <u>Section 4</u>）。

---
## 2. 任務需要本機 DB 或公司 VPN

**情境**：要改一個 migration，測試要連本機的 PostgreSQL，資料在公司 VPN 後面。

- 在本機開 session，確認 VPN 連著，再打開 Remote Control。
- 人離開後用手機看測試結果。

> Cloud session 連不到你的本機 DB 和 VPN，這種任務只能用 Remote Control。

---
## 3. 要用自己的 MCP server 和 hooks

**情境**：你在本機設好了一個連公司 Jira 的 MCP server，還有一個每次改檔就跑 formatter 的 `PostToolUse` hook。

- 用 Remote Control，這些全部照常運作，因為 Claude 還是在你的電腦上跑。
- 換成 Cloud 的話，要在 cloud environment 重新設定一次，而且本機才有的東西設不了。

---
## 4. 把電腦當成隨時可用的 server

**情境**：家裡有一台一直開著的桌機，想在外面隨時開新的 session 在上面工作。

- 在專案資料夾跑（實測 help）：
  ```bash
  claude remote-control --name home-desktop --spawn worktree
  ```
  - `--name`：claude.ai/code 上顯示的名字
  - `--spawn worktree`：每個新 session 各自一個 git worktree，互相不會改到對方的檔案
- 之後從手機或網頁就能開新的 session，同時最多 32 個（`--capacity` 預設值）。

> [!warning]
> 這台電腦不能睡眠。Windows / macOS 預設閒置一段時間會睡眠，要先改電源設定，不然 session 會離線。

---
## 5. 斷線後接回上一個 session

**情境**：`claude remote-control` 不小心被關掉，想接回剛才那個 session。

- 在同一個資料夾跑（實測 help）：
  ```bash
  claude remote-control -c
  ```
  - 只能接回這個資料夾**大約 4 小時內**的 session，超過會報錯。
- 知道 session ID 的話，也可以用 `--session-id <id>` 指定。

---
## 6. 長任務做完時通知你的手機

**情境**：本機跑一個要一小時的 build + 測試，你不想一直看。

- 打開 Remote Control 後，Claude 可以用 `PushNotification` 推播到你的手機。
- 也可以用 `SendUserFile` 把測試報告或截圖直接送到手機上看。

> 這兩個 tool 都要 Remote Control 連線才有用，見 [01-all-tools.md](../1_basic/tools/01-all-tools.md)。

---
## 7. 不適合用 Remote Control 的情況

- 晚上要關電腦，但任務還沒跑完 → 用 Cloud（見 [12_cloud/usecases.md](../12_cloud/usecases.md) <u>Section 1</u>）。
- repo 沒有 clone 到這台電腦 → 用 Cloud。
- 想同時跑很多個重的任務 → 會吃光你電腦的 CPU 和記憶體，改用 Cloud 比較好（推論）。
