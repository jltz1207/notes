---
title: Cloud Session 的使用情境
aliases: [cloud session usecases]
tags: [claude-code, cloud, usecase]
created: 2026-11-30
related: ["[[claude-code/12_cloud/concept]]", "[[slash-cmd]]", "[[claude-code/11_remote-control/concept]]"]
---

# Cloud Session 的使用情境

Cloud session 的強項只有三個（見 [concept.md](concept.md) <u>Section 2</u>）：
- 電腦關了也繼續跑
- 不需要把 repo clone 到本機
- 可以同時開好幾個

下面每個情境都用到其中至少一個。

> [!note] 查證
> 標「實測 help」的指令來自 `claude --help` / `claude ultrareview --help`（Claude Code 2.1.332，2026-11-28）。實際跑 cloud session 的結果未實測。

---
## 1. 下班前丟一個長任務

**情境**：要把整個專案從 `requests` 換成 `httpx`，改幾十個檔案、跑完測試，大概要一兩個小時。

- 在 claude.ai/code 開 cloud session，選 repo，輸入任務。
- 或在 CLI（實測 help）：
  ```bash
  claude --cloud "把所有 requests 換成 httpx，跑 pytest 直到全過，開 PR"
  ```
- 關電腦回家，隔天看 PR。

> 用到的強項：電腦關了也繼續跑。換成 Remote Control 的話，電腦一關 session 就離線。

---
## 2. 在手機上處理一個沒 clone 的 repo

**情境**：通勤時看到某個 repo 的 issue，想順手修，但這台電腦根本沒有這個 repo。

- 在 Claude 手機 app 開 cloud session，選那個 GitHub repo。
- 叫 Claude 讀 issue、改程式、開 PR。

> 用到的強項：不需要本機環境。Cloud 會自己從 GitHub clone。

---
## 3. 同時試幾種做法

**情境**：效能問題有三種可能的修法，不確定哪個最好。

- 開三個 cloud session，各給一種做法：
  - session A：加 cache
  - session B：改 SQL query，加 index
  - session C：改成 batch 處理
- 每個各開一個 PR，比較 benchmark 結果再挑一個。

> 用到的強項：可以同時開好幾個，而且不會佔用你電腦的 CPU 和 port。

---
## 4. PR 開了之後，讓 cloud 盯 CI

**情境**：PR 開了，CI 有 lint 錯，reviewer 也會留 comment，不想一直守著。

- 在 session 裡跑 `/autofix-pr`，它會開一個 cloud session 盯著這個 PR（見 [slash-cmd.md](../0_summary/slash-cmd.md)）。
- 可以加 prompt 縮小範圍：
  ```text
  /autofix-pr only fix lint and type errors, don't touch test assertions
  ```

> 用到的強項：電腦關了也繼續跑。CI 失敗和 reviewer comment 常常在你離開之後才來。

---
## 5. 在雲端跑多 agent code review

**情境**：merge 前想要一次比較徹底的 review。

- 實測 help：`claude ultrareview [target]` 會在雲端跑 **multi-agent code review**。
  - `target` 不填：review 目前 branch。
  - 也可以填 PR number 或 base branch。
- 常用 flag：
  - `--post`：把結果用你的帳號貼成 PR 上的**一則 comment**（只限 PR target）。預設是 `--no-post`。
  - `--timeout <minutes>`：最多等多久，預設 45 分鐘。
  - `--json`：輸出原始的 `bugs.json`。

> [!warning]
> ultrareview 要另外計費，而且只能由你自己觸發。`--post` 會用**你的** GitHub 帳號發 comment。

---
## 6. 定時跑的任務（routine）

**情境**：每天早上檢查 dependency 有沒有安全更新，有的話開 PR。

- 用 `/schedule` 建立一個**排程的 cloud agent**（routine），用 cron 設定時間，例如每個工作天 09:00。
- 到時間它會自己在雲端開 session 跑任務，不需要你的電腦開著。

> 引自 `/schedule` skill 的說明，未實測。

---
## 7. 在雲端起頭，回本機收尾

**情境**：任務大部分可以在雲端做，但最後要接本機 DB 測一下。

- 先用 cloud session 做完主要改動。
- 回到電腦後，把它拉回本機（實測 help）：
  ```bash
  claude --teleport <session-id>
  ```
- 在本機接上 DB 跑最後的測試。

> 兩邊的強項都用到：雲端負責長時間的部分，本機負責需要本機環境的部分。

---
## 8. 不適合用 cloud 的情況

- 需要本機 DB、私有網路、公司 VPN 後面的服務 → 用 Remote Control（見 [11_remote-control/concept.md](../11_remote-control/concept.md)）。
- 需要你本機的 MCP server 或 hooks，而且 cloud environment 沒設定 → cloud 用不到它們。
- repo 不在 GitHub 上 → cloud 沒辦法 clone（推論：官方文件說 cloud 要從 GitHub clone repo）。
