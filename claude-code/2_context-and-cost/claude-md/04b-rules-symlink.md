---
title: CLAUDE.md 04b — 用 Symlink 跨專案共用 rules
aliases: [rules symlink, symlink]
tags: [claude-code, claude-md, rules]
created: 2026-08-06
related:
  - "[[04-rules]]"
  - "[[03-imports]]"
---

# 04b · 用 Symlink 跨專案共用 rules

> [!summary] TL;DR
> - 把 `.claude/rules/` 底下的子資料夾或單一檔案 symlink 到共用位置：規則只存一份，哪些專案吃到由你逐一決定。
> - Claude Code 照常讀取 symlink，循環連結會被偵測，不會無限遞迴。
> - Windows 要用 `New-Item -ItemType SymbolicLink` 或 `mklink /D`，需要 Developer Mode 或管理員權限。
> - symlink commit 進 git 後，隊友機器上沒有目標資料夾就會靜默斷掉；適合個人跨專案共用，團隊共用改用 submodule 或直接 commit。

---
## Symlink 是什麼

Symlink（符號連結）是檔案系統層級的「捷徑」：一個看起來像檔案或資料夾的指標，實際內容在別處。
- Claude Code 遇到它會照常讀取，不會因為是連結就跳過。

---
## 解決什麼問題

假設你有三個 RAG 專案，都該遵守同一套 Python 慣例。三種做法：

| 做法 | 問題 |
|---|---|
| 每個 repo 複製一份 | 改一次要改三次，很快就 drift |
| 放 `~/.claude/rules/` | 全域生效，不相關的專案也被灌到 |
| Symlink | 存一份，由各專案自己決定要不要連 |

第三種的好處是**精準**：規則只有一份實體，但哪些專案吃到由你逐一決定。

---
## 兩行指令拆解

```bash
ln -s ~/shared-claude-rules .claude/rules/shared
```

連整個資料夾。`~/shared-claude-rules/` 裡不管放幾個 `.md`，全部會被載入 —— 因為 `.claude/rules/` 是遞迴掃描所有 `.md` 檔的。之後往那個資料夾新增檔案，三個專案自動吃到。

```bash
ln -s ~/company-standards/security.md .claude/rules/security.md
```

連單一檔案。適合公司安規這種你只想拉特定一份、不想整包吃下的情況。

---
## 實際長相

```text
~/shared-claude-rules/          ← 實體，可以自己是個 git repo
├── python-style.md
└── testing.md

~/code/asistai/.claude/rules/
├── indexer.md                  ← 本專案專屬（實體檔案）
├── graph.md                    ← 本專案專屬
├── shared -> ~/shared-claude-rules      ← 連結
└── security.md -> ~/company-standards/security.md
```

Claude Code 掃 `.claude/rules/` 時，`shared/` 底下那兩個檔跟本地的 `indexer.md` 一視同仁。

「循環 symlink 會被偵測」是指 A 連到 B、B 又連回 A 這種情況不會讓它無限遞迴當掉。

---
## Windows 上要注意

你在 Windows，`ln -s` 是 Unix 指令。對應做法：

```powershell
# PowerShell，需要 Developer Mode 或系統管理員權限
New-Item -ItemType SymbolicLink -Path .claude\rules\shared -Target C:\Users\jthlee\shared-claude-rules
```

或用 cmd 的 `mklink /D`。開 Developer Mode 的話一般帳號就能建，不用每次開管理員視窗。

---
## 一個團隊協作上的陷阱

Symlink 進 git 之後，隊友 clone 下來會拿到一個指向 `~/shared-claude-rules` 的連結 —— 但他們機器上沒那個資料夾，連結就斷了。斷掉通常是靜默的，規則沒載入也不會報錯。

所以 symlink 比較適合**個人跨專案共用**。真的要團隊共用，git submodule 或直接把規則 commit 進 repo 會更可靠。