---
title: Claude Code memory — 用 junction 接到 dotfiles repo
aliases: [memory junction, dotfiles memory sync, memory-map.json]
tags: [claude-code, memory, dotfiles, junction, windows]
created: 2026-11-30
related: ["[[claude-code/memory/00-concept]]", "[[03-imports]]"]
---

# 用 junction 把 memory 接到 dotfiles repo

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Python 3.14.2
> - 路徑佔位：`<home>` = `C:\Users\jthlee`，`<dotfiles>` = `<home>\dotfiles`（private git repo），`<lab>` = scratchpad 裡的沙盒資料夾
> - 前置：memory 放在哪、怎麼載入，見 [00-concept.md](00-concept.md)。

> [!summary] TL;DR
> - Claude Code 讀寫的路徑不變（`~/.claude/projects/<dir>/memory/`），只是把 `memory` 換成 **junction**，實際檔案放在 `<dotfiles>\claude\memory\<name>\`。
> - Claude 新寫的 memory 會落進 repo，但**不會自動 commit**，要自己 commit + push，其他裝置 `git pull`。
> - `~/.claude/CLAUDE.md` 也改成一行 `@~/dotfiles/claude/CLAUDE.md`，內容在 repo。
> - 拆 junction 用 `rmdir <path>`（不加 `/s`）：實測只移除連結，repo 裡的檔案還在。
> - WSL 還沒套用：兩邊 `MEMORY.md` 內容不同，要先決定留哪份。

---
## 1. 為什麼要這樣做

依 [00-concept.md](00-concept.md)：

- Memory 只存在這台電腦的 `~/.claude/projects/` 底下。
- 換一台電腦，或從 WSL 開 session，就是另一份空的 memory。

想讓 memory 跟著 git 走，又不想改 Claude Code 的任何設定，做法是：

- 路徑留在原地，讓 Claude Code 照舊讀寫。
- 把那個路徑換成指向 repo 的連結。

<br/>

> **Junction 是什麼**：
>
> Windows 的目錄連結（`mklink /J` 建立）。程式打開 `memory\MEMORY.md`，檔案系統自動導到連結的目標資料夾。
> - 和 symlink 的差別：junction 只能連資料夾、只能連本機磁碟，但**不需要系統管理員權限或開發人員模式**。
> - `dir /AL` 會把它標成 `<JUNCTION>`；Git Bash 的 `ls -la` 會顯示成 `memory -> /c/...`（實測，見 <u>Section 3.1</u>）。

---
## 2. 改了什麼

### 2.1 圖解：改之前

```mermaid
flowchart LR
    S["在 notes 開 session"] --> P["~/.claude/projects/c--...-notes/memory/<br>一般資料夾"]
    P --> F["MEMORY.md<br>feedback_respond_in_chinese.md"]
    F -.->|"⚠️ 只在這台電腦"| X["其他裝置看不到"]
```

- Memory 存在這台電腦的 home 底下，不在 notes repo 裡，所以不會跟著 repo 同步到其他裝置。

---
### 2.2 圖解：改之後

```mermaid
flowchart LR
    S["在 notes 開 session"] --> P["~/.claude/projects/c--...-notes/memory<br>junction"]
    P ==>|"檔案系統自動導向"| R["~/dotfiles/claude/memory/notes/"]
    R --> F["MEMORY.md<br>feedback_respond_in_chinese.md"]
    R ==>|"commit + push，其他裝置 git pull"| G["private git repo"]
```

- Claude Code 那一側（左邊兩格）和改之前完全一樣，差別只在 `memory` 變成連結。
- 同步靠的是 git，不是 junction；junction 只負責讓檔案落在 repo 裡。

---
### 2.3 完整的目錄結構

```text
<home>\.claude\
├── CLAUDE.md                                   ← 只剩一行 @~/dotfiles/claude/CLAUDE.md
├── projects\
│   ├── C--Users-jthlee-Documents-Jason-codespace-dev-AsistAi\
│   │   ├── <session>.jsonl                     ← 不變，不進 repo
│   │   └── memory  ⇒ junction ─┐
│   └── c--Users-jthlee-Documents-Jason-storage-notes\
│       ├── <session>.jsonl
│       └── memory  ⇒ junction ─┼─┐
└── backups\dotfiles-setup\20261130-103905\     ← 原本的 CLAUDE.md 和兩個 memory 資料夾
                                │ │
<dotfiles>\                     │ │             ← private git repo
├── setup\setup.py / setup.ps1 / setup.sh
└── claude\                     │ │
    ├── CLAUDE.md               │ │             ← 全域指示的真正內容
    ├── memory-map.json         │ │             ← 專案名稱 → 各裝置的 cwd
    ├── settings.shared.json                    ← 要合併進 settings.json 的共用 key
    └── memory\                 │ │
        ├── asistai\  ◀─────────┘ │
        └── notes\    ◀───────────┘
```

| | 原本 | 現在 |
|---|---|---|
| Claude Code 讀寫的路徑 | `~/.claude/projects/<dir>/memory/` | 一樣，不需要改任何設定 |
| 檔案實際存放處 | 同一個路徑 | `<dotfiles>\claude\memory\<name>\` |
| Claude 新寫入的 memory | 只留在這台電腦 | 寫進 repo，commit + push 後其他裝置 `git pull` 拿得到 |
| `~/.claude/CLAUDE.md` | 完整內容 | 一行 `@import`，內容在 repo（`@` 語法見 [03-imports.md](../2_context-and-cost/claude-md/03-imports.md)） |
| Session transcript（`.jsonl`） | `~/.claude/projects/<dir>/` | 不變，不進 repo |

---
## 3. setup.py 怎麼接

### 3.1 `memory-map.json`：哪些專案要接

```json
{
  "asistai": {
    "windows": "C:\\Users\\jthlee\\Documents\\Jason-codespace\\dev\\AsistAi",
    "wsl": "/mnt/c/Users/jthlee/Documents/Jason-codespace/dev/AsistAi"
  },
  "notes": {
    "windows": "c:\\Users\\jthlee\\Documents\\Jason-storage\\notes",
    "wsl": "/mnt/c/Users/jthlee/Documents/Jason-storage/notes"
  }
}
```

- Key（`notes`）是 repo 裡的資料夾名稱：`<dotfiles>\claude\memory\notes\`。
- 每個裝置一個 cwd，因為同一個專案在 Windows 和 WSL 的編碼結果不同（[00-concept.md](00-concept.md) <u>Section 1.3</u>）。
- 只有這裡列出的專案會被接；其他專案的 memory 仍然是一般資料夾。

`setup.py` 對每一筆做的事：

1. 用 `re.sub(r"[^A-Za-z0-9]", "-", cwd)` 算出 project 資料夾名稱。
    - Windows 上找資料夾時不分大小寫，所以 `c--...` 也找得到。
2. 如果 `memory` 已經是連到 repo 的連結 → `[ok]`，跳過。
3. 如果是一般資料夾，逐檔和 repo 比對：
    - repo 沒有的檔案 → 複製進 repo（`[merge]`）。
    - 同名但內容不同 → `[CONFLICT]`，這個專案整個不動，等你決定。
4. 把原本的 `memory` 搬到 `~/.claude/backups/dotfiles-setup/<timestamp>/`。
5. 建立連結：Windows 用 `cmd /c mklink /J`，其他平台用 `os.symlink`。

**實測**，接好之後的狀態：

```text
$ cmd //c "dir /AL <home>\.claude\projects\c--Users-jthlee-Documents-Jason-storage-notes"
11/30/2026  10:39 AM    <JUNCTION>     memory [C:\Users\jthlee\dotfiles\claude\memory\notes]

$ ls -la ~/.claude/projects/*/ | grep memory     # 節錄
lrwxrwxrwx 1 jthlee 1049089 46 Nov 30 10:39 memory -> /c/Users/jthlee/dotfiles/claude/memory/asistai
lrwxrwxrwx 1 jthlee 1049089 44 Nov 30 10:39 memory -> /c/Users/jthlee/dotfiles/claude/memory/notes
drwxr-xr-x 1 jthlee 1049089  0 Nov 30 09:15 memory       ← 沒列在 memory-map.json 的專案，仍是一般資料夾
```

---
### 3.2 怎麼執行

預設是 dry-run，只印出會做什麼：

```powershell
python $HOME\dotfiles\setup\setup.py
```

確認沒問題再寫入：

```powershell
python $HOME\dotfiles\setup\setup.py --apply
```

| 參數 | 作用 |
|---|---|
| `--apply` | 真的寫入；沒加就是 dry-run |
| `--device <key>` | 指定 `memory-map.json` 裡要用哪個裝置的 cwd；預設自動判斷 `windows` / `wsl` |
| `--skip claude-md\|memory\|settings` | 跳過某一步，可重複 |
| `--claude-home <path>` | 指向別的 `.claude` 資料夾，可拿來在沙盒測試 |

**實測**：已經接好之後再跑一次 dry-run，全部 `[ok]`，不會重複建立：

```text
Repo        : C:\Users\jthlee\dotfiles
Claude home : C:\Users\jthlee\.claude
Device      : windows
Mode        : DRY-RUN

CLAUDE.md
  [ok] already imports @~/dotfiles/claude/CLAUDE.md
Memory
  [ok] asistai: C:\Users\jthlee\.claude\projects\C--Users-jthlee-Documents-Jason-codespace-dev-AsistAi\memory already links to repo
  [ok] notes: C:\Users\jthlee\.claude\projects\c--Users-jthlee-Documents-Jason-storage-notes\memory already links to repo
settings.json
  [ok] shared keys already present

Dry-run only. Re-run with --apply to write.
```

---
## 4. 驗證

### 4.1 透過 junction 寫入，檔案會落在 repo

在 `<lab>` 建一個假的 `projects\proj\memory` junction，指向假的 `repo\memory\notes`，再從連結那一側寫檔。**實測**：

```text
$ cmd //c "mklink /J <lab>\projects\proj\memory <lab>\repo\memory\notes"
Junction created for <lab>\projects\proj\memory <<===>> <lab>\repo\memory\notes

$ echo "- [x](x.md) — test" > projects/proj/memory/MEMORY.md
$ ls repo/memory/notes
MEMORY.md
$ cat repo/memory/notes/MEMORY.md
- [x](x.md) — test
```

> 寫的是 `projects\proj\memory\MEMORY.md`，檔案出現在 `repo\memory\notes\`。Claude Code 寫 memory 就是這條路。

---
### 4.2 新 session 有讀到 repo 裡的內容

- **CLAUDE.md**：`~/.claude/CLAUDE.md` 只有 `@~/dotfiles/claude/CLAUDE.md` 一行，這次 session 的系統提示裡出現了 `<dotfiles>\claude\CLAUDE.md` 的完整內容。
- **Memory**：系統提示裡的 `MEMORY.md` 內容是 `- [Respond in Chinese](feedback_respond_in_chinese.md) — ...`，和 `<dotfiles>\claude\memory\notes\MEMORY.md` 一致。

---
### 4.3 拆掉 junction 不會刪到 repo

接著在同一個 `<lab>` 移除連結，**實測**：

```text
$ cmd //c "rmdir <lab>\projects\proj\memory"     # 沒有輸出，exit code 0
$ ls projects/proj
（空）
$ ls repo/memory/notes
MEMORY.md
```

- 連結不見了，`repo\memory\notes\MEMORY.md` 還在。

> [!warning] 不要用會跟著連結遞迴刪除的方式
> - `rmdir <path>` 不加 `/s`：只移除連結本身（實測如上）。
> - 加了 `/s`，或其他會進入連結底下遞迴刪除的工具，可能把 repo 裡的 memory 一起刪掉（未實測，刻意不測）。

---
## 5. 限制與注意事項

### 5.1 新 memory 要自己 commit

Junction 只讓檔案落在 repo 裡。

- Claude 新寫的 memory 會出現在 `<dotfiles>` 的 `git status`，但不會自動 commit。
- 要由你 commit + push，其他裝置 `git pull` 後才看得到。

---
### 5.2 加新專案

1. 在 `memory-map.json` 加一筆，填各裝置的 cwd（填 git repo 根目錄，理由見 [00-concept.md](00-concept.md) <u>Section 2.2</u>）。
2. 重跑 `setup.py --apply`。原本的 memory 會先合併進 repo，再換成連結。

---
### 5.3 WSL 尚未套用

- WSL 的 notes `MEMORY.md` 和 repo 的版本不同，直接跑會在 notes 這筆得到 `[CONFLICT]`（依 `setup.py` 的比對邏輯推論，未在 WSL 實測）。
- 先決定保留哪一份，再在 WSL 執行：

```bash
sh /mnt/c/Users/jthlee/dotfiles/setup/setup.sh --apply
```

---
### 5.4 跨裝置衝突

兩台裝置同時改了同一個 memory 檔，`git pull` 時就是一般的 merge conflict，照 git 的方式解決。

- 最容易撞的是 `MEMORY.md`，因為每新增一筆 memory 都會在這裡加一行（推論）。
