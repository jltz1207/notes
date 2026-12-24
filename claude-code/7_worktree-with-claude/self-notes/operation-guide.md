---
title: 自用筆記 — claude -w 的操作備忘
aliases: [claude -w operations, delete worktree]
tags: [claude-code, git-worktree, self-notes]
created: 2026-09-29
related:
  - "[[02-lifecycle]]"
  - "[[discovery]]"
---

# 📝 `claude -w` 的操作備忘

> [!summary] TL;DR
> - 開：`claude -w <name>`；看狀態：`git worktree list`。
> - 刪：最簡單是在 session 裡退出時讓 Claude Code 處理；已經退出的，手動 `git worktree unlock` → `git worktree remove` → `git branch -d`。
> - `git worktree remove -f -f` 可以一行強制刪除，但會連未 commit 的變更一起刪。

---
## 1. 📝 開一個 worktree session

```shell
claude -w feature-auth
```

---
## 2. 📝 如何刪除 `claude -w` 所建的 session + worktree？

### 2.1 最簡單：退出時讓 Claude Code 處理

在 `-w` session 裡結束時：
- worktree 沒有變更 → 會自動清掉
- 有變更 → 會詢問要保留還是刪除

已經退出的，就用 <u>Section 4</u> 的手動方式。

<br/>

> **退出 Claude Code session 的方式**：
>
> | 方式 | 說明 |
> |---|---|
> | `/exit` | 輸入後按 Enter |
> | `Ctrl+C` 按兩次 | 第一次清除輸入或中斷執行，第二次退出 |
> | `Ctrl+D` | 輸入框為空時直接退出 |

---
## 3. 📝 查看 git worktree 的狀態

```shell
git worktree list
```

---
## 4. 📝 強制刪除 Claude 建的 worktree

### 4.1 做法 A：先 unlock，再 remove（建議）

```shell
cd /mnt/c/Users/jthlee/Documents/Jason-storage/notes
git worktree unlock .claude/worktrees/glistening-beaming-reef
git worktree remove .claude/worktrees/glistening-beaming-reef
git branch -d worktree-glistening-beaming-reef
```

---
### 4.2 做法 B：一行強制刪除

```shell
git worktree remove -f -f .claude/worktrees/glistening-beaming-reef
```

> [!warning] 會連未 commit 的變更一起刪
> 要用兩個 `-f`：第一個 `-f` 會連未 commit 的變更一起刪，第二個 `-f` 才會略過 lock。
