---
type: pitfall
status: draft
prerequisites: []
related: []
last_reviewed: 2026-08-06
checked_against_version: null
---

# Worktree 定義錯誤(vault 內部不一致修正記錄)

## 症狀

若你先讀了 `workflows/0_long-session-best-practices.md:8`(「Worktrees: each commit stores feature changed by Claude」),再讀到 `claude-md/02-scopes-and-locations.md` 裡對 worktree 的正確說明,兩者對不上——你會不確定該信哪一篇。這篇筆記本身不是一個「產品行為」的失效模式,而是**vault 內部兩篇筆記互相矛盾**的記錄。

## 根本原因

`workflows/0_long-session-best-practices.md:8` 的原句完全沒有描述 worktree 實際上是什麼(它談的是「每次 commit 儲存 Claude 改了什麼」,這是 commit 的行為,不是 worktree 的定義)。這個錯誤在 `claude-code-progress.md` 的自我審計裡已經被指出過,但截至本篇撰寫時**尚未被修正**,兩篇筆記仍同時存在於 vault 裡。

正確定義(依 `claude-md/02-scopes-and-locations.md`):`git worktree` 讓同一個 repo 同時 checkout 多個分支到不同資料夾,共用同一份 `.git` 物件庫,讓你不用 stash 就能平行處理多條開發線。

## 修法

以 `claude-md/02-scopes-and-locations.md` 的定義為準。若之後要動手修正 `workflows/0_long-session-best-practices.md:8` 本身,依 vault 的工作慣例(見 `claude-code/CLAUDE.md`)不可當作 drive-by 順手改掉——要嘛是因為任務本身就是在編輯那份檔案,要嘛應該明確標記、留給之後專門處理,不在寫這篇 pitfall 筆記的過程中直接動手改。

## 如何提早發現

凡是 vault 裡對同一個詞(worktree、hooks schema 等)出現兩種以上說法時,先查 `claude-md/` 系列與 `claude-code-progress.md` 的審計紀錄是否已經對其中一種下過判斷——這兩處是目前 vault 裡「已知正確」與「已知錯誤」內容的主要對照來源。

## 我什麼時候會用它,什麼時候不會
> TODO: 填寫後才可將 status 改為 solid

## 我實際跑出來的觀察
> TODO: 填寫後才可將 status 改為 solid

## 未解問題
> TODO: 填寫後才可將 status 改為 solid

## References
- `claude-md/02-scopes-and-locations.md`(正確定義)
- `workflows/0_long-session-best-practices.md:8`(錯誤定義,尚未修正)
- `claude-code-progress.md`(最早指出此錯誤的審計紀錄)
