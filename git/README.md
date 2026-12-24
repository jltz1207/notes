# git

Git 的基本概念、常用指令與進階功能（stash、worktree、detached HEAD、本機忽略檔案）。Claude Code 如何使用 worktree 見 [claude-code/7_worktree-with-claude/](../claude-code/7_worktree-with-claude/README.md)。

---
## basic-concept

- [basic-concept/01-status.md](basic-concept/01-status.md) — 檔案的 untracked / unstaged / staged 狀態，各自對 `commit -a`、`diff`、`stash`、`restore` 的影響，以及 unstage
- [basic-concept/02-stop-tracking.md](basic-concept/02-stop-tracking.md) — 用 `git rm --cached` 讓已追蹤的檔案不再被 Git 管理，本機檔案保留
- [basic-concept/03-sourcetree-to-git-cmd.md](basic-concept/03-sourcetree-to-git-cmd.md) — SourceTree 的 History 圖、File Status、工具列按鈕各自對應哪條 git 指令

---
## basic-cmd

- [basic-cmd/stage.md](basic-cmd/stage.md) — `git add .` / `-A` / `-u` / `-p` 的範圍，以及是否包含 untracked

---
## advanced-concept

- [advanced-concept/head-detached-head.md](advanced-concept/head-detached-head.md) — detached HEAD 是什麼、怎麼進入、在此狀態 commit 的後果，以及用 branch / reflog 救回
- [advanced-concept/not-tracking-method.md](advanced-concept/not-tracking-method.md) — 只在本機忽略檔案：未追蹤用 `.git/info/exclude`，已追蹤用 `skip-worktree`

---
### stash（建議依序閱讀）

- [advanced-concept/stash/01-stash-vs-commit.md](advanced-concept/stash/01-stash-vs-commit.md) — stash 的用法、`pop` 與 `apply`、`--index`、衝突處理、底層 commit 結構，以及和 WIP commit 的比較
- [advanced-concept/stash/02-stash-with-sourcetree.md](advanced-concept/stash/02-stash-with-sourcetree.md) — 在 SourceTree 建立、查看、套用、刪除 stash，對應的 CLI 選項

---
### worktree（建議依序閱讀）

- [advanced-concept/worktree/01-concept.md](advanced-concept/worktree/01-concept.md) — worktree 要解決的問題、共用與獨立的部分、基本指令與實測、內部結構、同一 branch 不能 checkout 兩次
- [advanced-concept/worktree/02-metaphor-to-learn.md](advanced-concept/worktree/02-metaphor-to-learn.md) — 「檔案庫 + 辦公桌」比喻，拆解 `git worktree add -b ... ../dir start` 每個部分
- [advanced-concept/worktree/03-remark.md](advanced-concept/worktree/03-remark.md) — 在 SourceTree 使用 worktree 的錯誤與誤會：branch 被佔用、手動搬移後 `move` 失敗、改動看不到
- [advanced-concept/worktree/04-demo-merge.md](advanced-concept/worktree/04-demo-merge.md) — 把另一個 worktree 的 branch merge 回 main worktree（SourceTree 步驟）
- [advanced-concept/worktree/05-restore-from-remote.md](advanced-concept/worktree/05-restore-from-remote.md) — 另一台電腦 push 了 worktree 的 branch 後，在這台用 `fetch` + `worktree add` 還原；常見錯誤、兩台輪流工作的同步、收尾
- [advanced-concept/worktree/self-notes/operation.md](advanced-concept/worktree/self-notes/operation.md) — SourceTree 截圖：從 detached HEAD 用 `git worktree add -b` 建立 branch 和 worktree

---
## 其他

- [useful-cmd.md](useful-cmd.md) — 零散的實用指令（例：用 `git grep` 搜尋所有 remote branch）
