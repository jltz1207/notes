---
title: 自用筆記 — 把 worktree 的成果 merge 回 main
aliases: [worktree merge]
tags: [claude-code, git-worktree, self-notes]
created: 2026-09-29
related:
  - "[[03-practical-usage]]"
  - "[[02-lifecycle]]"
---

# 📝 Merge：把 worktree 的成果併回 main

> [!summary] TL;DR
> - worktree 和 main checkout 共用同一個 `.git`：worktree 裡的 commit 不用 push，main 馬上看得到。
> - 本地 merge **一定要在 main checkout 執行**：worktree 不能 `checkout main`，而且 worktree session 裡的 Claude 對 main 執行 git 會被擋。
> - `git merge --squash` 讓 main 歷史乾淨，但之後刪 branch 要用 `-D`。
> - 清理順序：`git worktree unlock`（有 lock 才需要）→ `git worktree remove` → `git branch -d`。

![Git graph：worktree-review-git、main、worktree-review-claude 三個 branch 各有一個 commit，兩個 worktree branch 尚未合併到 main](images/merge-git-graph.png)

> `常見做法是：`在 worktree 裡 commit 到它自己的 branch，再用本地 merge 併回 main，最後清理 worktree。

<br/>

> Worktree 和 main checkout 共用同一個 .git，所以在 worktree 裡做的 commit，`不用 push`，main checkout 馬上就看得到，可以直接 merge

---
## 1. 在 worktree 裡 commit
> Option A
>
>>在對話裏， 直接請 Claude 處理（例如「`commit these changes`」），它會在 worktree 裡執行。
>>
>>![在 review-claude-code-docs 這個 worktree session 的輸入框打 commit these changes](images/commit-these-changes.png)

<br/>

> Option B
>
>>Claude 或你都在 worktree 裡操作，commit 會落在 `worktree-<name>` branch 上：
>>```bash
>>cd .claude/worktrees/feature-auth
>>git add -A
>>git commit -m "Add auth middleware"
>>```

---
## 2. 併回 main：兩條路

| | PR 流程（有 remote、團隊協作） | 本地 merge（個人 repo，例如筆記 vault） |
|---|---|---|
| 在哪裡操作 | worktree 裡 | **main checkout** |
| 指令 | `git push -u origin HEAD`，然後開 PR，或請 Claude「create a PR」 | `git merge --squash worktree-feature-auth` 或 `git merge worktree-feature-auth` |
| 優點 | 有 review 和 CI，merge 後 worktree 可以直接重用（[02-lifecycle.md](../02-lifecycle.md) <u>Section 6</u>） | 快，不需要 remote |

本地 merge **一定要在 main checkout 執行**，原因有兩個：

- worktree 裡不能 `checkout main`，因為 main 已經被 main checkout 佔用（誤會 #4）
- worktree session 裡的 Claude 無法對 main 執行 git，會被 git redirect check 擋下（[01-concept.md](../01-concept.md) <u>Section 3</u>）

所以這一步需要你自己在 main 執行，或是在 main 另外開一個不在 worktree 裡的 Claude session 處理。

```bash
cd /path/to/repo          # main checkout
git merge --squash worktree-feature-auth
git commit -m "Add auth middleware"
```

`--squash` 會把 worktree 裡零碎的 commit 合併成一個，main 的歷史比較乾淨。

---
## 3. main 已經往前走時

如果開 worktree 之後 main 有了新的 commit，先在 worktree 裡同步，解決衝突後再 merge：

```bash
# 在 worktree 裡
git rebase main           # 所有 worktree 共用 .git，所以可以直接看到 main，不需要 fetch
```

---
## 4. 清理
> Option A
> - 退出對話，並remove worktree
>
>![Exiting worktree session 提示：worktree-review-git 有 1 個 commit；選項 1 Keep worktree，選項 2 Remove worktree（所有變更和 commit 會遺失）](images/exit-worktree-prompt.png)

<br/>

> Option B

Merge 完成後，依照 [02-lifecycle.md](../02-lifecycle.md) <u>Section 4.3</u> 的三步驟：

```bash
git worktree unlock .claude/worktrees/feature-auth   # 有 lock 才需要
git worktree remove .claude/worktrees/feature-auth
git branch -d worktree-feature-auth                   # 用 --squash merge 的話要改用 -D
```

用 `--squash` merge 後，git 不會把原本的 branch 視為已經 merge，所以要用 `-D`。刪除前可以先用 `git diff main worktree-feature-auth` 確認沒有差異。

---
## 5. 經驗法則

- **一個 worktree 對應一個任務**，完成就 merge 和清理，不要讓它長期存在
- **commit 前先看 diff**：`git diff` 或請 Claude 摘要變更內容
- **平行開多個 worktree 時，盡量避免修改同一個檔案**，否則 merge 時會產生衝突
- **不想讓 Claude 自動 commit 的話**，在 `CLAUDE.md` 寫上 `Never commit; leave commits to the user.`，由你在 review 後自己 commit
