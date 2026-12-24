---
title: Cloud Session
aliases: [Claude Code cloud, cloud session]
tags: [claude-code, cloud]
created: 2026-11-30
related: ["[[claude-code/11_remote-control/concept]]", "[[claude-code/12_cloud/usecases]]", "[[claude-code/10_environment/concept]]", "[[01-compaction-threshold]]"]
---

# Cloud Session

**Cloud session** 是跑在 **Anthropic 管理的雲端機器**上的 Claude Code session。

- 可以直接從 claude.ai/code 或 Claude 手機 app 開，不需要本機環境。
- 你的電腦關機，session 照樣繼續跑。
- 用量算進你 plan 的額度。

> [!note] 查證
> CLI flag 是實測 `claude --help`（Claude Code 2.1.332，Windows 11，2026-11-28）。其他內容引自官方文件，未實測。

---
## 1. 跟 Remote Control 差在哪

兩者在網頁和手機上**看起來一樣**，差在 session 實際在哪裡跑。

| | Remote Control | Cloud |
| :-- | :-- | :-- |
| 在哪裡跑 | 你的電腦（Local、SSH 或 WSL） | Anthropic 的雲端機器 |
| 網頁和手機看到的 | 連回本機 session 的視窗 | session 本身 |
| 電腦關機或關 app | session 離線 | 照樣繼續跑 |
| 本機檔案 | 直接操作 | 看不到，要從 GitHub clone repo |
| 本機 MCP server、hooks、工具 | 全部能用 | 只能用 cloud environment 裡另外設定的 |
| 從哪裡開始 | 先在電腦開 session，再打開 Remote Control | 直接從網頁或手機開 |

Remote Control 的細節見 [11_remote-control/concept.md](../11_remote-control/concept.md)。

---
## 2. 該選哪一個

```mermaid
flowchart TD
    Q["任務需要本機的 build 環境、私有網路、本機 DB 或自己的工具？"]
    Q -->|"需要"| RC["Remote Control<br>代價：電腦不能關"]
    Q -->|"只需要 repo 本身"| C["Cloud<br>代價：拿不到本機環境"]
```

Cloud 適合三種情況：
- 長時間的任務，想在你離線時繼續跑
- 處理你沒有 clone 到本機的 repo
- 同時跑好幾個任務

具體例子見 [usecases.md](usecases.md)。

---
## 3. 怎麼開

### 3.1 從網頁、手機或 Desktop

- **網頁 / 手機**：在 claude.ai/code 或 Claude 手機 app 直接開。
- **Desktop**：在 environment selector 選 **Cloud**（見 [10_environment/concept.md](../10_environment/concept.md) <u>Section 2.1</u>）。

---
### 3.2 從 CLI（實測 `claude --help`）

- `claude --cloud [description|session_id|url]`：
  - 給描述 → 開一個新的 cloud session
  - 給 session ID 或 claude.ai/code URL → 接上既有的 cloud session
- `-n, --name <name>`：也會用來命名新的 cloud session。
- `--environment <environment_id>`：在指定的 **self-hosted environment**（ID 開頭是 `ccpool_`）上開新的 cloud session。

---
### 3.3 設定 cloud environment

Cloud session 看不到你本機的設定，所以網路存取和環境變數要另外設：
- 在 **Configure cloud environments** 頁面設定。
- 或在 Desktop 的 selector 裡，把滑鼠移到 environment 上，點齒輪圖示（見 [10_environment/concept.md](../10_environment/concept.md) <u>Section 2.3</u>）。

---
## 4. 本機和雲端之間切換

- **本機 → 雲端**：在 Desktop 選 **Continue in → Cloud**。
- **雲端 → 本機**：`claude --teleport <session-id>`。
  - 實測 `claude --help`：`--teleport [session]`，session ID 可以不填。

> [!warning]
> **Continue in → Cloud 只帶過去對話摘要，不是完整紀錄。** 推論：原本對話裡的細節（讀過的檔案內容、中間的 tool 輸出）在雲端那邊不會有，重要的東西要先寫進檔案並 push。

---
## 5. 細節

散在其他 notes 的 cloud session 行為：
- **Compaction**：cloud session 在接近 context 上限時就 compact，見 [01-compaction-threshold.md](../2_context-and-cost/01-compaction-threshold.md)。
- **Permission mode**：dropdown 只有 Accept edits、Plan、Auto 三種，見 [02-settings-and-model.md](../8_plan-mode/02-settings-and-model.md) <u>Section 2</u>。
- **背景工作**：`/autofix-pr` 會開一個 cloud session 盯著 PR 修 CI，見 [slash-cmd.md](../0_summary/slash-cmd.md)。
