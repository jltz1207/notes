---
title: Git 檔案狀態
aliases:
  - untracked
  - unstaged
  - staged
tags:
  - git
created: 2026-09-29
related:
  - "[git add 的範圍](../basic-cmd/stage.md)"
  - "[stop tracking](stop-tracking.md)"
---
## TL;DR

- 三種狀態：untracked（Git 沒記錄過）、unstaged（已追蹤但改了還沒 add）、staged（下次 commit 會包含）。
- untracked 檔案不會被 `commit -a`、`git diff`、預設的 `git stash` 處理，也不能 `git restore`。
- `git restore --staged` 把檔案移出 staging area：已追蹤的變回 unstaged，新檔案變回 untracked。

---
## Git 裡檔案的幾種狀態

```mermaid
flowchart LR
    U["Untracked<br>新檔案，Git 未記錄"]
    S["Staged<br>已 add，等待 commit"]
    C["Committed<br>已追蹤、無修改"]
    M["Unstaged<br>已追蹤、有修改未 add"]

    U -- "git add" --> S
    S -- "git commit" --> C
    C -- "修改檔案" --> M
    M -- "git add" --> S
    M -- "git restore 捨棄修改" --> C
    S -- "git restore --staged<br>（已追蹤的檔案）" --> M
    S -- "git restore --staged<br>（新檔案）" --> U
    C -- "git rm --cached" --> U
```
- 新檔案在第一次 `git add` 之前是 untracked；已追蹤的檔案用 `git rm --cached` 移出 index 後，也會變回 untracked（見 [stop-tracking.md](stop-tracking.md)）

| 狀態 | 意思 | `git status` 顯示在 |
|---|---|---|
| **Untracked** | 新檔案，Git 從未記錄 | `Untracked files` |
| **Unstaged** | 已追蹤的檔案有修改，但還沒 `git add` | `Changes not staged for commit` |
| **Staged** | 已 `git add`，下次 commit 會包含 | `Changes to be committed` |

---
## 實際差別

| 操作 | Untracked | Unstaged |
|---|---|---|
| `git commit -a` | ❌ 不包含 | ✅ 自動 stage 並 commit |
| `git diff` | ❌ 看不到內容 | ✅ 顯示修改內容 |
| `git stash` | ❌ 預設不收（要加 `-u`） | ✅ 會收 |
| `git restore <file>` | ❌ 無效（Git 沒有舊版本可還原） | ✅ 捨棄修改，回到上次 commit |

---
## 「Unstage」這個動作

`unstage` 當動詞用時，是把檔案從 staging area 移出：

```bash
git restore --staged path/to/file
```

結果取決於檔案原本的狀態：

- **已追蹤的檔案** → 變回 **unstaged**（修改仍保留）
- **剛 `git add` 的新檔案** → 變回 **untracked**
