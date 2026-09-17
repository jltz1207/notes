## Git 裡檔案的幾種狀態

```
Untracked ──git add──▶ Staged ──git commit──▶ Committed（Tracked）
                         ▲                         │
                         └──git add── Unstaged ◀───┘ 修改檔案
```
- untracked 只有第一次 （未stage的階段）

| 狀態 | 意思 | `git status` 顯示在 |
|---|---|---|
| **Untracked** | 新檔案，Git 從未記錄 | `Untracked files` |
| **Unstaged** | 已追蹤的檔案有修改，但還沒 `git add` | `Changes not staged for commit` |
| **Staged** | 已 `git add`，下次 commit 會包含 | `Changes to be committed` |

## 實際差別

| 操作 | Untracked | Unstaged |
|---|---|---|
| `git commit -a` | ❌ 不包含 | ✅ 自動 stage 並 commit |
| `git diff` | ❌ 看不到內容 | ✅ 顯示修改內容 |
| `git stash` | ❌ 預設不收（要加 `-u`） | ✅ 會收 |
| `git restore <file>` | ❌ 無效（Git 沒有舊版本可還原） | ✅ 捨棄修改，回到上次 commit |

## 「Unstage」這個動作

`unstage` 當動詞用時，是把檔案從 staging area 移出：

```bash
git restore --staged path/to/file
```

結果取決於檔案原本的狀態：

- **已追蹤的檔案** → 變回 **unstaged**（修改仍保留）
- **剛 `git add` 的新檔案** → 變回 **untracked**
