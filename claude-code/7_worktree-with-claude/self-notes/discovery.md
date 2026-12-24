---
title: 自用筆記 — worktree session 的小發現
aliases: [worktree session stopped]
tags: [claude-code, git-worktree, self-notes]
created: 2026-09-29
related:
  - "[[02-lifecycle]]"
  - "[[operation-guide]]"
---

# 📝 worktree session 的小發現

> [!summary] TL;DR
> - worktree session 被暫停（Stopped）時：`jobs` 找回 → `fg` 叫回前景 → `/exit` 正常離開，讓 CLI 自己清理 worktree。
> - worktree 和 session 分開存放：移除 worktree 不會刪掉 session，`claude -r` 仍看得到；但 resume 後只能接回對話，回不到檔案狀態（推論）。

---
## 1. 📝 stop 了的小意外

worktree session 被暫停了。

> 先找回 process：

```bash
jobs      # 應該會看到 [1]+ Stopped  claude -w review-claude-code
fg        # 把它叫回前景
/exit     # 在那個 session 裡正常離開，讓 CLI 自己清理 worktree
```

---
## 2. 📝 Exit Session：只 prune worktree，session 會保留

> **worktree 和 session 是分開存放的**：
> - **worktree**：git 端的目錄 + branch，退出時可能被移除
> - **session**：對話紀錄存在 `~/.claude/projects/<路徑對應資料夾>/<session-id>.jsonl`，移除 worktree 不會刪到它

所以 worktree 刪掉後，session 仍然在，`claude -r` 還看得到。
- 但原本的工作目錄已經不存在，resume 後只能接回對話內容，無法回到那些檔案狀態（推論）。
