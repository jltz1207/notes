# 7_worktree-with-claude — `claude --worktree`

Claude Code 內建的 worktree 支援：一條指令開一個隔離的 session，讓多個 Claude 平行工作而不互相覆蓋檔案。git worktree 本身的概念見 [git/advanced-concept/worktree/](../../git/advanced-concept/worktree/01-concept.md)。

建議依序閱讀：

- [01-concept.md](01-concept.md) — `-w` 會建立哪些東西（目錄、branch、lock、marker）、`baseRef` 的 fresh 與 head、四種 isolation check、和 main checkout 共用哪些東西、hook 路徑、三種進入方式
- [02-lifecycle.md](02-lifecycle.md) — 離開時的清理判斷、`-p` 不清理與手動清理、resume、重用同名時會不會 reset、subagent / background worktree 的 sweep
- [03-practical-usage.md](03-practical-usage.md) — 一次性設定（`.gitignore`、`.worktreeinclude`、trust）、平行開發、review PR、`--tmux`、subagent `isolation: worktree`、merge 回 main、什麼時候改用 `git worktree add`
- [04-pitfalls.md](04-pitfalls.md) — 症狀 → 原因速查：看不到本地 commit、`CLAUDE.md` 沒生效、LFS pointer、`Refusing to use`、Bash 被擋

其他：
- [utube_parallel-claude-code.md](utube_parallel-claude-code.md) — 影片筆記：用 git worktree 平行跑多個 Claude Code 的 playbook
- [self-notes/session-link-worktree.md](self-notes/session-link-worktree.md) — 讓 session 進入 worktree 的方式：`--worktree`，或在既有 worktree 裡啟動

---
## 尚未撰寫

- Non-git VCS：用 `WorktreeCreate` / `WorktreeRemove` hook 取代 git 邏輯
- Cross-session messaging：讓不同 worktree 的 session 互傳發現
- Desktop app 的 worktree 平行 session
