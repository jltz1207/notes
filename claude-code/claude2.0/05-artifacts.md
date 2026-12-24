---
title: Claude 2.0 — Artifacts：文件、簡報、設計、儀表板
aliases: [artifacts, 成品, Claude Docs, Claude Slides, Claude Design, dashboard]
concept: claude2.0
topic: artifacts
tags: [claude-code, desktop-app, claude2.0, artifacts]
created: 2026-11-30
related: ["[[claude-code/claude2.0/00-overview]]", "[[04-slash-commands-and-mods]]"]
---

# Artifacts：在 session 裡產出文件、簡報、設計、儀表板

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Claude Code CLI 2.1.332
> - 來源縮寫見 [00-overview.md](00-overview.md)：影片 A、影片 B、官方文件。

> [!summary] TL;DR
> - Artifact 是 Claude Code 從 session 發布到 claude.ai 私人網址的**互動網頁**（官方文件）。
> - 影片 B 列了五類：文件、簡報、設計、儀表板、motion；依方案能看到的不同。
> - 實測：目前帳號可用 7 種 artifact 類型：Data、Design、Design System、Docs、Sheets、Slides、Whiteboard，**沒有 Motion**。
> - 需要 Pro、Max、Ultra、Team 或 Enterprise 方案，以及 desktop 1.13576.0 以上；Amazon Bedrock、Google Cloud、Microsoft Foundry 不支援（官方文件）。

---
## 1. 它是什麼

### 1.1 官方文件的定義

- 一個 live、可互動的網頁，Claude Code 從你的 session 發布到 claude.ai 上的私人網址。
- 需要用 `/login` 登入的 session。
- `Ctrl+]` 重新打開最近一個 artifact，`/artifacts` 列出全部。

> 和一般的檔案輸出不同：artifact 不是存在專案資料夾裡的 `.html`，而是 claude.ai 上的一頁，可以分享（推論，依定義）。

---
## 2. 有哪些類型

### 2.1 影片 B 的五類

| 類型 | 影片 B 的說明 |
|---|---|
| 文件 | 像 Google Docs，Claude Docs 自動幫你寫文章 |
| 簡報 | 像 Google Slides，做 PowerPoint |
| 設計 | 像 Canva，設計網頁或要呈現的內容 |
| 儀表板 | 各式各樣的儀表板 |
| motion | 用 code 做影片和動畫 |

方案差異（引自影片 B，未實測）：
- 免費版：只看得到前 3 類（文件、簡報、設計）。
- 付費個人方案（Pro、Max）：前 4 類，多了儀表板。
- motion：目前只有 Team 和 Enterprise；影片說個人付費方案「應該很快」會有。
- 原本獨立的 Claude Design 會在今年 12 月關閉，併進 artifact 的「設計」類型。

---
### 2.2 實測：目前帳號可用的類型

用 Artifact 工具列出這個帳號可用的類型（`action: list`、`scope: types`）：

| 類型 | 說明（節錄自類型描述） | 對應影片 B 的 |
|---|---|---|
| Docs | 可共同編輯的文件，匯出 `.docx`、PDF、Markdown | 文件 |
| Slides | 16:9 或 4:3 的簡報 | 簡報 |
| Design | 網站、畫面、海報的設計畫布 | 設計 |
| Data | 儀表板、指標頁、KPI 追蹤 | 儀表板 |
| Sheets | 有公式的試算表，下載成 `.xlsx` | — |
| Design System | 品牌的色彩、字體、元件 | — |
| Whiteboard | 多人即時協作的白板 | — |

- 影片 B 的四類都有對應；**Motion 不在清單裡**，和影片說的「motion 只有 Team / Enterprise」一致（推論，不知道這個帳號的方案）。
- 多出來的 Sheets、Design System、Whiteboard，影片沒有提到。

> [!note] 和影片的差異
> 影片 B 說有五類；這個帳號實測有 7 種類型，其中 4 種對得上影片，Motion 沒有，另外多了 3 種。類型清單依帳號而定，不同方案看到的可能不同。

---
## 3. AI 驅動的 artifact 與分享

### 3.1 在 artifact 裡內嵌 Claude 對話框

影片 B 的操作：
- Settings › 功能 › 打開「AI 驅動成品」。
- 之後做出來的儀表板，裡面可以內建一個 Claude 對話框，直接在儀表板上提問。
- 適合很多人一起看同一個儀表板的情境。

```mermaid
flowchart LR
    S["Settings：打開 AI 驅動成品"] --> D["做一個儀表板 artifact"]
    D --> C["儀表板裡出現 Claude 對話框"]
    C -->|"同事打開同一頁"| Q["在儀表板上直接問 Claude"]
```

- 引自影片 B（示意），本篇沒有建立 artifact 測試。

---
### 3.2 分享

- 影片 B：這些 artifact 都可以分享給同事或客戶。
- 官方文件：artifact 一開始是私人的網址（private URL）。
- 分享的權限怎麼設定，本篇未查證。

---
## 4. 限制

- **方案差異沒有實測**：<u>Section 2.1</u> 的方案對照全部引自影片 B；這個帳號是什麼方案，本篇沒有查。
- **沒有實際建立 artifact**：只列了可用類型，沒有發布任何一頁。
- 官方文件的網路設定提到 artifact 可以從 `cdnjs.cloudflare.com` 載入 JavaScript 函式庫，在受限網路環境需要放行（未實測）。
