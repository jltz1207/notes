---
title: worktree 踩坑紀錄
aliases:
  - worktree remark
tags:
  - git
  - sourcetree
  - troubleshooting
created: 2026-09-29
related:
  - "[git worktree](1_concept.md)"
  - "[worktree 比喻](2_metaphor-to-learn.md)"
---
## TL;DR

- 被某個 worktree 佔用的 branch，不能在另一個 worktree checkout（main checkout 也算一個）；要改它就到那個資料夾去。
- 手動搬移 main worktree 會讓路徑記錄失效；先 `git worktree repair` 再 `move`，修復前不要 `prune`。
- branch 清單是整個 repo 共用的；未 commit 的改動只屬於所在的 worktree 資料夾。
- 繞過「同一 branch 只能 checkout 一次」：`--detach` 或開新 branch；`-f` 不建議。

---
## 錯誤 #1

> checkout `main-branch`
>
>![SourceTree 錯誤視窗：checkout main-branch 失敗，fatal: 'main-branch' is already used by worktree at demo-web/proj-main](images/sourcetree-checkout-worktree-error.png)

`main-branch` 已經攤在「桌子 2」（`proj-main`）上。你在 SourceTree 裡對「桌子 1」（`demo-web`）按 checkout `main-branch`，等於要把同一份文件同時攤在兩張桌子上。Git 不允許這樣做，因為兩邊各自修改會互相打架。

正確做法是：**想改 main-branch，就直接走到桌子 2**，也就是打開 `proj-main` 資料夾（在 SourceTree 裡把它加成另一個分頁）。

---
## 錯誤 #2：手動搬移 main worktree 後，`worktree move` 失敗

```text
fatal: validation failed, cannot move working tree:
'.../Jason-storage/demo-web/proj-main/.git' does not exist
```

Git 預設用**絕對路徑**連結 main worktree 與 linked worktree（git 2.48 起可設定 `worktree.useRelativePaths` 改用相對路徑；引自官方 release notes，未實測）。用檔案總管把 `demo-web` 搬進 `demo-worktree` 之後，兩邊的記錄仍指向舊位置，所以 Git 找不到 worktree（`git worktree list` 會顯示 `prunable`）。

修復方式：先 `repair`，再 `move`：

```powershell
git worktree repair proj-main            # 更新兩邊的路徑記錄
git worktree move proj-main ../proj-main
```

修復之前不要執行 `git worktree prune`，否則 Git 會把這個 worktree 的記錄清掉。

> 上面的錯誤訊息是原本操作時記下的；`repair` → `move` 的修復流程未在 throwaway repo 重現驗證。

---
## 誤會 #1

`-b main-branch ... master` 的 `master` 只是**起點**，意思是「新 branch 從 master 當時的那個 commit 開始」。建立之後，`main-branch` 就是一條**獨立的 branch**，跟 `master`、`main` 是平行的關係，沒有誰包含誰：

```text
.git 裡的 branch 清單（所有 worktree 共用）：
  master       → C1
  main         → C1 或其他 commit
  main-branch  → C1   （只是剛好從同一點開始）
```

所以 SourceTree 左邊一定會列出 `main-branch`。那個清單顯示的是**整個 repo 所有的 branch**，不管你在哪個資料夾、切到哪條 branch，都會看到全部。**粗體**的那一條才是「這個資料夾目前攤開的」。

---
## 誤會 #2

每個 worktree 的 checkout 是**各自獨立**的。你在 `demo-web` 從 `master` 切到 `main`，只改變 `demo-web` 這張桌子，`proj-main` 那張桌子完全不受影響：

```text
操作前：
  demo-web/   → master
  proj-main/  → main-branch

在 demo-web 執行 git switch main 之後：
  demo-web/   → main         ← 只有這裡變了
  proj-main/  → main-branch  ← 沒變，仍然佔用 main-branch
```

`main-branch` 是被 **`proj-main` 資料夾**佔用，跟 `demo-web` 切到哪條 branch 無關。

---
## 誤會 #3：Git 有追蹤到改動，是 SourceTree 開錯了資料夾

未 commit 的改動只屬於它所在的 worktree 資料夾。SourceTree 的每個分頁只顯示**該分頁資料夾**的狀態：

```text
demo-web 分頁              → 看不到 proj-main 的改動
舊路徑 proj-main 分頁      → 資料夾已搬走，分頁失效
demo-web\proj-main 分頁    → ✓ 看得到
```

搬移 worktree 後，SourceTree 不會自動更新路徑，要用 File → Open 重新加入新位置。

另外，worktree 不要放在 main worktree 裡面，否則 `demo-web` 會把它顯示成 `?? proj-main/`。建議搬到 repo 外：

```powershell
git worktree move proj-main ../proj-main
```

---
## 誤會 #4：同一個 branch 可以同時開在多個 worktree

**事實**：預設情況下，一個 branch 同時只能被一個 worktree checkout，main checkout 也算一個。

```bash
git worktree add ../wt-a feat   # OK
git worktree add ../wt-b feat
# fatal: 'feat' is already used by worktree at '.../wt-a'

git worktree add ../wt-c main   # main checkout 已經在 main 上
# fatal: 'main' is already used by worktree at '.../wt'
```

**原因**：假設兩個 worktree 都在 `feat` 上，A commit 之後 `feat` 這個 ref 會前進。B 的 working tree 和 index 還停在舊版本，和新的 `HEAD` 對不上，`git status` 就會顯示一堆「反向變更」，很容易被誤 commit。Git 直接禁止這種狀況。

**繞過方式**：

| 方式 | 指令 | 適用情境 |
|---|---|---|
| Detached HEAD | `git worktree add --detach ../wt-d feat` | 只讀、跑測試、review，不佔用 branch |
| 強制 | `git worktree add -f ../wt-e feat` | 會發生上面的不同步問題，不建議 |
| 開新 branch（推薦） | `git worktree add ../wt-x -b feat-x feat` | 一般開發 |

Claude Code 的 `--worktree` 會自動建立 `worktree-<name>` branch，就是為了避開這個限制。所有 worktree 共用同一個 `.git`，在某個 worktree 做的 commit，其他 worktree 可以直接 `merge` 或 `cherry-pick`，不需要先 push 或 fetch。

> 查證日期：2026-09-29 · git 2.43.0（以上指令與錯誤訊息皆為實測輸出，路徑已簡化）
