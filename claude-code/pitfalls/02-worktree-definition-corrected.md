---
title: Claude Code — Worktree 定義錯誤（vault 內部不一致修正記錄）
aliases: [worktree definition]
tags: [claude-code, git-worktree, pitfall]
created: 2026-08-07
type: pitfall
status: draft
prerequisites: []
related:
  - "[[00-long-session-best-practices]]"
  - "[[02-scopes-and-locations]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# Worktree 定義錯誤（vault 內部不一致修正記錄）

> [!summary] TL;DR
> - `1_basic/workflows/00-long-session-best-practices.md` 舊版把 worktree 寫成「每次 commit 儲存 Claude 改了什麼」，那是 commit 的行為，不是 worktree 的定義。該篇**已修正**，並附上修正說明。
> - 正確定義：`git worktree` 讓同一個 repo 同時 checkout 多個分支到不同資料夾，共用同一份 `.git`，不用 stash 就能平行開發。
> - 同一個詞在 vault 裡有兩種說法時，先查 `2_context-and-cost/claude-md/` 系列與 `claude-code-progress.md` 的審計紀錄。

---
## 症狀

若你讀到舊版的 `workflows/00-long-session-best-practices.md:8`(「Worktrees: each commit stores feature changed by Claude」;現在的路徑是 `1_basic/workflows/00-long-session-best-practices.md`),再讀到 `2_context-and-cost/claude-md/02-scopes-and-locations.md` 裡對 worktree 的正確說明,兩者對不上——你會不確定該信哪一篇。這篇筆記本身不是一個「產品行為」的失效模式,而是**vault 內部兩篇筆記互相矛盾**的記錄。

---
## 根本原因

`workflows/00-long-session-best-practices.md:8` 的原句完全沒有描述 worktree 實際上是什麼(它談的是「每次 commit 儲存 Claude 改了什麼」,這是 commit 的行為,不是 worktree 的定義)。這個錯誤在 `claude-code-progress.md` 的自我審計裡已經被指出過。

> **更新（2026-11-26）**：[00-long-session-best-practices.md](../1_basic/workflows/00-long-session-best-practices.md) <u>Section 1</u> 已改成正確定義，並以「修正說明」blockquote 指回本篇。兩篇不再矛盾，本篇保留作為修正記錄。

正確定義(依 `2_context-and-cost/claude-md/02-scopes-and-locations.md`):`git worktree` 讓同一個 repo 同時 checkout 多個分支到不同資料夾,共用同一份 `.git` 物件庫,讓你不用 stash 就能平行處理多條開發線。

---
## 修法

以 `2_context-and-cost/claude-md/02-scopes-and-locations.md` 的定義為準；`1_basic/workflows/00-long-session-best-practices.md` 已依此修正（見上方更新）。

---
## 如何提早發現

凡是 vault 裡對同一個詞(worktree、hooks schema 等)出現兩種以上說法時,先查 `2_context-and-cost/claude-md/` 系列與 `claude-code-progress.md` 的審計紀錄是否已經對其中一種下過判斷——這兩處是目前 vault 裡「已知正確」與「已知錯誤」內容的主要對照來源。

---
## References
- `2_context-and-cost/claude-md/02-scopes-and-locations.md`(正確定義)
- [1_basic/workflows/00-long-session-best-practices.md](../1_basic/workflows/00-long-session-best-practices.md)(原錯誤定義,已修正)
- `claude-code-progress.md`(最早指出此錯誤的審計紀錄)
