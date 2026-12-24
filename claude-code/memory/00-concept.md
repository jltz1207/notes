---
title: Claude Code memory — 存放位置與載入時機
aliases: [memory location, project dir encoding, MEMORY.md 載入]
tags: [claude-code, memory, auto-memory]
created: 2026-11-30
related:
  - "[[01-dotfiles-junction]]"
  - "[[05-auto-memory]]"
  - "[[session-and-context-storage]]"
---

# Claude Code memory：存放位置與載入時機

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Python 3.14.2（只用來跑編碼規則）
> - 路徑佔位：`<home>` = `C:\Users\jthlee`，`<notes>` = `<home>\Documents\Jason-storage\notes`
> - 標「推論」的部分是依觀察推斷，未查證官方文件。

> [!summary] TL;DR
> - 每個專案的 memory 在 `~/.claude/projects/<編碼後的路徑>/memory/`；編碼規則是**所有非英數字元換成 `-`**（實測）。
> - Session 開始時只載入 `MEMORY.md`（索引），個別 memory 檔需要時才讀。
> - Memory 資料夾以 **git repo 的根目錄**命名，不是 cwd：在 notes 的 worktree 開 session，memory 仍用 notes 那一份（實測）；transcript 才是依 cwd 分資料夾。
> - 同一個 repo 在 WSL（`/mnt/c/...`）和 Windows（`C:\...`）編碼結果不同，兩邊 memory 預設分開。
> - 把 memory 接到 git repo 跨裝置同步的實例，見 [01-dotfiles-junction.md](01-dotfiles-junction.md)。

Auto memory 本身（誰寫、200 行上限、開關）見 [05-auto-memory.md](../2_context-and-cost/claude-md/05-auto-memory.md)；這篇只講「放在哪」和「什麼時候載入」。

---
## 1. Memory 存在哪裡

### 1.1 一個專案一個資料夾

Claude Code 在 `~/.claude/projects/` 底下為每個專案開一個資料夾，transcript 和 memory 都放這裡：

```text
<home>\.claude\projects\
├── C--Users-jthlee-Documents-Jason-codespace-dev-AsistAi\
│   ├── <session>.jsonl                     ← transcript
│   └── memory\
│       ├── MEMORY.md                       ← 索引
│       └── no-exitplanmode-write-md-instead.md
└── c--Users-jthlee-Documents-Jason-storage-notes\
    ├── <session>.jsonl
    └── memory\
        ├── MEMORY.md
        └── feedback_respond_in_chinese.md
```

- `MEMORY.md`：每筆 memory 一行的索引，例如 `- [Respond in Chinese](feedback_respond_in_chinese.md) — always reply in Traditional Chinese ...`。
- 其他 `.md`：一個檔一筆 memory，內容在這裡。

---
### 1.2 資料夾名稱怎麼來：非英數字元一律換成 `-`

> 為什麼是 `c--Users-...`，兩個 `-`？

因為 `c:\` 的 `:` 和 `\` 各換成一個 `-`。用 Python 照這條規則跑（`re.sub(r"[^A-Za-z0-9]", "-", cwd)`），**實測**輸出：

```text
c:\Users\jthlee\Documents\Jason-storage\notes -> c--Users-jthlee-Documents-Jason-storage-notes
C:\Users\jthlee\Documents\Jason-storage\notes\.claude\worktrees\notes-refactor-claude -> C--Users-jthlee-Documents-Jason-storage-notes--claude-worktrees-notes-refactor-claude
C:\Users\jthlee\Documents\Jason-storage\notes\ai\agent -> C--Users-jthlee-Documents-Jason-storage-notes-ai-agent
/mnt/c/Users/jthlee/Documents/Jason-storage/notes -> -mnt-c-Users-jthlee-Documents-Jason-storage-notes
```

- 輸出和 `~/.claude/projects/` 底下真實存在的資料夾名稱一致（第 1、2 行都在 `ls` 結果裡）。
- `-` 本身也是非英數字元，但換成 `-` 結果不變，所以 `Jason-storage` 保持原樣。
- `.claude` 的 `.` 加上前面的 `\` 變成 `--claude`。

<br/>

> **為什麼 notes 開頭是小寫 `c`**：
>
> 第一次在 notes 開 session 時，cwd 的磁碟代號就是小寫 `c:`。
> - Windows 檔案系統不分大小寫，所以 `C--...-notes` 和 `c--...-notes` 對到同一個資料夾。
> - **實測**：這次 session 的系統提示寫的 memory 路徑是 `C--Users-jthlee-Documents-Jason-storage-notes\memory\`（大寫），磁碟上的資料夾是小寫 `c--...`，`MEMORY.md` 照樣載入。
> - 在 Linux / macOS 這類分大小寫的檔案系統上，兩者會是不同資料夾（推論）。

---
### 1.3 同一個 repo，WSL 和 Windows 是兩份

同一個 notes 資料夾：

| 從哪裡開 session | cwd | 編碼結果 |
|---|---|---|
| Windows | `c:\Users\jthlee\Documents\Jason-storage\notes` | `c--Users-jthlee-Documents-Jason-storage-notes` |
| WSL | `/mnt/c/Users/jthlee/Documents/Jason-storage/notes` | `-mnt-c-Users-jthlee-Documents-Jason-storage-notes` |

> 而且 WSL 的 `~/.claude` 是 Linux 的 home，和 Windows 的 `<home>\.claude` 本來就不是同一個資料夾。兩邊寫的 memory 互相看不到。

---
## 2. 什麼時候載入

### 2.1 圖解：在 notes 開 session

```mermaid
flowchart TD
    A["在 notes 開 session<br>cwd = c:\Users\jthlee\Documents\Jason-storage\notes"] -->|"① 取 git repo 根目錄，編碼"| B["~/.claude/projects/<br>c--Users-jthlee-Documents-Jason-storage-notes/memory/"]
    B -->|"② session 開始時自動載入"| C["MEMORY.md<br>1 行：Respond in Chinese"]
    B -.->|"③ Claude 判斷相關時才 Read"| D["feedback_respond_in_chinese.md"]
    C --> E["進入 context"]
    D -.-> E
```

- ② 是實線：`MEMORY.md` 每個 session 都進 context，這次 session 的系統提示裡就有它那一行。
- ③ 是虛線：個別 memory 檔不預先載入，Claude 看了索引覺得相關才讀。

---
### 2.2 決定用哪份 memory 的是 git repo，不是 cwd

> 在 notes 的 worktree（`<notes>\.claude\worktrees\notes-refactor-claude`）開 session，會用哪份 memory？

這次 session 就是這個情況，**實測**：

| 項目 | 實際位置 |
|---|---|
| cwd | `<notes>\.claude\worktrees\notes-refactor-claude` |
| transcript（`.jsonl`） | `projects\C--Users-jthlee-Documents-Jason-storage-notes--claude-worktrees-notes-refactor-claude\` |
| 系統提示寫的 memory 路徑 | `projects\C--Users-jthlee-Documents-Jason-storage-notes\memory\` |
| worktree 資料夾裡有沒有 `memory\` | 沒有，只有 `.jsonl` 和同名的 session 資料夾 |

```mermaid
flowchart LR
    W["cwd：notes\.claude\worktrees\notes-refactor-claude"] -->|"transcript：依 cwd 編碼"| T["C--...-notes--claude-worktrees-notes-refactor-claude/"]
    W -->|"memory：依 git repo 根目錄"| M["c--...-notes/memory/"]
```

- 同一個 session，transcript 和 memory 落在**兩個不同的** project 資料夾。
- 官方文件也這樣寫：`<project>` 由 git repository 推導，同一個 repo 的 worktree 與子目錄共用 memory（見 [05-auto-memory.md](../2_context-and-cost/claude-md/05-auto-memory.md) 的「存放位置」）。

> [!note] 和原本推論的差異
> 原本推論「cwd 是子資料夾（如 `notes\ai\agent`）時，編碼結果不同，會是另一個 memory 資料夾」。
> - 字串編碼確實不同（<u>Section 1.2</u> 第 3 行）。
> - 但 memory 不是用 cwd 編碼，而是用 git repo 根目錄。worktree 實測共用 notes 的 memory，子資料夾依官方文件也一樣。
> - 只有**不在 git repo 裡**的資料夾，才會用 cwd（project root）本身編碼（官方文件，未實測）。

---
### 2.3 不會載入的情況

| 情況 | 例子 | 原因 | 依據 |
|---|---|---|---|
| Session 中途才切到 notes | 在別的資料夾開 session，再 `cd` 過去 | memory 路徑在 session 開始時決定，之後不跟著 cwd 換 | 先前 session 觀察，本篇未重測 |
| 在 WSL 開 session | cwd 是 `/mnt/c/.../notes` | 編碼成 `-mnt-c-...`，而且是 Linux 那邊的 `~/.claude` | 編碼實測；分開存放是推論 |
| 不在 git repo 的子資料夾 | 某個非 repo 資料夾的子資料夾 | 沒有 repo 根目錄可用，改用 cwd 本身 | 官方文件，未實測 |

---
## 3. 限制與細節

- **Memory 只在本機**：預設不跨機器、不進 git。要跨裝置共用，得自己把 `memory\` 接到別的地方，做法見 [01-dotfiles-junction.md](01-dotfiles-junction.md)。
- **Transcript 和 memory 的分組不同**：清理 worktree 對應的 project 資料夾，只會刪到 transcript，不會動到 repo 共用的 memory（依 <u>Section 2.2</u> 的實測推論）。
- **`MEMORY.md` 有載入上限**：前 200 行或 25KB，見 [05-auto-memory.md](../2_context-and-cost/claude-md/05-auto-memory.md)。
