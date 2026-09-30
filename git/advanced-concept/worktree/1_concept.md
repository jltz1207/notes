---
title: git worktree
aliases:
  - worktree
  - git 多工作目錄
tags:
  - git
  - workflow
created: 2026-09-29
related:
  - "[worktree 比喻](2_metaphor-to-learn.md)"
  - "[worktree 踩坑紀錄](3_remark.md)"
  - "[worktree merge demo](4_demo-merge.md)"
  - "[git stash](../stash/1_stash-vs-commit.md)"
  - "[Claude Code worktree](../../../claude-code/7_worktree-with-claude/README.md)"
---
# git worktree

> 查證日期：2026-09-29
> 測試環境：git 2.43.0、Linux x86_64
> 以下輸出皆為實際執行結果；路徑已從 `/tmp/.../demo/` 縮寫為 `demo/`。

---
## TL;DR

- `git worktree` 讓**同一個 repo 擁有多個工作目錄**，每個目錄 checkout 不同 branch。
- 所有 worktree **共用** objects、refs（branch/tag）、大部分 config；各自擁有 `HEAD`、index、工作目錄檔案。
- 在任一 worktree commit，其他 worktree 立即看得到，不需 push/fetch。
- 限制：**同一 branch 同時只能被一個 worktree checkout**。
- 用 `git worktree remove` 刪除；直接 `rm -rf` 的話要跑 `git worktree prune`。

---
## 1. 要解決的問題

一般 repo 只有一個工作目錄，同時只能 checkout 一個 branch。

| 情境 | 沒有 worktree 時的做法 | 缺點 |
|---|---|---|
| 開發到一半要修 hotfix | `git stash` 或 WIP commit 後切 branch | 打斷手上工作 |
| 跑耗時 test 同時繼續寫 | 等它跑完 | 浪費時間 |
| 比對兩個版本的行為 | 再 `git clone` 一份 | objects 重複、兩份 repo 要各自 fetch 同步 |

`git worktree` 的解法：一個 `.git`，多個工作目錄。

---
## 2. 核心概念

```mermaid
graph TD
    R["共用：proj/.git<br/>objects / refs / config / hooks / stash"]
    R --> M["main worktree<br/>proj/<br/>HEAD = main"]
    R --> W1["linked worktree<br/>proj-hotfix/<br/>HEAD = hotfix"]
    R --> W2["linked worktree<br/>proj-v1/<br/>detached HEAD"]
```

- **main worktree**：原本 `git init` / `git clone` 出來的那個目錄，`.git` 是資料夾。
- **linked worktree**：用 `git worktree add` 建立的目錄。

共用 vs 獨立：

- 共用：commits/objects、branches/tags、remote、hooks、stash、config（預設）
- 獨立：`HEAD`、index（staging area）、工作目錄檔案、進行中的 merge/rebase 狀態

---
## 3. 基本指令

```bash
# 建立：從 main 開新 branch hotfix，放在 ../proj-hotfix
git worktree add -b hotfix ../proj-hotfix main

# 建立：checkout 已存在的 branch
git worktree add ../proj-review pr-123

# 建立：detached HEAD（只想看某個 commit / tag）
git worktree add --detach ../proj-v1 v1.0

git worktree list                      # 列出
git worktree remove ../proj-hotfix     # 移除（有未 commit 變更會拒絕）
git worktree prune                     # 清掉目錄已不存在的 metadata
git worktree move ../a ../b            # 搬移
git worktree lock ../proj-usb          # 防止被 prune（例如外接硬碟）
```

---
### 3.1 實測：建立與列出

main worktree 裡有未 commit 的變更（`app.txt` 多了一行 `wip`），直接開 hotfix worktree：

```bash
$ git worktree add -b hotfix ../proj-hotfix main
Preparing worktree (new branch 'hotfix')
HEAD is now at a722c47 init

$ git worktree list
demo/proj         a722c47 [main]
demo/proj-hotfix  a722c47 [hotfix]

$ cat ../proj-hotfix/app.txt    # 新 worktree 是乾淨的 main 內容
v1

$ git status --short            # 原本的工作目錄完全沒被動到
 M app.txt
```

不需要 stash，手上的變更原封不動。

---
### 3.2 實測：commit 即時互通

```bash
$ cd ../proj-hotfix && echo fix > fix.txt && git add . && git commit -qm "fix bug"
$ cd ../proj
$ git log --oneline hotfix      # 在 main worktree 直接看得到
224aff7 fix bug
a722c47 init
```

---
### 3.3 實測：移除

```bash
# hotfix worktree 有未 commit 變更
$ git worktree remove ../proj-hotfix
fatal: '../proj-hotfix' contains modified or untracked files, use --force to delete it

$ git worktree remove --force ../proj-hotfix

$ git branch --list hotfix      # 移除 worktree 不會刪 branch
  hotfix
```

branch 要另外 `git branch -d hotfix`。

---
### 3.4 實測：直接 rm -rf 的後果

```bash
$ rm -rf ../proj-v1
$ git worktree list
demo/proj     a722c47 [main]
demo/proj-v1  a722c47 (detached HEAD) prunable

$ git worktree prune
$ git worktree list
demo/proj  a722c47 [main]
```

Git 會標記為 `prunable`，但在 `prune` 之前 metadata 仍留在 `.git/worktrees/`。若該 worktree 當時 checkout 某個 branch，那個 branch 會一直被視為「使用中」。

---
## 4. 內部結構

linked worktree 的 `.git` 是**檔案**，不是資料夾：

```bash
$ cat ../proj-hotfix/.git
gitdir: demo/proj/.git/worktrees/proj-hotfix

$ ls .git/worktrees/proj-hotfix
HEAD  ORIG_HEAD  commondir  gitdir  index  logs
```

```mermaid
graph LR
    A["proj-hotfix/.git<br/>(檔案)"] -- gitdir --> B["proj/.git/worktrees/proj-hotfix/<br/>HEAD, index, logs"]
    B -- commondir --> C["proj/.git/<br/>objects, refs, config"]
    B -- gitdir --> A
```

- `HEAD`、`index`：這個 worktree 自己的
- `commondir`：指回共用的 `proj/.git`
- `gitdir`：反向記錄工作目錄位置（`prune` 用它判斷目錄是否還在）

因此 linked worktree 很輕量：只多了工作目錄檔案，objects 不重複。

---
## 5. 限制：同一 branch 不能同時 checkout 兩次

```bash
$ git worktree add ../x main
Preparing worktree (checking out 'main')
fatal: 'main' is already used by worktree at 'demo/proj'
```

原因：如果兩個工作目錄都在 `main`，其中一邊 commit 會移動 `main`，另一邊的 index 與檔案就和 `HEAD` 對不上。

解法：

- 開新 branch：`git worktree add -b new-branch ../x main`
- 用 `--detach`
- 先讓原 worktree 切到別的 branch，`main` 就空出來了：

```bash
$ git switch -c tmp -q
$ git worktree add ../y main
Preparing worktree (checking out 'main')
HEAD is now at a722c47 init
```

同理，**被某個 worktree checkout 的 branch 不能刪除**：

```bash
$ git branch -D main
error: cannot delete branch 'main' used by worktree at 'demo/y'
```

---
## 6. 注意事項

---
### 6.1 untracked / ignored 檔案不會跟過去

```bash
$ echo SECRET=1 > .env           # main worktree 裡的 untracked 檔案
$ git worktree add -b feat ../z main
$ ls -A ../z
.git
app.txt
```

新 worktree 只有 commit 裡的檔案。`.env`、`node_modules`、`.venv`、build 產物都要各自準備。

（實測的 `.env` 是 untracked，repo 沒有 `.gitignore`。ignored 檔案同樣不會出現是**推論**：`worktree add` 只 checkout commit 內容，ignored 檔案本來就不在 commit 裡。）

---
### 6.2 config 預設共用；per-worktree config 要先開 extension

```bash
$ git config --worktree user.name wt
fatal: --worktree cannot be used with multiple working trees unless the config
extension worktreeConfig is enabled. ...

$ git config extensions.worktreeConfig true
$ cd ../z && git config --worktree user.name wt
$ git config user.name            # 在 z 裡
wt
$ cd ../proj && git config user.name   # 在 proj 裡，不受影響
Claude
```

---
### 6.3 其他

- hooks 共用（放在共用的 `.git/hooks`）。
- worktree 建議放在 repo 外（如 `../proj-xxx`）；放 repo 內要加進 `.gitignore`。（推論：否則主 worktree 的 `git status` 會把它當 untracked 目錄。未查證）
- submodule 與 worktree 搭配的支援不完整，官方文件標為實驗性。（未查證）

---
## 7. 常見用途

- **Hotfix 插隊**：不 stash、不打斷目前工作
- **Review PR**：在獨立目錄 checkout 並實際執行
- **長時間 build/test**：一個 worktree 跑，另一個繼續寫
- **平行開發 / 多個 AI agent**：各自在自己的 worktree 改檔案，互不覆蓋
- **版本比對**：舊版與新版並排執行

典型流程：

```bash
cd ~/proj                                   # 正在 feature-a，有未 commit 變更
git worktree add -b fix-login ../proj-fix main
cd ../proj-fix
# ...修 bug、commit、push...
cd ~/proj
git worktree remove ../proj-fix
git branch -d fix-login                     # branch 要另外刪
```

---
## 8. 與替代方案比較

| | `git stash` | 再 `git clone` | `git worktree` |
|---|---|---|---|
| 同時保有多個 branch 的工作目錄 | ✗ | ✓ | ✓ |
| 磁碟用量 | 最少 | objects 全部複製 | 只多工作目錄檔案 |
| commit 是否即時互通 | — | 需 push/fetch | 即時 |
| 適合情境 | 短暫切換 | 完全隔離 | 平行開發 |

---
## Self-Test

**Q1.** linked worktree 目錄裡的 `.git` 是什麼？

<details>
<summary>答案</summary>

是一個**檔案**，內容為 `gitdir: <main repo>/.git/worktrees/<name>`，指向該 worktree 專屬的 metadata 目錄（`HEAD`、`index` 等）。
</details>

**Q2.** 以下哪些是每個 worktree 各自獨立的？ objects、`HEAD`、branches、index、hooks

<details>
<summary>答案</summary>

`HEAD` 和 index 是獨立的；objects、branches、hooks 是共用的。
</details>

**Q3.** 在 `proj` checkout `main` 的狀態下執行 `git worktree add ../x main` 會怎樣？為什麼？

<details>
<summary>答案</summary>

失敗：`fatal: 'main' is already used by worktree at ...`。同一 branch 若被兩個工作目錄 checkout，一邊 commit 會讓另一邊的 index 與 `HEAD` 不一致，所以 Git 禁止。可用 `-b` 開新 branch 或 `--detach`。
</details>

**Q4.** `git worktree remove` 之後，該 worktree 的 branch 還在嗎？

<details>
<summary>答案</summary>

還在。移除 worktree 只刪工作目錄與 metadata，branch 要另外 `git branch -d`。
</details>

**Q5.** 直接 `rm -rf` 掉 linked worktree 目錄會留下什麼問題？怎麼處理？

<details>
<summary>答案</summary>

`.git/worktrees/<name>` 的 metadata 仍在，`git worktree list` 顯示 `prunable`，該 branch 也仍被視為使用中（無法在別處 checkout 或刪除）。執行 `git worktree prune` 清除。
</details>

**Q6.** 主 worktree 有 `.env`（untracked），新建的 worktree 會有嗎？

<details>
<summary>答案</summary>

不會。新 worktree 只包含 commit 裡的檔案，untracked / ignored 檔案（`.env`、`node_modules` 等）要自己複製或重新安裝。
</details>

**Q7.** 想讓某個 worktree 用不同的 `user.name`，要怎麼做？

<details>
<summary>答案</summary>

先 `git config extensions.worktreeConfig true`，再到該 worktree 執行 `git config --worktree user.name <name>`。沒開 extension 時 `--worktree` 會報錯。
</details>