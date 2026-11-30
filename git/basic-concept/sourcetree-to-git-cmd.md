---
title: SourceTree 畫面對應的 git 指令
aliases:
  - sourcetree git command
  - sourcetree 對照
tags:
  - git
  - sourcetree
created: 2026-11-28
related:
  - "[Git 檔案狀態](status.md)"
  - "[用 SourceTree 操作 stash](../advanced-concept/stash/2_stash-with-sourcetree.md)"
---
## TL;DR

- SourceTree 只是 git 的 GUI：每個按鈕、每個畫面背後都是一條 git 指令。
- **History 圖** ≈ `git log --graph --oneline --all --decorate`；**File Status** ≈ `git status`。
- 工具列按鈕對照見 <u>Section 3</u>；最容易誤會的是 **Pull = fetch + merge**、**Discard = 丟掉修改，無法復原**。

> [!note] 查證
> - <u>Section 1</u>、<u>Section 2</u> 的 CLI 輸出為 **實測**（git 2.55.0，throwaway repo `<lab>`）。
> - SourceTree 畫面描述依 SourceTree 3.4（Windows），**未逐一截圖實測**。

---
## 1. History 圖 = `git log --graph`

### 1.1 同一個 repo，CLI 怎麼畫

實測 repo：`main` 上有 `fix typo`，`feature-login` 上有 `add login`，最後 merge 回 `main` 並打 tag `v1.0`。

```text
$ git log --graph --oneline --all --decorate
*   fa3ceb9 (HEAD -> main, tag: v1.0) Merge branch 'feature-login'
|\
| * 3caa1a2 (feature-login) add login
* | 7580599 fix typo
|/
* 407df7b init app
```

- `--graph`：畫左邊的線，就是 SourceTree 的 **Graph 欄**
- `--all`：顯示所有 branch，對應 SourceTree History 上方的 **All Branches**（改成 Current Branch 就等於不加 `--all`）
- `--decorate`：括號裡的 branch / tag 名稱，就是 SourceTree commit 旁邊的 **彩色標籤**

---
### 1.2 對照表

| SourceTree 看到的 | CLI 對應 |
|---|---|
| 一個圓點 = 一個 commit | `*` |
| 兩條線匯合的點 | merge commit（`*` 下面接 `\|\`） |
| 標籤 `main`、`feature-login` | `(main)`、`(feature-login)` |
| 標籤 `v1.0` | `tag: v1.0` |
| 目前 branch 的標籤（左側 BRANCHES 粗體） | `HEAD -> main` |
| Commit 欄的短 hash | `fa3ceb9` |

> **`HEAD` 是什麼**：
> 「你現在站在哪個 commit」的指標。通常指向一個 branch（`HEAD -> main`），commit 時那個 branch 往前移。直接指向 commit 而不是 branch 時就是 detached HEAD，見 [head-detached-head.md](../advanced-concept/head-detached-head.md)。

---
## 2. File Status = `git status`

實測：改了 `app.txt`、新增 `notes.txt`、新增並 add 了 `s.txt`。

```text
$ git status -s
 M app.txt
A  s.txt
?? notes.txt
```

`-s` 是短格式，兩欄字母：左欄 = staging area，右欄 = 工作目錄。

| `git status -s` | 狀態 | SourceTree File Status 顯示在 |
|---|---|---|
| ` M app.txt`（右欄 M） | unstaged | 下方 **Unstaged files**，黃色鉛筆圖示 |
| `A  s.txt`（左欄 A） | staged | 上方 **Staged files**，綠色加號圖示 |
| `?? notes.txt` | untracked | 也在 **Unstaged files**，問號圖示 |

- 在 SourceTree 勾選 / **Stage** 檔案 = `git add <file>`；取消勾選 / **Unstage** = `git restore --staged <file>`
- **Stage All** = `git add -A`（範圍差異見 [stage.md](../basic-cmd/stage.md)）

> [!note] SourceTree 把 untracked 和 unstaged 放在同一區
> 兩者在 CLI 裡是不同狀態（`git commit -a`、`git stash` 對它們行為不同，見 [status.md](status.md)），在 SourceTree 只差在圖示。

---
## 3. 工具列與右鍵選單 = 指令

以下對應為 **引自 SourceTree 一般行為，未實測**。

| SourceTree 操作 | git 指令 |
|---|---|
| **Commit**（填訊息後按 Commit） | `git commit -m "..."` |
| Commit 時勾 **Push changes immediately** | `git commit` 後接 `git push` |
| **Fetch** | `git fetch` |
| **Pull** | `git pull` = `git fetch` + `git merge`（勾 Rebase instead of merge 則是 `git pull --rebase`） |
| **Push** | `git push origin <branch>` |
| **Branch** → New Branch | `git switch -c <name>`（勾 Checkout new branch；不勾則是 `git branch <name>`） |
| 左側 BRANCHES **雙擊** branch | `git switch <branch>` |
| **Merge**（或右鍵 Merge X into current branch） | `git merge <branch>` |
| **Stash** | `git stash push`（選項對照見 [2_stash-with-sourcetree.md](../advanced-concept/stash/2_stash-with-sourcetree.md)） |
| **Discard**（File Status 檔案右鍵） | `git restore <file>` |
| **Tag** | `git tag <name>` |
| commit 右鍵 → **Reset current branch to this commit** | `git reset --soft / --mixed / --hard <commit>`（對話框選 mode） |
| commit 右鍵 → **Reverse commit** | `git revert <commit>` |
| commit 右鍵 → **Cherry Pick** | `git cherry-pick <commit>` |

> [!warning] Discard 和 Reset (Hard) 會直接丟掉改動
> - Discard = `git restore`：未 commit 的修改沒有備份，丟了就沒了
> - Reset 選 **Hard**：工作目錄的未 commit 改動也一起清掉
> 不確定時先 Stash，或用 Mixed。

<br/>

> **Branch 上的 `1↑` / `2↓`**：
> 本機 branch 比 remote 多幾個 commit（↑，還沒 push）或少幾個（↓，還沒 pull）。CLI 用 `git status -sb` 的 `[ahead 1]` / `[behind 2]` 或 `git branch -vv` 看。（未實測：本次環境禁止 push，無法造出 remote 狀態）

---
## 4. 看 SourceTree 實際跑了什麼

想確認某個按鈕到底跑了哪條指令時（未實測）：

- **Tools → Options → General** 勾 **Always display full console output**，之後每個操作的視窗會列出完整 git 指令與輸出
- 或按工具列 **Terminal**，在同一個 repo 開 git bash 自己跑 CLI 對照
