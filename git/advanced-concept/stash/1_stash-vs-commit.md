---
title: git stash
aliases:
  - stash
  - stash vs commit
tags:
  - git
  - workflow
created: 2026-09-29
related:
  - "[git worktree](../worktree/1_concept.md)"
---
# git stash

> 查證日期：2026-09-29
> 測試環境：git 2.43.0、Linux x86_64
> 以下輸出皆為實際執行結果（hash 會因環境不同而改變）。

<br/>

> 還沒 git add 過的檔案是 untracked，`預設的 git stash 不會收它`

---
## TL;DR

- `git stash` 把**尚未 commit 的變更**暫存起來，讓工作目錄回到與 `HEAD` 一致的乾淨狀態，之後再取回。
- 預設**不含 untracked 檔案**，要加 `-u`。
- `pop` = 套用 + 刪除；`apply` = 只套用。
- 預設 `pop` **不會還原 staged 狀態**，要加 `--index`。
- stash 在底層也是 commit，但不屬於任何 branch、不會被 push，只適合短暫切換。

---
## 1. 要解決的問題

在 `feature-a` 改到一半，需要切到 `main` 修 bug。若未 commit 的變更會被目標 branch 覆蓋，Git 會拒絕切換。stash 讓你先把變更收起來：

```mermaid
sequenceDiagram
    participant W as 工作目錄 (feature-a)
    participant S as stash 清單
    W->>S: git stash（收起變更）
    Note over W: 工作目錄變乾淨
    W->>W: git switch main / 修 bug / commit
    W->>W: git switch feature-a
    S->>W: git stash pop（取回變更）
```

- Stash 收起變更之後才能乾淨地切 branch，回來後要自己 `pop` 才會取回。

```bash
git stash
git switch main
# ...修 bug、commit...
git switch feature-a
git stash pop
```

---
## 2. 基本用法

### 2.1 stash：收起變更

初始狀態：`app.txt` 未 staged 的修改、`lib.txt` 已 staged、`new.txt` 是 untracked。

```bash
$ git status --short
 M app.txt
M  lib.txt
?? new.txt

$ git stash
Saved working directory and index state WIP on main: b6a0e3d init

$ git status --short
?? new.txt
```

`new.txt` 還留在工作目錄，因為**預設不收 untracked 檔案**。

---
### 2.2 `-u` 與 `-m`

```bash
$ git stash push -u -m "wip: login form"
Saved working directory and index state On main: wip: login form

$ git status --short          # 連 untracked 都收了，完全乾淨
$ git stash list
stash@{0}: On main: wip: login form
stash@{1}: WIP on main: b6a0e3d init
```

- `-u`（`--include-untracked`）：連同 untracked 檔案
- `-m`：加上說明；沒加的會顯示成 `WIP on <branch>: <commit>`，多筆之後很難分辨

補充：工作目錄沒有任何變更時執行 `git stash push -m ...`，不會建立新的 stash（實測 `stash list` 沒有多出那一筆）。

---
### 2.3 list / show：查看

stash 是一個 **stack**，`stash@{0}` 永遠是最新的一筆。

```bash
$ git stash show stash@{1}          # 摘要
 app.txt | 1 +
 lib.txt | 1 +
 2 files changed, 2 insertions(+)

$ git stash show -p stash@{0}       # 完整 diff
diff --git a/app.txt b/app.txt
...
 v1
+v3
```

---
### 2.4 pop vs apply：取回

```bash
$ git stash pop
...
Dropped refs/stash@{0} (d662fa89...)     # 套用後刪除

$ git stash apply
...                                      # 套用，但 stash 仍在清單中
$ git stash list
stash@{0}: WIP on main: b6a0e3d init
```

| | `pop` | `apply` |
|---|---|---|
| 套用變更 | ✓ | ✓ |
| 成功後從清單刪除 | ✓ | ✗ |
| 適合情境 | 一般取回 | 同一份變更要套到多個 branch |

---
### 2.5 drop / clear：刪除

```bash
$ git stash drop stash@{1}
Dropped stash@{1} (883294c4...)

$ git stash clear            # 清空全部，無法用一般方式復原
```

---
## 3. 容易踩的坑

### 3.1 預設 pop 不會還原 staged 狀態

stash 時 `lib.txt` 是 staged（`M `）。直接 `pop`：

```bash
$ git stash pop
$ git status --short
 M app.txt
 M lib.txt      # 變成 unstaged 了
?? new.txt
```

加上 `--index` 才會還原：

```bash
$ git stash pop --index
$ git status --short
 M app.txt
M  lib.txt      # 維持 staged
?? new.txt
```

> 常見說法是「stash 會記住 staged / unstaged，pop 時還原原樣」。實測結果：stash **有記錄** index（見 <u>Section 4</u>），但預設 `pop` / `apply` **不還原** staged 狀態，需要 `--index`。

---
### 3.2 工作目錄有衝突的變更時，pop 會直接中止

```bash
$ git stash pop
error: Your local changes to the following files would be overwritten by merge:
	app.txt
Please commit your changes or stash them before you merge.
Aborting
...
The stash entry is kept in case you need it again.
```

什麼都沒套用，stash 保留。先處理掉手上的變更再 pop。

---
### 3.3 內容衝突：pop 失敗，stash 不會被刪

stash 之後，同一檔案在 branch 上又被 commit 修改：

```bash
$ git stash pop
Auto-merging app.txt
CONFLICT (content): Merge conflict in app.txt
...
The stash entry is kept in case you need it again.

$ git status --short
UU app.txt
```

- exit code 為 1
- 需要手動解衝突，完成後**自己 `git stash drop`**，否則那筆 stash 會一直留著

---
### 3.4 用 `stash branch` 避開衝突

```bash
$ git stash branch from-stash
Switched to a new branch 'from-stash'
...
Dropped refs/stash@{0} (2a91d66f...)
```

它會從**當初 stash 時的 commit** 開一條新 branch，再把 stash 套上去，因此不會與後來的 commit 衝突。成功後自動 drop。

---
### 3.5 stash 不綁定 branch

在 `main` stash，切到 `other` 再 `pop`，可以正常套用：

```bash
$ git switch -q -c other
$ git stash pop
On branch other
...
Dropped refs/stash@{0} (42709370...)
```

stash 清單是整個 repo 共用的（包含所有 worktree）。好處是能搬移變更，壞處是容易忘記哪筆屬於哪個工作。

---
## 4. 底層：stash 其實是 commit

```bash
$ git cat-file -p refs/stash
tree 4667bf5b...
parent b6a0e3d3...     # stash 當時的 HEAD
parent 51085871...     # index 狀態
...
WIP on from-stash: b6a0e3d init

$ git log --oneline --graph refs/stash
*   1f96380 WIP on from-stash: b6a0e3d init
|\
| * 5108587 index on from-stash: b6a0e3d init
|/
* b6a0e3d init
```

加 `-u` 時會多一個 parent，專門存 untracked 檔案：

```bash
$ git log --oneline --graph refs/stash
*-.   883294c WIP on from-stash: b6a0e3d init
|\ \
| | * 0c2d9de untracked files on from-stash: b6a0e3d init
| * acc200f index on from-stash: b6a0e3d init
|/
* b6a0e3d init
```

```mermaid
graph BT
    W["WIP commit<br/>（工作目錄狀態）"] --> H["HEAD<br/>stash 當時的 commit"]
    W --> I["index commit<br/>（staged 狀態）"]
    W -.->|"-u 時才有"| U["untracked commit"]
    I --> H
    R["refs/stash"] --> W
```

- `refs/stash` 指向最新一筆；舊的幾筆存在 `refs/stash` 的 reflog 中（這就是 `stash@{n}` 的由來）
- 因為記錄了 index commit，`--index` 才能還原 staged 狀態

---
## 5. stash 與 commit 的差別

兩者都會把變更存進 Git，但**目的不同**：

- **commit**：正式記錄一個版本，成為專案歷史的一部分
- **stash**：暫時把手上的變更收起來，之後取回繼續改

| | commit | stash |
|---|---|---|
| 用途 | 保存有意義的變更 | 暫時清空工作目錄 |
| 是否屬於 branch | 是，接在 branch 的歷史上 | 否，放在 repo 共用的 stash 清單 |
| 會不會 push 到 remote | 會（push 時） | 不會，只存在本機 |
| 出現在 `git log` | 是 | 否（用 `git stash list` 查看） |
| 預期存在多久 | 永久 | 短暫，取回後通常就刪除 |
| 取回方式 | 已在 branch 上，不需取回 | `git stash pop` / `apply` |
| 是否需要完整、可運作 | 理想上是 | 不需要，半成品也可以 |

底層格式很像（stash 也是 commit 物件，見 <u>Section 4</u>），差別主要在**用法與可見性**。

---
## 6. 該用哪一個？

- 變更有意義、會保留下來 → **commit**
- 只是要暫時切去別的 branch，幾分鐘後就回來 → **stash**
- 要離開比較久、或擔心忘記 → **WIP commit**
- 需要同時在兩個 branch 上工作 → [git worktree](../worktree/1_concept.md)

WIP commit 的做法：

```bash
$ git commit -qam "WIP: login form"
$ git log --oneline -2
8c4cc4b WIP: login form
b6a0e3d init

# ...切去別處，之後回來...
$ git reset --soft HEAD~1
$ git status --short
M  app.txt
M  lib.txt
```

- 好處：綁在 branch 上，不會散落在共用清單裡被遺忘；必要時可以 push 到 remote 備份
- 注意：`commit -a` 會把所有已追蹤的變更都 stage，`reset --soft` 之後**全部都是 staged**，原本的 staged / unstaged 區分不會保留（實測 `app.txt` 原本是 unstaged，還原後變成 staged）
- 注意：`commit -a` 不包含 untracked 檔案，需要的話先 `git add`

---
## 7. 指令速查

```bash
git stash                          # 收起已追蹤檔案的變更
git stash push -u -m "msg"         # 連 untracked 一起收，並加說明
git stash list                     # 列出
git stash show -p stash@{n}        # 查看內容
git stash pop                      # 套用最新一筆並刪除
git stash pop --index              # 同上，並還原 staged 狀態
git stash apply stash@{n}          # 套用但保留
git stash drop stash@{n}           # 刪除一筆
git stash clear                    # 全部清空
git stash branch <name>            # 從 stash 開新 branch 並套用
```

---
## Self-Test

**Q1.** 工作目錄有一個新建、未 `git add` 的檔案，執行 `git stash` 後它會怎樣？

<details>
<summary>答案</summary>

留在工作目錄。預設 stash 不收 untracked 檔案，要用 `git stash -u`。
</details>

**Q2.** `pop` 和 `apply` 差在哪？

<details>
<summary>答案</summary>

兩者都會套用變更；`pop` 成功後會把該筆從清單刪除，`apply` 會保留。
</details>

**Q3.** stash 時有一個檔案是 staged，直接 `git stash pop` 後它是什麼狀態？

<details>
<summary>答案</summary>

變成 unstaged。預設不還原 index，要用 `git stash pop --index`。
</details>

**Q4.** `git stash pop` 發生內容衝突時，那筆 stash 還在嗎？解完衝突後要做什麼？

<details>
<summary>答案</summary>

還在（`The stash entry is kept`）。解完衝突後要手動 `git stash drop`。
</details>

**Q5.** 想取回一筆舊 stash，但 branch 已經改動很多、預期會衝突，有什麼辦法？

<details>
<summary>答案</summary>

`git stash branch <name>`：從當初 stash 時的 commit 開新 branch 再套用，不會跟後來的 commit 衝突。
</details>

**Q6.** 用 `git log --graph refs/stash` 看一筆用 `-u` 建立的 stash，會看到幾個 parent？各代表什麼？

<details>
<summary>答案</summary>

三個：stash 當時的 `HEAD`、index 狀態的 commit、untracked 檔案的 commit。
</details>

**Q7.** 在 `main` 建立的 stash，可以在 `feature` branch 上 pop 嗎？

<details>
<summary>答案</summary>

可以。stash 不綁定 branch，整個 repo 共用同一份清單。
</details>

**Q8.** 用 `commit -am` 做 WIP commit，再 `git reset --soft HEAD~1`，原本 unstaged 的變更會變成什麼狀態？

<details>
<summary>答案</summary>

staged。`commit -a` 已經把所有追蹤檔案的變更 stage，`reset --soft` 只移動 `HEAD`，index 保持不變，所以原本的 staged / unstaged 區分不會保留。
</details>