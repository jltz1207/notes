---
title: 把 worktree 的 branch merge 回來
aliases:
  - worktree merge
tags:
  - git
  - sourcetree
  - workflow
created: 2026-09-29
related:
  - "[git worktree](1_concept.md)"
  - "[worktree 踩坑紀錄](3_remark.md)"
---
## TL;DR

- 先在 worktree 資料夾 commit；未 commit 的改動不會被 merge。
- 到 main worktree 直接 merge 那條 branch，不用 push / fetch（共用同一個 `.git`）。
- 收尾：`git worktree remove`，再 `git branch -d`。

---
## 步驟

**1. 在 `proj-feature-a` commit 所有改動** (sourcetree： 在另一個資料夾先commit)

只有 commit 過的內容才會被 merge，未 commit 的改動留在那個資料夾裡，不會被帶過去。

**2. 到 `demo-web` 執行 merge**

>SourceTree：
>1. 切到 **`demo-web` 的分頁**，確認目前 branch 是 `master`（粗體）
>2. 左側 BRANCHES 找到 `master-feature-a`，**右鍵 → Merge master-feature-a into current branch**（或用工具列的 Merge 按鈕）
>3. 確認後完成
>
>![SourceTree History：master 上的 Merge branch 'main-branch' commit，底下是 main-branch 的 worktree first commit](images/sourcetree-worktree-merge-history.png)
>
> 註：截圖實際 merge 的是 `main-branch`（來自 `proj-main` worktree），與上文的 `master-feature-a` 名稱不同。

CLI 對照（未實測）：

```bash
cd demo-web                  # main worktree，目前在 master
git merge master-feature-a   # 不需要 push / fetch，commit 已在共用的 .git 裡
```

---

**3. 收尾：移除 worktree 與 branch**（未實測）

merge 完不再需要 `proj-feature-a` 時：

```bash
git worktree remove <proj-feature-a 的路徑>   # 有未 commit 的改動會拒絕
git branch -d master-feature-a               # 移除 worktree 不會刪 branch，要另外刪
```

`-d` 只會刪已 merge 的 branch；還沒 merge 會被拒絕，確定不要才用 `-D`。細節見 [1_concept.md](1_concept.md) <u>Section 3.3</u>。
