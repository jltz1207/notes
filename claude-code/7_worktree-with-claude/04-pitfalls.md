---
title: Claude Code — `claude --worktree` 踩雷與排錯
aliases: [worktree pitfalls, worktree troubleshooting]
tags: [claude-code, git-worktree, troubleshooting]
created: 2026-09-29
related: ["[[claude-code/7_worktree-with-claude/01-concept]]", "[[02-lifecycle]]", "[[03-practical-usage]]"]
---

# Claude Code — `claude --worktree` 踩雷與排錯

> [!summary] TL;DR
> - **看不到本地 commit** → 預設是 `fresh`，改成 `baseRef: "head"`。
> - **`CLAUDE.md` 規則在 worktree 裡沒生效** → main 那份還沒 commit，worktree 讀不到。
> - **LFS 檔變成 pointer** → 在 worktree 裡跑 `git lfs pull`。
> - **`Refusing to use <path> as an isolation worktree`** → 多半是從 worktree 內部啟動的，改從 main checkout 啟動。
> - **Bash 指令被擋** → 指令導向 main，或者寫得太「動態」。改成在 worktree 內執行的單純指令。

> [!info] 查證
> - 查證日期：2026-09-29；Claude Code 2.1.284、git 2.53.0。
> - <u>Section 1</u>、<u>Section 2</u>、<u>Section 5</u> 有實測，其餘**引自官方文件** <https://code.claude.com/docs/en/worktrees#troubleshooting>，未實測。

---
## 症狀 → 原因速查

| 症狀 | 原因 | 修法 | 章節 |
|---|---|---|---|
| Worktree 裡缺少剛才的 commit | `baseRef: "fresh"` 從 `origin/HEAD` 開 | push 之後再開，或設 `"head"` | <u>Section 1</u> |
| `CLAUDE.md` / 規則沒生效 | untracked `CLAUDE.md` 不在 worktree 裡 | 先 commit，或改寫進 `~/.claude/CLAUDE.md` | <u>Section 2</u> |
| `.env` 不見 | worktree 不含 gitignored 檔 | `.worktreeinclude` | [03-practical-usage.md](03-practical-usage.md) <u>Section 1</u> |
| 互動式 `-w` 直接報錯退出 | 沒接受過 workspace trust | 先在 repo 跑一次 `claude` | <u>Section 3</u> |
| LFS 檔是 pointer | `git lfs install --local` 的 filter 被跳過 | `git lfs pull` | <u>Section 4</u> |
| 建立失敗，錯誤訊息點名 symlink | `.claude` / `.claude/worktrees` / 目標目錄是 symlink | 移除 symlink | <u>Section 4</u> |
| `Refusing to use <path> ...` | git identity 檢查失敗 | 依訊息結尾處理 | <u>Section 5</u> |
| Bash 被擋 | 四種 isolation check | 拆成單純指令、在 worktree 內執行 | <u>Section 6</u> |
| `git worktree remove` 失敗，顯示 locked | `-p` session 留下的 lock | 先 `git worktree unlock` | [02-lifecycle.md](02-lifecycle.md) <u>Section 4.3</u> |

---
## 1. 「剛剛的 commit 呢？」

**實測**：main 有一個未 push 的 commit `a9323fd`，用預設設定建的 worktree 只有 `18bf82d init`。

- 這是**刻意的**設計：`fresh` 讓 worktree 從一個乾淨、和 remote 一致的狀態開始。
- 解法二選一：先 push，或把 `worktree.baseRef` 設成 `"head"`（見 [01-concept.md](01-concept.md) <u>Section 2</u>）。

---
## 2. Worktree 讀不到 main 的 untracked `CLAUDE.md`

**實測**：在 main 根目錄建立一個 untracked 的 `CLAUDE.md`（內容 `The secret word is BANANA.`），然後問 Claude context 裡有沒有 secret word：

| 啟動位置 | 回答 |
|---|---|
| main checkout（`claude -p`） | `BANANA`，來源 `<lab>/demo/CLAUDE.md` |
| worktree（`claude -p -w demo-e`） | `NONE` |

- Worktree 路徑是 `<main>/.claude/worktrees/<name>/`，照理說 walk-up 會經過 main 根目錄，但**實測並沒有載入**。**推論**：Claude Code 在 worktree 的 repo 邊界就停止 walk-up，未查證。
- 對照組：main 裡 untracked 的 `.claude/skills/zebra-check` 在 worktree 裡**看得到**，因為 skills 有 read-through 機制，而 `CLAUDE.md` 沒有。
- 實務建議：專案規則要 **commit 進 repo**。只想個人使用的規則，放在 `~/.claude/CLAUDE.md`。

---
## 3. Workspace trust

- 互動模式：沒在該目錄跑過 `claude` 並接受 trust dialog 時，`--worktree` 會報錯退出，並提示你先接受。
- `-p` 模式跳過 trust 檢查，所以 script / CI 裡的 `claude -p -w` 不會被卡住。

---
## 4. 建立時的失敗

- **Git LFS 變成 pointer 檔**：用 `git lfs install --local` 安裝時，filter 寫在 repo 自己的 `.git/config`。Claude 建 worktree 時會**跳過 repo 自己的 filter driver**，因為 filter 是 shell command，任何能寫 repo 的東西（包括 Claude）都可能植入一個（v2.1.247+）。解法是在 worktree 裡執行 `git lfs pull`。用全域 `git lfs install` 的人不受影響。
- 以下四種情況完全**不會建立** worktree：

| 錯誤訊息開頭 | 修法 |
|---|---|
| `Could not read the repository git config to neutralize filter drivers` | 修好 `.git/config` 的權限 |
| `...filter driver whose name cannot be neutralized (contains "=" or a newline)` | 把該 filter driver 改名或刪掉 |
| `The repository git config has a conditional include (includeIf)` | 把 `includeIf` 引入的設定直接搬進 `.git/config`，再刪掉 `includeIf` |
| `Git was not run: the repository's own git config sets <key>` | 如果是你設的，搬到全域 config；如果不認得，**直接刪掉**（可能是不可信的來源寫進去的） |

- **Symlink**：`.claude`、`.claude/worktrees` 或目標目錄本身是 symlink 時，會拒絕建立（v2.1.212 以前會照著 symlink 走，可能把檔案建到 repo 外面）。

---
## 5. `Refusing to use <path> as an isolation worktree`

Claude 在採用一個目錄當作隔離 worktree 之前，會先檢查它的 git identity。常見的拒絕原因是：這個目錄的 git metadata 最終解析回 main checkout，這時在裡面跑 `git reset --hard` 會直接改到 main。被拒絕的目錄**不會被刪**。

```mermaid
flowchart TD
    E["Refusing to use path ..."] --> A{"訊息結尾"}
    A -->|"launch from the parent checkout"| F1["從 main checkout 啟動<br/>worktree 不用重建"]
    A -->|"cannot be resumed or re-entered"| F2["重建 worktree<br/>或從 parent checkout resume"]
    A -->|"contains the protected checkout"| F3["路徑是 main 的上層目錄<br/>不要刪！改 worktree 路徑"]
    A -->|"protected checkout ... could not be examined"| F4["問題在 main 的 .git<br/>修 main，不要刪 worktree"]
    A -->|"network spelling"| F5["改建在本機路徑"]
```

- Resume 時的類似訊息（`Did not re-enter` / `Could not verify` / `Could not re-enter`）見 [02-lifecycle.md](02-lifecycle.md) <u>Section 5</u>（⚠️ 該節目前沒有列出這三個訊息的原文，待補）。
- 在 `-p` 或 Agent SDK 裡，除了「worktree 已被刪」以外，其他拒絕都會直接中止 resume，並把錯誤寫到 stderr。

---
## 6. Bash 指令被 isolation check 擋下

**實測**的錯誤訊息見 [01-concept.md](01-concept.md) <u>Section 3</u>。常見被擋的寫法和改法：

| 被擋的寫法 | 改法 |
|---|---|
| `git -C /path/to/main status` | 在 worktree 裡直接 `git status` |
| `cd /path/to/main && git pull` | 自己到 main 的 terminal 執行 |
| `GIT_DIR=... git log` | 拿掉環境變數 |
| `$cmd --flag`、`${!name}` 這類動態指令 | 寫成明確的指令名稱 |

- 讀取 main 的檔案（`ls`、`cat`）**不會**被擋。
- Command shape check **不能關**。這和 background session 的 `worktree.bgIsolation` 是兩回事（見 [Isolation Guard](../6_session-branching/02-isolation-guards.md)）。
