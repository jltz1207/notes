---
title: 讓 session 進入 worktree
aliases: [session link worktree, claude --worktree]
tags: [claude-code, worktree, session]
created: 2026-11-30
related: ["[[operation-guide]]"]
---

**1. 用 `--worktree` flag 讓 Claude Code 幫你建（最省事）**

```bash
claude --worktree feature-a     # 建立並進入 .claude/worktrees/feature-a
claude --worktree "#1234"       # 從 PR 開分支
```

指定 PR 時，Claude Code 會從 `origin` 抓 `pull/<number>/head`，並把 worktree 建在 `.claude/worktrees/pr-<number>`。

**2. 已經有 worktree，手動進去啟動**

```bash
git worktree add ../project-feature-a -b feature-a
cd ../project-feature-a && claude
```

這樣每個 Claude Code session 都在自己的 worktree 裡跑，一個 session 的修改不會碰到另一個 session 的檔案。

**3. session 進行中才切過去**

直接在 session 裡叫 Claude「work in a worktree」，它會用 `EnterWorktree` tool 建一個 worktree 再切進去。

**4. 之後回到同一個 worktree session**

離開時如果 worktree 裡還有東西，Claude 會問你要保留還是刪掉。選保留的話，目錄和分支都會留著；之後要回來，就執行結束時印出的 `claude --worktree <name> --resume`。

幾點要注意：
- 每個新 worktree 的開發環境都要自己重新初始化，例如安裝 dependencies、建 virtualenv。`.env` 這類 untracked 檔案可以寫進 `.worktreeinclude`，讓 Claude Code 自動複製過去。
- 用 `--worktree` 建的 worktree 不會被自動清理刪掉；用完記得自己 `git worktree remove`。
- Desktop app 會自動幫每個新 session 建一個 worktree，不用自己設。

