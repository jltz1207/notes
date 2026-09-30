```
claude -w feature-auth 
```

---
## 📝 如何delete claude -w 所建的session + worktrees?

### A: 最簡單：退出時讓 Claude Code 處理
在 -w session 裡結束時，若 worktree 沒有變更會自動清掉；有變更則會詢問要保留還是刪除。已經退出的就用下面的手動方式。


>退出 Claude Code session：
>
>| 方式 | 說明 |
>|---|---|
>| `/exit` | 輸入後按 Enter |
>| `Ctrl+C` 按兩次 | 第一次清除輸入或中斷執行，第二次退出 |
>| `Ctrl+D` | 輸入框為空時直接退出 |

---
## 📝 see status of git worktrees

```
git worktrees list
```

---
## 📝 force delete a claude worktrees

### 做法 A：先 unlock，再 remove（建議）
```
cd /mnt/c/Users/jthlee/Documents/Jason-storage/notes
git worktree unlock .claude/worktrees/glistening-beaming-reef
git worktree remove .claude/worktrees/glistening-beaming-reef
git branch -d worktree-glistening-beaming-reef
```

### 做法 B：一行強制刪除
git worktree remove -f -f .claude/worktrees/glistening-beaming-reef
- 要用兩個 -f：第一個 -f 會連未 commit 的變更一起刪，第二個 -f 才會略過 lock。

