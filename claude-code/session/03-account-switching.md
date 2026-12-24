---
title: Claude Code session — 換帳號後為什麼看不到舊 session
aliases: [account switching, 換帳號, sidebar missing sessions]
tags: [claude-code, session, desktop-app, account]
created: 2026-11-30
related:
  - "[[02-desktop-metadata]]"
  - "[[04-sync-scenarios]]"
---

# 換帳號後，為什麼 desktop 看不到舊 session

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Windows 使用者 `jthlee`、兩個 Claude 帳號
> - 路徑佔位同 [00-cli-vs-desktop.md](00-cli-vs-desktop.md)：`<app>`、`<acctA>`（舊帳號）、`<acctB>`（目前帳號）

> [!summary] TL;DR
> - Desktop 側欄只讀**目前帳號**資料夾裡的 `local_*.json`；換到帳號 B，帳號 A 的檔案就不會被讀。
> - Transcript 一直都在 `<home>\.claude\projects\`，沒有搬也沒有刪。
> - CLI 的 `claude --resume` 直接列 `projects\<cwd>\` 的 transcript，沒有帳號這一層，所以看得到（原文觀察，本篇未重測）。
> - 要讓帳號 B 的側欄出現帳號 A 的 session，只需要複製 `local_*.json`，見 [04-sync-scenarios.md](04-sync-scenarios.md)。

---
## 1. 圖解

### 1.1 問題：帳號 B 開啟側欄

```mermaid
flowchart TD
    B["Desktop 以帳號 B 登入"] -->|"只讀這個資料夾"| MB["claude-code-sessions/acctB/org/"]
    MB -->|"沒有帳號 A 的 local_*.json"| X["⚠️ 側欄看不到 A 的 session"]
    MA["claude-code-sessions/acctA/org/<br>44 個 local_*.json"] -.->|"不會被讀"| X
    T["~/.claude/projects/<br>A 的 44 個 .jsonl 都還在"]
    CLI["CLI：claude --resume"] -->|"直接列 projects/cwd/"| T
```

- 左邊（desktop）卡在 metadata：資料夾依帳號分開。
- 右邊（CLI）不經過 metadata，transcript 沒有依帳號分資料夾（[01-transcript.md](01-transcript.md) <u>Section 3.1</u>）。

---
### 1.2 解法：把 A 的 `local_*.json` 複製到 B 的資料夾

```mermaid
flowchart TD
    MA["acctA/org/local_00eae296-….json"] -->|"複製，內容不改"| MB["acctB/org/local_00eae296-….json"]
    MB -->|"cliSessionId + cwd"| T["projects/c--...-notes/00eae296-….jsonl<br>同一個檔，不用複製"]
    MB -->|"重新啟動 desktop app"| OK["帳號 B 側欄出現這個 session"]
```

- 能直接複製，是因為 `local_*.json` 裡沒有帳號欄位（[02-desktop-metadata.md](02-desktop-metadata.md) <u>Section 2.3</u>）。
- Transcript 不用動：兩個帳號指向同一個 `.jsonl`。

---
## 2. 實測：目前兩個帳號的狀態

用 `sync-all-desk-session` 跑 dry-run（不寫入），從 `<acctA>` 比對到 `<acctB>`：

```text
Sessions root : <app>\claude-code-sessions
Target        : <acctB>/<org>
Sources       : <acctA>/<org>
To copy       : 5
To update     : 0 (pass --update to enable)
Already same  : 34
Target newer / differs, kept : 5
No transcript, skipped       : 0

Dry-run only. Re-run with --apply to write.
```

- 兩個帳號各 44 個 `local_*.json`，其中 39 個 `cliSessionId` 相同，也就是之前已經同步過（實測）。
- `Already same 34`：內容完全相同。
- `Target newer / differs, kept 5`：兩邊內容不同，工具保留 B 的版本。成因應該是複製過去後，帳號 B 又在那 5 個 session 上繼續用（推論）。
- `To copy 5`：帳號 A 有、B 還沒有的 session。

> 複製之後兩份 metadata 各自更新，互不同步；要用 A 的新版覆蓋，得加 `--update`（引自 skill 文件，未實測）。

---
## 3. 要注意的事

### 3.1 不要用兩個帳號同時接續同一個 session

> [!warning] 兩邊寫的是同一個 `.jsonl`
> 帳號 A、B 的 `local_*.json` 都指向同一個 transcript。兩個帳號同時在這個 session 上對話，兩邊會同時往同一個檔寫入，可能發生 race condition，transcript 錯亂。

---
### 3.2 換帳號不影響 CLAUDE.md 和 memory

- 兩者依 cwd / git repo 載入，不屬於帳號，也不屬於 session（[../memory/00-concept.md](../memory/00-concept.md)）。
- 已經在跑的 session 要重新啟動（接續或開新的），才會讀到 CLAUDE.md 或 memory 的新版。

---
### 3.3 Remote MCP connector 可能失效

Session 的 `remoteMcpServersConfig` 記的是帳號 A 的 connector；在帳號 B 接續時可能用不了（推論，未實測）。
