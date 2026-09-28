# Isolation Guard 筆記

## 1. 基本概念

- **checkout**：專案實際展開在磁碟上的 working directory（working copy），`.git` 存歷史，checkout 是取出來可編輯的那份檔案
- **共用 checkout**：多個 session（主 session、background session／fork）指向同一份 working directory
- **git worktree**：從同一個 repository 額外建立獨立的 working directory，可 checkout 不同 branch，彼此不影響
- **Isolation guard**：在 background session 寫入檔案前，檢查目標是否在共用 checkout；若是就擋下，要求先開 git worktree

## 2. 為什麼需要 Guard

預設安全：避免主 session 與 fork 同時修改同一份 working directory，造成：

- 檔案互相覆蓋
- 不預期的 conflict
- 主 session 的內容被悄悄改掉，難以追查

## 3. 被擋下時的三個選項

| 選項 | 做法 | 特點 |
|------|------|------|
| A. 回主線寫 | 不在 fork 寫，改由主 session 操作 | 最單純，無衝突風險 |
| B. 讓 fork 進 worktree | 給 fork 獨立的 working directory，做完再 merge | 最安全，多一道 merge 流程 |
| C. 關掉守衛 | 設定 `worktree.bgIsolation = none` | 寫得進去，但風險自負 |

## 4. 關掉 Guard 的風險

1. **檔案互相覆蓋**：後寫的蓋掉先寫的，且沒有警告
2. **主 session context 過時**：主 session 基於舊內容做 Edit，可能失敗或悄悄寫出錯誤結果
3. **Git 狀態混亂**：`git status` / `git diff` 分不清誰改的；commit 可能混入不該一起的內容；`git checkout`、`git stash`、`git reset --hard` 可能讓另一邊未 commit 的修改遺失
4. **難以 debug 與回溯**：沒有獨立 branch 或 worktree 可對照

## 5. 風險較低的情況

- Fork 只寫**全新的獨立檔案**（例如 `notes_draft/Day7/...md`），主 session 不碰同一路徑
- 同一時間只有一個 session 在寫入
- 專案已 commit 或有備份，最壞情況可還原

## 6. 重點提醒

- 若兩個 session 可能改到同一批檔案 → 選 **B（worktree）**
- `worktree.bgIsolation = none` 寫在 `.claude/settings.json`
- 這個設定**只對新開的 session 生效**，對當前 session 無效

## 7. 一句話總結

Guard 是「預設安全」的機制；關掉它等於告訴系統「我知道風險，讓我直接寫」，只適合寫入範圍互不重疊的情況。