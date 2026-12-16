---
title: 用 SourceTree 操作 stash
aliases:
  - sourcetree stash
tags:
  - git
  - sourcetree
created: 2026-09-29
related:
  - "[git stash](1_stash-vs-commit.md)"
---
## TL;DR

- 工具列 **Stash** 按鈕建立；Message = `-m`，Keep staged changes = `--keep-index`，Untracked files = `-u`。
- 左側 **STASHES** 區塊：點一下看 diff，右鍵只有 Apply Stash / Delete Stash。

---
## **建立 stash**

1. 點工具列上的 **Stash** 按鈕（也可以從選單 Repository → Stash Changes 進入）
2. 在 **Message** 欄位輸入說明，等同 `git stash push -m "..."`
3. 選擇性勾選：
   - **Keep staged changes**：已 stage 的變更留在工作目錄，等同 `--keep-index`
   - **Untracked files**：連新檔案一起收，等同 `-u`
   - 對話框另外還有 **Staged files / Selected files** 和 **All** 兩個選項（本篇未記錄其行為）
4. 按 **OK**

![SourceTree 的 Stash Changes 對話框：Message 欄填 add stash comment，下方有 Staged files / Selected files、Keep staged changes、Untracked files、All 四個勾選項](images/sourcetree-stash-dialog.png)

---
## **查看、取回、刪除**
建立後，stash 會出現在左側欄的 **STASHES** 區塊：

- **點一下**：右側顯示這筆 stash 的 diff，等同 `git stash show -p`
- **右鍵 → Apply Stash**：套用。
- **右鍵 → Delete Stash**：刪除，等同 `drop`

![SourceTree 左側 STASHES 區塊，右鍵選單只有 Apply Stash 與 Delete Stash 兩個選項](images/sourcetree-stash-context-menu.png)
