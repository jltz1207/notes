---
title: 從 remote branch 還原 worktree
aliases:
  - restore worktree from remote
  - 跨電腦接續 worktree
tags:
  - git
  - worktree
  - workflow
created: 2026-12-21
related:
  - "[git worktree](1_concept.md)"
  - "[worktree 踩坑紀錄](3_remark.md)"
  - "[worktree merge demo](4_demo-merge.md)"
  - "[Claude Code worktree](../../../claude-code/7_worktree-with-claude/README.md)"
---
# 從 remote branch 還原 worktree

> 查證日期：2026-12-21
> 測試環境：git 2.55.0.windows.4、Windows 11
> 用一個 bare repo 當 remote，兩份 clone 模擬電腦 A 和 B。輸出皆為實測，只節錄相關行；路徑縮寫為 `<pc-b>`。

---
## TL;DR

- Push 上去的只有 **branch**，沒有 worktree。另一台電腦要自己重新建立 worktree。
- 兩步還原：先 `git fetch origin`，再 `git worktree add <path> <branch>`。
- Local branch 已存在時，還原出來的可能是**舊版本**，要再 `git pull --ff-only`。
- 換電腦前 push，換過去後先 pull。

---
## 1. 另一台電腦 push 之後，這台看得到什麼？

電腦 A 在 worktree 裡 commit `1b4a4a1`，然後 push。電腦 B 想接手：

```mermaid
graph LR
    A["電腦 A 的 worktree<br/>1b4a4a1 add login page"] -->|"git push"| R["remote<br/>feature/phase1-frontend-1ab5ab"]
    R -->|"git fetch origin"| T["電腦 B<br/>origin/feature/phase1-frontend-1ab5ab"]
    T -->|"git worktree add"| W["電腦 B 的 worktree<br/>1b4a4a1 add login page"]
```

- Worktree 的登記資料在電腦 A 的 `.git/worktrees/`，不會被 push（見 [1_concept.md](1_concept.md) <u>Section 4</u>）。
- 所以 B 的資料夾名稱和位置可以自己決定，不必和 A 一樣。

---
## 2. 還原步驟

在電腦 B 的 repo 根目錄執行：

```bash
git fetch origin
git worktree add .claude/worktrees/feature-phase1-frontend-1ab5ab feature/phase1-frontend-1ab5ab
```

實測輸出：

```text
Preparing worktree (new branch 'feature/phase1-frontend-1ab5ab')
branch 'feature/phase1-frontend-1ab5ab' set up to track 'origin/feature/phase1-frontend-1ab5ab'.
HEAD is now at 1b4a4a1 add login page
```

B 本來沒有這個 local branch，Git 在 `origin` 找到同名的 branch，就自動建立並設好追蹤。

---
### 2.1 完整寫法拆解

下面這條的結果和上面的短寫法相同，只是每件事都寫明：

```bash
git worktree add --track -b feature/phase1-frontend-1ab5ab .claude/worktrees/feature-phase1-frontend-1ab5ab origin/feature/phase1-frontend-1ab5ab
```

| 部分 | 意思 |
|---|---|
| `--track` | 把 upstream 設為起點的 remote branch，之後可直接 `git pull` / `git push` |
| `-b feature/phase1-...` | 要建立的 local branch 名稱 |
| `.claude/worktrees/feature-phase1-...` | 新資料夾的位置；`/` 換成 `-` 只是為了少一層資料夾 |
| `origin/feature/phase1-...` | 起點：上次 fetch 到的 remote 版本 |

- 起點是 `origin/...` 時，省略 `--track` 也會自動追蹤（實測，Git 預設設定）。
- 資料夾放在 repo 裡面時，要把 `.claude/worktrees/` 加進 `.gitignore`。

---
### 2.2 兩個容易寫錯的版本

兩個都**不會報錯**，但結果不是你要的：

| 寫法 | 實測結果 |
|---|---|
| 只給路徑：`git worktree add <path>` | 從目前的 `HEAD`（`c66aea7 init`）開了一條新 branch `feature-phase1-frontend-1ab5ab`，沒有 A 的 commit |
| 直接給 remote branch：`git worktree add <path> origin/feature/...` | 內容正確，但是 detached HEAD，不在任何 branch 上 |

> 建好後用 `git status -sb` 確認，第一行應該是 `## feature/...origin/feature/...`。

---
## 3. 常見錯誤

| 錯誤訊息 | 原因 | 解法 |
|---|---|---|
| `fatal: invalid reference: origin/feature/...` | 還沒 fetch，或 A 還沒 push | `git fetch origin`，再用 `git branch -r` 確認 |
| `fatal: a branch named '...' already exists` | B 已有同名的 local branch | 去掉 `--track -b`，改用短寫法 |
| `fatal: '...' is already used by worktree at '...'` | 這個 branch 已在另一個 worktree 打開 | 直接去那個資料夾工作 |

> [!warning] Local branch 已存在時，拿到的可能是舊版本
> 短寫法會直接用 local branch，不會移到 remote 的最新 commit。實測 A 多 push 一個 commit，B fetch 後再還原：
>
> ```text
> HEAD is now at 1b4a4a1 add login page
> ## feature/phase1-frontend-1ab5ab...origin/feature/phase1-frontend-1ab5ab [behind 1]
> ```
>
> 看到 `[behind 1]`，在 worktree 裡執行 `git pull --ff-only` 就會更新到 `a25c2f7`。

---
## 4. 兩台電腦輪流工作

每次換電腦只做兩件事：

```bash
git push             # 離開這台之前（先 commit）
git pull --ff-only   # 到另一台，在 worktree 裡開始之前
```

`--ff-only` 只在能直接前進時更新。兩邊都有新 commit 時它會停下來，不會自動產生 merge commit。

忘了 pull，兩邊各自 commit 時，實測會這樣：

1. B 的 `git push` 被拒絕：`! [rejected] ... (fetch first)`
2. `git fetch` 後，`git status -sb` 顯示 `[ahead 1, behind 1]`
3. `git pull --rebase` 把 B 的 commit 接到 A 的後面
4. 再 `git push` 就成功

> 不要用 `git push --force` 解決，它會蓋掉 A 已經 push 的 commit（推論，未實測）。

---
## 5. 收尾

在 B 的 main worktree 執行：

```bash
git worktree remove .claude/worktrees/feature-phase1-frontend-1ab5ab
git branch -d feature/phase1-frontend-1ab5ab
```

- 這只清掉 B 的資料夾和 local branch。remote branch 還在，之後可以照 <u>Section 2</u> 再還原一次。
- 電腦 A 的 worktree 不受影響，要在 A 上另外移除。

> [!warning] `git branch -d` 成功不代表已經 merge 進 main
> 只要 commit 都已 push 到 upstream，`-d` 就會放行，只顯示警告：
>
> ```text
> warning: deleting branch 'feature/phase1-frontend-1ab5ab' that has been merged to
>          'refs/remotes/origin/feature/phase1-frontend-1ab5ab', but not yet merged to HEAD
> ```
>
> 這時 remote branch 是還沒 merge 的工作的主要備份，不要一起刪掉。
