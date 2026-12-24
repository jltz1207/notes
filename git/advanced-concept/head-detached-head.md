---
title: Detached HEAD
aliases:
  - detached HEAD
  - 孤兒 commit
tags:
  - git
created: 2026-09-29
related:
  - "[git stash](stash/1_stash-vs-commit.md)"
  - "[git worktree](worktree/1_concept.md)"
---
# Detached HEAD

## TL;DR

- 正常：`HEAD → branch → commit`；detached：`HEAD → commit`，中間沒有 branch。
- checkout 的目標不是 branch 名稱（hash、`main~2`、tag）就會進入 detached。
- 在 detached 狀態 commit，沒有 branch 記錄它；切走後變成孤兒 commit，最終被 GC 清掉。
- 要保留：還沒切走就 `git switch -c <name>`；已切走就用 `git reflog` 找 hash 再 `git branch <name> <hash>`。

---
## 基本概念

`HEAD` 代表「你現在在哪裡」。它平常有兩種狀態：

**正常狀態**：`HEAD` 指向一個 **branch**，branch 再指向 commit。

```text
HEAD → main → C3
```

**Detached HEAD**：`HEAD` 直接指向一個 **commit**，中間沒有 branch。

```text
HEAD → C2        main → C3
```

---
## 怎麼進入

只要 checkout 的目標不是 branch 名稱，就會進入這個狀態：

```bash
# 正常
git checkout main       # 用 branch 名稱 → 正常，HEAD → main

# detached head
git checkout a722c47    # 用 commit hash → detached，HEAD → a722c47
git checkout main~2     # 相對寫法也是 commit → detached
```

---
## 差別在哪：commit 時

正常狀態下 commit，**branch 會跟著往前移**：

```text
之前：HEAD → main → C3
之後：HEAD → main → C4
```

Detached 狀態下 commit，**只有 HEAD 往前移，沒有 branch 記錄它**：

```text
C1 ─ C2 ─ C3   ← main
      └─ D1    ← HEAD（沒有 branch 名稱）
```

之後一旦切回 `main`，`D1` 就沒有任何名稱指向它，變成「孤兒 commit」。Git 會在切換時警告，而且這個 commit 最終會被 garbage collection 清掉。

---
## 用途

Detached HEAD 不是錯誤，適合「只看、不改」的情境：

- 查看舊版本或 tag 的程式碼
- 用 `git bisect` 找出引入 bug 的 commit（它會自動讓你處於 detached 狀態）
- 臨時實驗，改壞也不影響任何 branch

---
## 想保留 detached 狀態下的 commit

**還在 detached 狀態時**，直接開一個 branch：

```bash
git switch -c my-experiment
```

**已經切走了**，從 reflog 找回 commit hash：

```bash
git reflog                  # 找到 D1 的 hash
git branch rescue <hash>
```

只要在 GC 清掉之前（預設約 2 週以上），通常都救得回來。