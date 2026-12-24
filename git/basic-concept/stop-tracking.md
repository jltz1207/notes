---
title: Stop tracking
aliases:
  - git rm --cached
tags:
  - git
created: 2026-09-29
related:
  - "[檔案狀態](status.md)"
  - "[只在本機忽略檔案](../advanced-concept/not-tracking-method.md)"
---
## TL;DR

- `git rm --cached <file>` + commit：檔案不再被 Git 追蹤，本機檔案保留。
- 之後要加進 `.gitignore`，否則會一直顯示為 untracked。
- 只想忽略自己的本機修改、檔案仍要留在 repo → 用 `skip-worktree`，不是這個。

---
## Stop tracking
- Stop tracking 就是讓一個已經被 Git 追蹤的檔案，變回 Git 不再管理的狀態，但本機檔案保留不刪。
- 所以還未被stage過的，不能stop tracking

---
做法
```bash
git rm --cached path/to/file        # single file
git rm -r --cached path/to/folder   # whole folder
git commit -m "Stop tracking path/to/file"
```

--cached 表示「只從 index 移除」。如果不加，git rm 會連本機檔案一起刪掉。

- 移除後檔案變回 untracked；要把它加進 `.gitignore`，否則 `git status` 會一直列出它。
- 如果只是想**保留在 repo、但忽略自己本機的修改**，不要用 stop tracking，改用 `skip-worktree`，見 [not-tracking-method.md](../advanced-concept/not-tracking-method.md)。

---

SourceTree：未 stage 過的新檔案（下圖的 `CLAUDE.md`）右鍵選單裡的 **Stop Tracking** 是灰色的，因為它根本還沒被追蹤。

![SourceTree Unstaged files 裡的新檔案 CLAUDE.md，右鍵選單的 Stop Tracking 呈灰色不可用](images/sourcetree-stop-tracking-disabled.png)
