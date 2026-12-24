---
title: Claude Code Desktop 的 Environment
aliases: [Claude Code environment, environment selector]
tags: [claude-code, desktop, environment]
created: 2026-11-28
related: ["[[claude-code/11_remote-control/concept]]", "[[claude-code/12_cloud/concept]]"]
---

# Claude Code Desktop 的 Environment

在 Desktop app 的 Code tab 裡，**environment** 指的是：
- Claude 在**哪裡**執行你的 session
- Desktop **怎麼連到**那個地方

選哪一個會決定三件事：
- Claude 能不能直接存取你電腦上的檔案
- 關掉 app 後，session 還會不會繼續跑
- 有哪些功能可以用

> [!note] 查證
> 本篇內容引自官方文件，未實測。標「推論」的是從其他欄位推出來的。

---
## 1. 四種 environment

| 選項 | 在哪裡跑 | 關掉 app 或電腦後 |
| :-- | :-- | :-- |
| **Local** | 你自己的電腦，可以直接存取你的檔案 | 會停 |
| **Cloud** | 預設是 Anthropic 管理的雲端機器 | 繼續跑 |
| **SSH** | 你用 SSH 連到的遠端機器（自己的 server、cloud VM、dev container） | 取決於遠端機器（推論） |
| **WSL**（只有 Windows） | 你電腦上的 WSL 2 distribution | 會停（推論） |

- **Cloud**：用量算進你 plan 的額度。可以在 claude.ai/code 或 Claude 手機 app 上查看。
- **SSH**：Desktop 會自動在遠端機器上安裝 Claude Code。
- **WSL**：用的是那個 distribution 的 Linux toolchain 和原生路徑，不是 Windows 的。

---
## 2. 在哪裡選

### 2.1 Environment selector

- 在輸入框下方那一排的**第一個**控制項。
- 要在**送出第一則訊息前**選好。
- 在新 session 畫面可以用快捷鍵切換：
  - macOS：`Cmd+Option+1–9`
  - Windows：`Ctrl+Alt+1–9`

---
### 2.2 新增 environment

- 在 selector 選單最下面點 **Choose environment**。
- 對話框有 **Local**、**SSH**、**Cloud** 三個 tab。
- 存檔後會變成 selector 裡可以重複用的項目。

![環境選單：Local（This computer，已勾選）、Cloud（Auto、Default）、Remote Control（gen-ai-video-prep、LoginFastapi 等），最下面是 New environment](images/environment-selector.png)

> Desktop 會根據你最近用過的資料夾，自動建立**最多 8 個** Local 或 SSH environment，都可以編輯或刪除。

---
### 2.3 設定 Cloud environment

- 網路存取和環境變數在 **Configure cloud environments** 頁面設定。
- 也可以在 selector 裡把滑鼠移到某個 environment 上，點**齒輪圖示**編輯。

---
## 3. Environment 卡片和 Remote Control

session details panel 裡的 **Environment** 卡片會顯示：
- 這個 session 在哪裡跑
- **Remote Control** 開關：這個 session 有沒有連到你的其他裝置

```mermaid
flowchart TD
    Q["想在其他裝置看這個 session？"] --> C{"選了哪種 environment？"}
    C -->|"Cloud"| A["任何裝置隨時看得到<br>原本那台電腦關機也沒關係"]
    C -->|"Local / SSH / WSL"| B["要打開 Remote Control<br>而且原本那台電腦要開著"]
```

> 想關掉電腦後還能從手機看進度，選 **Cloud**。

Remote Control 的細節見 [11_remote-control/concept.md](../11_remote-control/concept.md)。
