---
title: Claude 2.0 — 新的 slash command 與 mods
aliases: [output style, doctor, skill-doctor, mods, mod, handoff mod]
concept: claude2.0
topic: slash-commands-and-mods
tags: [claude-code, desktop-app, claude2.0, slash-command, mods]
created: 2026-11-30
related: ["[[claude-code/claude2.0/00-overview]]", "[[03-context-and-cost]]", "[[slash-cmd]]"]
---

# 新的 slash command 與 mods：改變 Claude 的工作方式

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Claude Code CLI 2.1.332
> - 來源縮寫見 [00-overview.md](00-overview.md)：影片 A、影片 B、官方文件。
> - `/advisor`、`/insights` 和 context 有關，寫在 [03-context-and-cost.md](03-context-and-cost.md)。

> [!summary] TL;DR
> - **output style**：改變 Claude 回答的語氣和詳細程度，例如「當我是小學生」（引自影片 B）。
> - **`/doctor`**：檢查整個環境的健康狀態（plugin、MCP 等）；CLI 也有 `claude doctor`，但完整檢查和修復要在 session 裡跑 `/doctor`（實測，CLI help）。
> - **`/skill-doctor`**：列出所有 skill，依用不用開關（引自影片 B，未實測）。
> - **Mods**：自訂 Claude Code 的介面和行為，從 `~/.claude/skills/` 載入（官方文件）；本機沒有自己做或另外安裝的 mod（實測）。

---
## 1. 為什麼要注意

影片 B 的說法：除了對話之外，改版加了很多 slash command，讓你不用寫程式就能調整 Claude 的回答方式、檢查環境、管理 skill。Mods 再往前一步，連介面都能改。

> 這些功能的共通點：改的是「Claude 怎麼工作」，不是「這次要做什麼」。

完整的 slash command 列表見 [../0_summary/slash-cmd.md](../0_summary/slash-cmd.md)；本篇只寫兩支影片提到的。

---
## 2. Slash command

### 2.1 Output style：改變回答方式

影片 B 的例子：
- 覺得 Claude 講太多、太複雜、術語太多。
- 用 output style 告訴它「以後把我當小學生講，用奶奶也聽得懂的話」。
- 之後每個回答都會用簡單、明瞭的句子。

**實測**：
- `~/.claude/settings.json` 目前沒有 `outputStyle` 設定，用的是預設。
- 這個 desktop session 可用的工具裡有 `set_session_output_style`，所以 output style 可以針對單一 session 設定（依工具名稱推論）。
- 讀過的官方文件沒有寫 output style。

---
### 2.2 `/doctor`：檢查環境

- 影片 B：驗證整個環境的健康程度，包括 plugin、MCP。
- 影片 A 的 hashtag 也有 `#Claudedoctor`。

**實測**，`claude --help` 的 `doctor` 說明（節錄）：

```text
doctor    Check the health of your Claude Code installation. Reads settings files in
          the current directory without a trust prompt. For a full checkup that can also
          fix issues, run /doctor in a session.
```

| 形式 | 做什麼 |
|---|---|
| `claude doctor`（終端機） | 檢查安裝狀態，讀目前資料夾的設定檔 |
| `/doctor`（session 裡） | 完整檢查，也能修問題 |

- 兩者的差別引自 help 文字；本篇沒有實際執行任何一個。

---
### 2.3 `/skill-doctor`：管理 skill

- 影片 B：列出所有 skill，依平常用不用，隨時開關。
- 本 session 內建 `claude-code-guide` agent 的說明裡提到「`/skill-doctor` report」，所以這個指令存在（推論），未實際執行。
- 讀過的官方文件沒有寫。

---
## 3. Mods：自訂介面和行為

### 3.1 官方文件怎麼說

- Mod 可以在 Claude Code 裡畫自己的介面，也能改 Claude Code 原本畫的部分。
- Mods 在 session 啟動時，從 `~/.claude/skills/` 載入。
- 版本需求（Code 分頁）：

| 功能 | 需要的 Claude Code 版本 |
|---|---|
| 背景（backdrop）範例 | v2.1.323 以上 |
| 改 desktop app 的顏色 | v2.1.324 以上 |
| `Shader` 背景 | v2.1.326 以上 |

- 本機 CLI 是 2.1.332，以上都符合（實測版本號）。

---
### 3.2 影片 B 的例子：handoff mod

影片 B 自己做的 mod（放在他的設定指南 PDF 裡，本篇沒有取得）：

```mermaid
flowchart LR
    A["長 session：累積很多記憶和程式"] -->|"按 hand off"| B["整理成一個資料夾：<br>做過什麼、之後要做什麼"]
    B -->|"開新 session 或新 project"| C["讀這個資料夾就能接著做"]
    C -->|"省下的"| D["不用重讀全部舊對話的 token"]
```

- 引自影片 B（示意）。
- 同一個 mod 還有 **cache keeper**：畫面顯示「warm 60 分鐘」，一小時內回來繼續，只讀 cache，不從頭讀已經「放涼」的 context。
- 畫面上也顯示方案用量（「5 小時 13%」）和這個 session 的花費。

> Cache 為什麼會「放涼」、什麼會讓它失效，見 [../2_context-and-cost/00-prompt-cache-invalidation.md](../2_context-and-cost/00-prompt-cache-invalidation.md)。

---
### 3.3 實測：本機目前沒有 mod

```text
~/.claude/skills/
├── .trash\
└── synced\
    └── <org>_<acctA>\     ← 帳號同步下來的 skill：built-in-browser、chrome-browser、computer-use、deep-research、docs…
```

- 沒有自己做或另外安裝的 mod，只有 `synced\` 底下從帳號同步下來的內建 skill（`<acctA>` 的意思見 [../session/02-desktop-metadata.md](../session/02-desktop-metadata.md) <u>Section 1.1</u>）。
- 這些同步的 skill 裡有沒有 mod，本篇沒有逐一判斷。
- 這個 session 有一個 `plugin-authoring` skill，說明是「Make a mod」：可以請 Claude 幫忙做一個 mod（未實測）。

---
## 4. 限制

- **影片 A 只有 hashtag**：`#Claudebtw`、`#Claudedoctor`、`#ClaudeMods`，沒有內容可引用。
- **指令都沒有實際執行**：本篇的「實測」只到 help 文字、設定檔、工具清單這一層。
- 影片 B 的 mod 是他自己做的，不是內建功能。
