---
title: Claude Code session — CLI 和 desktop 存放方式的差異
aliases: [session storage, CLI vs desktop session, local_*.json]
tags: [claude-code, session, desktop-app, transcript]
created: 2026-11-30
related:
  - "[[01-transcript]]"
  - "[[02-desktop-metadata]]"
  - "[[session-and-context-storage]]"
---

# CLI 和 desktop 的 session 存放方式有什麼不同

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Claude Code CLI 2.1.332、Python 3.14.2（用來讀檔統計）
> - 路徑佔位：`<home>` = `C:\Users\jthlee`，`<app>` = `<home>\AppData\Local\Claude-Data\claude_<id>`，`<acctA>` / `<acctB>` = 兩個 Claude 帳號的 uuid（A 是舊帳號，B 是目前帳號）
> - Desktop 的資料夾結構沒有公開文件，app 更新後可能改變。

> [!summary] TL;DR
> - 一個 session ＝ **transcript**（`.jsonl`，對話內容）＋ desktop 才有的**側欄 metadata**（`local_*.json`）。
> - CLI 只寫 transcript；desktop 寫**同一個位置、同一種格式**的 transcript，再多寫一份依帳號分開的 metadata。
> - 本機 132 個 transcript 裡，`entrypoint` 是 `cli` 的 107 個、`claude-desktop` 的 24 個、`sdk-cli` 的 1 個，全部放在 `<home>\.claude\projects\`（實測）。
> - 所以換帳號後 desktop 側欄看不到舊 session，CLI 的 `claude --resume` 卻看得到，見 [03-account-switching.md](03-account-switching.md)。

---
## 1. 為什麼要分清楚

> 在 desktop 開的 session，換了帳號就從側欄消失了，對話是不是不見了？

沒有不見。消失的只是側欄的 metadata，對話內容（transcript）還在原處。

要判斷「哪些東西會跟著帳號走、哪些不會」，得先知道 CLI 和 desktop 各寫了什麼、寫在哪。

---
## 2. 兩邊各寫什麼

### 2.1 圖解：同一個 notes session，CLI 和 desktop 各寫到哪

```mermaid
flowchart LR
    CLI["CLI：在 notes 執行 claude"] -->|"寫入"| T["~/.claude/projects/c--...-notes/<br>cliSessionId.jsonl"]
    DESK["Desktop Code 分頁：在 notes 開 session"] -->|"寫入同一種格式"| T
    DESK -->|"另外寫入"| M["Claude-Data/claude_id/claude-code-sessions/<br>acctB/org/local_id.json"]
    M -.->|"cliSessionId + cwd 指向"| T
```

- CLI 和 desktop 的 transcript 落在同一個資料夾、格式相同，CLI 可以接續 desktop 開的 session，反過來也行（desktop 透過 `fromCliTranscript` 收進側欄，見 [02-desktop-metadata.md](02-desktop-metadata.md)）。
- 只有 desktop 多一條線到 `local_*.json`，而且路徑裡帶著帳號 uuid。

---
### 2.2 整體目錄結構

```text
<home>\
├── .claude\                                   ← CLI 和 desktop 共用，所有 Claude 帳號共用
│   ├── CLAUDE.md
│   └── projects\
│       └── <編碼後的 cwd>\                    ← 例：c--Users-jthlee-Documents-Jason-storage-notes
│           ├── <cliSessionId>.jsonl           ← transcript（每則訊息、tool call）
│           ├── <cliSessionId>\                ← subagent transcript、tool-results\
│           └── memory\
│
└── AppData\Local\Claude-Data\                 ← 只有 desktop app 使用
    └── claude_<id>\                           ← 這個 Windows 使用者的 app 資料
        ├── config.json                        ← lastKnownAccountUuid 等
        ├── scratch-workspaces\<acct>\<org>\…  ← 「No folder」session 的暫存資料夾
        └── claude-code-sessions\
            ├── <acctA>\<org>\                 ← 帳號 A 的側欄
            │   ├── local_<id>.json            ← 一個 session 一個檔
            │   ├── deleted_<id>               ← 已刪除的 session
            │   ├── archived-sessions.idx      ← 封存索引
            │   ├── scheduled-tasks.json
            │   └── waiting-input
            └── <acctB>\<org>\                 ← 帳號 B 的側欄
                └── local_<id>.json …
```

**實測**，`claude-code-sessions\` 底下兩個帳號資料夾的內容：

| 帳號 | `local_*.json` | `deleted_*` | 其他 |
|---|---|---|---|
| `<acctA>`（舊） | 44 | 9 | `archived-sessions.idx`、`scheduled-tasks.json`、`waiting-input` |
| `<acctB>`（目前） | 44 | 5 | 同上 |

<br/>

> **「No folder」session 也有 transcript**：
>
> Desktop 不指定資料夾開 session 時，cwd 是 `<app>\scratch-workspaces\<acct>\<org>\…` 底下的暫存資料夾。
> - **實測**：`~/.claude/projects/` 裡有 `C--Users-jthlee-AppData-Local-Claude-Data-claude-...-scratch-workspaces-<acct>-<org>-...` 這類資料夾，就是這些 session 的 transcript。
> - 路徑裡帶著帳號 uuid，但那只是 cwd 碰巧含有 uuid，不是依帳號分區（推論）。

---
## 3. 逐項對照

| 項目 | CLI | Desktop（Code 分頁） |
|---|---|---|
| Transcript 位置 | `<home>\.claude\projects\<cwd>\<id>.jsonl` | 同左 |
| Transcript 裡的 `entrypoint` | `cli`（107 個） | `claude-desktop`（24 個） |
| Transcript 裡的 `session-owner` 紀錄 | 107 個裡有 93 個 | 24 個裡只有 1 個 |
| 側欄 metadata | 沒有 | `local_<id>.json`，依帳號分資料夾 |
| 標題、封存、permission mode 存哪 | transcript 裡的事件（例如 `custom-title`、`ai-title`、`permission-mode`） | 主要在 `local_*.json`，transcript 也有部分事件 |
| 列出 session 的方式 | `claude --resume` 讀 `projects\<cwd>\` | 側欄讀目前帳號的 `local_*.json` |
| 換帳號後 | 看得到（原文觀察，本篇未重測） | 看不到舊帳號的 session（實測，見 [03-account-switching.md](03-account-switching.md)） |

- 數字是對 `<home>\.claude\projects\` 全部 132 個 `.jsonl` 統計的結果（實測）。
- `session-owner` 是 transcript 裡記錄帳號 uuid 的事件，細節見 [01-transcript.md](01-transcript.md) <u>Section 3.2</u>。
- 「CLI 的 session-owner 比較多」是本機現況；成因（版本差異、登入方式）未查證。

---
## 4. 限制與細節

- **CLAUDE.md 和 memory 不屬於 session**：兩者在 session 啟動時依 cwd（memory 依 git repo）載入，不存在 transcript 或 metadata 裡，見 [../memory/00-concept.md](../memory/00-concept.md)。
- **Desktop 結構可能變**：`local_*.json` 的欄位、資料夾層級都沒有公開文件，本篇只代表 desktop app 6.28899.6 的狀態。
- 和既有筆記的關係：transcript 位置與 `/resume` 的一般說明，見 [../1_basic/session-and-context-storage.md](../1_basic/session-and-context-storage.md)。
