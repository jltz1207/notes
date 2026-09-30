---
title: 只在本機忽略檔案
aliases:
  - git info exclude
  - skip-worktree
tags:
  - git
created: 2026-09-29
related:
  - "[stop tracking](../basic-concept/stop-tracking.md)"
---
# Git：只在本機忽略檔案（不改 .gitignore）

---
## TL;DR

- 未被 track 的檔案 → 寫進 `.git/info/exclude`（語法同 `.gitignore`，不會被 commit）。
- 已被 track、只想忽略本機修改 → `git update-index --skip-worktree <file>`。
- 所有 repo 都要忽略 → `core.excludesFile`。
- 要讓檔案徹底離開 repo → `git rm --cached`（見 [stop-tracking.md](../basic-concept/stop-tracking.md)）。

---
## 先判斷檔案是否已被 track

```bash
git ls-files <file>
```

- **沒輸出** → 未被 track → 用「情況 1」
- **有輸出** → 已被 track → 用「情況 2」

---
## 情況 1：未被 track 的檔案 → `.git/info/exclude`

`.git/info/exclude` 語法同 `.gitignore`，但**只在本機生效、不會被 commit**。

---
### 設定

編輯 `.git/info/exclude`，加入要忽略的 pattern（不要加 `#`，`#` 開頭是註解）：

```gitignore
# exclude patterns (uncomment them if you want to use them):
# *.[oa]
# *~
CLAUDE.md
```

或用指令加入：

```bash
echo "CLAUDE.md" >> .git/info/exclude
```

---
### 寫法與範圍

| 寫法 | 忽略範圍 |
|---|---|
| `CLAUDE.md` | 任何目錄下的 `CLAUDE.md` |
| `/CLAUDE.md` | 只限 repo 根目錄 |

---
### 驗證

```bash
git check-ignore -v CLAUDE.md
```

- 有輸出（例如 `.git/info/exclude:4:CLAUDE.md	CLAUDE.md`）→ 已生效
- 沒輸出 → 未生效

---
### 延伸：套用到本機所有 repo

```bash
git config --global core.excludesFile ~/.gitignore_global
```

---
## 情況 2：已被 track 的檔案 → `skip-worktree`

`.git/info/exclude` 對已 track 的檔案**無效**。
若是要讓檔案徹底離開 repo（所有人都不再追蹤），用 `git rm --cached`，見 [stop-tracking.md](../basic-concept/stop-tracking.md)。
若檔案要繼續留在 repo，只是不想記錄本機修改（例如 `web.config`、`appsettings.json` 的本機連線字串），用 `skip-worktree`。

---
### 指令

```bash
git update-index --skip-worktree <file>      # ignore local changes
git update-index --no-skip-worktree <file>   # undo
git ls-files -v | grep ^S                    # list skip-worktree files
```

---
### 注意事項

- 遠端有人改了同一檔案時，`git pull` 可能失敗 → 先 `--no-skip-worktree`，處理完再設回去
- 設定只存在本機 index，**重新 clone 後要再設一次**
- 不建議用 `--assume-unchanged` 代替：它是效能用途，Git 可能在某些操作時重設

---
## 總結

| 目的 | 做法 | 影響範圍 |
|---|---|---|
| 新檔案不想被加入 | `.git/info/exclude` | 本 repo、只限本機 |
| 所有 repo 都忽略某類檔案 | `core.excludesFile` | 本機所有 repo |
| 已 track 的檔案，忽略本機修改 | `skip-worktree` | 本 repo、只限本機 |

> Sourcetree：按工具列的 **Terminal** 按鈕，即可在該 repo 執行上述指令。