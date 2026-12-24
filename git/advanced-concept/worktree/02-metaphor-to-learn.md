---
title: worktree 比喻：檔案庫與辦公桌
aliases:
  - worktree metaphor
tags:
  - git
  - workflow
created: 2026-09-29
related: ["[[git/advanced-concept/worktree/01-concept]]", "[[03-remark]]"]
---
## TL;DR

- `.git` 是檔案庫（所有 branch 與歷史），工作目錄是辦公桌（一次只攤開一條 branch）。
- `git worktree add` = 多開一張桌子，共用同一座檔案庫；任何一邊 commit，另一邊立刻看得到。
- 本系列的 demo repo 是 `demo-web`（`master`），worktree 是 `proj-main`（`main-branch`）；[03-remark.md](03-remark.md)、[04-demo-merge.md](04-demo-merge.md) 延續同一個 repo。

---
## ✨`demo-web` 其實包含兩部分：
```text
demo-web/
├── .git/          ← 倉庫：所有 commit、所有 branch 的歷史都在這裡
├── index.html     ┐
├── style.css      ├ 工作目錄：你現在看得到、正在編輯的檔案
└── ...         
```

- **`.git`** 像一座**檔案庫**，保存了每條 branch、每個版本
- **工作目錄**像一張**辦公桌**，桌上攤開的是「某一條 branch 的內容」

> **問題在於你只有一張桌子**，所以同一時間只能攤開一條 branch。

---
## ✨Done Change

```text
git worktree add  -b main-branch  ../proj-main  master
└──────┬───────┘  └─────┬──────┘  └─────┬─────┘  └──┬──┘
    指令           新 branch 名稱    資料夾位置     起點
```

| 部分 | 意思 |
|---|---|
| `git worktree add` | 新增一個 worktree（另開一張桌子） |
| `-b main-branch` | **新建**一條叫 `main-branch` 的 branch |
| `../proj-main` | worktree 資料夾放在哪裡。`..` 是**目前所在目錄的上一層** |
| `master` | 新 branch 從哪個 commit 開始，這裡是 `master` 目前指向的 commit |

---
#### 整句的意思

> 從 `master` 目前的位置開一條新 branch `main-branch`，並在上一層目錄建立 `proj-main` 資料夾，把這條新 branch 攤開在裡面。

---
## ✨worktree 就是「再加一張桌子」

`git worktree add` 會在別的地方**多開一個資料夾**，當作第二張桌子，並且**共用同一座檔案庫**：

```text
Jason-storage/
├── demo-web/        ← 桌子 1：攤開 master
│   └── .git/        ← 唯一的檔案庫
└── proj-main/       ← 桌子 2：攤開 main-branch
    └── .git         ← 只是一張紙條：「檔案庫在 demo-web/.git」
```

現在你可以：

- 在 `demo-web` 資料夾改 master 的程式
- 同時在 `proj-main` 資料夾改 main-branch 的程式
- 不需要來回 checkout，也不需要 stash

>在任何一邊 commit，都會存進同一座檔案庫，所以另一邊立刻看得到那個 commit。
