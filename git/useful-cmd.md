---
title: 實用 git 指令
aliases:
  - useful git commands
tags:
  - git
created: 2026-09-29
related: ["[[03-sourcetree-to-git-cmd]]"]
---
## TL;DR

- 零散但好用的指令，每條附用途與拆解。

---
## 在所有 remote branch 搜尋文字

```bash
git grep "codeTextSplit(string" $(git branch -r | grep -v '\->' | sed 's/^ *//') -- "**/viewStaffSalary.aspx.cs"
```

- `git branch -r`：列出所有 remote branch；`grep -v '\->'` 去掉 `origin/HEAD -> origin/main` 這種指標行；`sed` 去掉開頭空白
- `git grep <pattern> <branch...>`：在這些 branch 的內容裡搜尋，不用 checkout
- `--` 之後是 pathspec，限制只搜尋符合的檔案（`**/` 表示任何目錄）
