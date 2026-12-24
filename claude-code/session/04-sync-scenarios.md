---
title: Claude Code session — 不同情境下怎麼同步
aliases: [session sync, sync-wsl, sync-all-desk-session]
tags: [claude-code, session, sync, wsl, desktop-app]
created: 2026-11-30
related:
  - "[[03-account-switching]]"
  - "[[01-transcript]]"
  - "[[01-dotfiles-junction]]"
---

# 不同情境下，session 要怎麼同步

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Python 3.14.2
> - 兩個 skill 都在自己的 `jason-plugins` marketplace 的 `sync` plugin 裡（`plugins/sync/skills/`）。
> - 本篇只實測了 `sync-all-desk-session` 的 dry-run（[03-account-switching.md](03-account-switching.md) <u>Section 2</u>），其餘行為引自兩個 skill 的 `SKILL.md` 和 README。

> [!summary] TL;DR
> - 先問兩個問題：transcript 是否已經共用？要不要讓 desktop 側欄看得到？
> - 同一個 Windows 使用者換 Claude 帳號 → transcript 已共用，只複製 metadata：`/sync:sync-all-desk-session`。
> - WSL ↔ Windows → 複製 transcript 並改寫 `cwd`：`/sync:sync-wsl`；WSL 沒有 desktop，不處理 metadata。
> - 不同 Windows 使用者、不同電腦 → 兩個 skill 都不涵蓋；不同電腦不建議同步 transcript。

---
## 1. 判斷流程

```mermaid
flowchart TD
    Q["想在別處接續這個 session"] --> A{"同一個 Windows 使用者？"}
    A -->|"是：換成帳號 B 登入 desktop"| S1["transcript 已共用<br>/sync:sync-all-desk-session"]
    A -->|"是：改從 WSL 開"| S2["cwd 編碼不同、~/.claude 不同<br>/sync:sync-wsl"]
    A -->|"否：另一個 C:\Users\name"| S3["⚠️ 兩個 skill 都不涵蓋<br>系統管理員權限複製 + 改寫路徑"]
    A -->|"否：另一台電腦"| S4["⚠️ 不建議同步 transcript"]
```

- 第一個分岔看的是「transcript 是不是已經在同一個 `projects\` 資料夾」：只有換帳號這條是。
- WSL 雖然也在同一台電腦、同一個 Windows 使用者，但 WSL 的 `~/.claude` 是 Linux 那邊的資料夾（[../memory/00-concept.md](../memory/00-concept.md) <u>Section 1.3</u>）。

---
## 2. 各情境要處理什麼

| 情境 | Transcript | Desktop metadata | 方法 |
|---|---|---|---|
| 同一個 Windows 使用者，換 Claude 帳號 | 已共用 | 要複製 | `/sync:sync-all-desk-session` |
| WSL ↔ Windows | 要複製並改寫 `cwd` | WSL 沒有 desktop | `/sync:sync-wsl` |
| 不同的 Windows 使用者 | 不共用，路徑也不同 | 不共用 | 不在兩個 skill 範圍內：用系統管理員權限複製，並改寫 transcript 裡的路徑 |
| 不同電腦 | 不共用 | 不共用 | 不建議同步（檔案大、內容可能敏感、容易衝突） |

> 對照 memory：不同電腦之間，memory 可以用 junction 接到 git repo 同步（[../memory/01-dotfiles-junction.md](../memory/01-dotfiles-junction.md)），transcript 則不建議這樣做。

---
## 3. `/sync:sync-all-desk-session`：換帳號

### 3.1 做什麼

- 把其他帳號的 `local_*.json` 複製到目前帳號的資料夾；transcript 不動。
- 目前帳號取自 `CLAUDE_CODE_ACCOUNT_UUID` / `CLAUDE_CODE_ORGANIZATION_UUID`，沒有的話讀 `config.json`（[02-desktop-metadata.md](02-desktop-metadata.md) <u>Section 3</u>）。

---
### 3.2 怎麼執行

```text
/sync:sync-all-desk-session [--apply] [--update] [--undo]
```

| 參數 | 作用 |
|---|---|
| （無） | dry-run，只列出計畫 |
| `--apply` | 複製目前帳號還沒有的 session |
| `--update` | 另外把來源 `lastActivityAt` 比較新的 session 覆蓋過來（舊版先備份） |
| `--undo` | 還原最近一次 `--apply`（manifest 在 `<home>\.claude\backups\desk-session-sync\<timestamp>\`） |

---
### 3.3 限制（引自 skill 文件）

- 不複製 `deleted_*` 和 `archived-sessions.idx`。
- 找不到 transcript 的 session 會跳過。
- 從沒在 desktop 開過的純 CLI session 沒有 `local_*.json`，不會被處理。
- 完成後要重新啟動 desktop app，側欄才會出現。

---
## 4. `/sync:sync-wsl`：WSL ↔ Windows

### 4.1 做什麼

- 把每個 session 的 `<id>.jsonl` 和 `<id>\` 資料夾複製到另一邊，改寫裡面的 `cwd`（`/mnt/c/...` ↔ `C:\...`）。
- 兩邊都有同一個 session 時，保留較長的那份；被覆寫的檔案先備份。
- 不同步：`memory\`、`file-history\`、`history.jsonl`、設定檔、desktop metadata。

---
### 4.2 怎麼執行

```text
/sync:sync-wsl [--apply] [--include-active]
```

| 參數 | 作用 |
|---|---|
| （無） | dry-run |
| `--apply` | 實際複製 |
| `--include-active` | 連 5 分鐘內有修改（視為進行中）的 session 也複製；預設跳過 |

---
### 4.3 限制（引自 skill 文件）

- 複製到 WSL 的 session 只能在 WSL 用 CLI 接續，WSL 沒有 desktop。
- 從 WSL 複製到 Windows 的 session，可以用 CLI `/resume`；會不會出現在 desktop 側欄未實測（取決於 `fromCliTranscript` 的收錄條件，[02-desktop-metadata.md](02-desktop-metadata.md) <u>Section 2.3</u>）。
- `cwd` 是 WSL 專屬路徑（`/`、`/home/...`）的 session，Windows 打不開，會跳過。
- 兩邊在上次同步後各自長大的 session 算 conflict，兩份都不動，由你決定留哪份。

---
## 5. 共通注意事項

> [!warning] 複製之後就是兩份，各自更新
> - 換帳號：兩個帳號的 `local_*.json` 之後互不同步；但兩者指向同一個 `.jsonl`，不要同時接續（[03-account-switching.md](03-account-switching.md) <u>Section 3.1</u>）。
> - WSL ↔ Windows：transcript 本身變成兩份，兩邊各自接續後再同步，就會變成 conflict。

- 兩個 skill 都依賴 desktop / Claude Code 沒有公開文件的資料夾結構，更新後可能失效。
