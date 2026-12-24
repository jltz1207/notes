---
title: Claude Code — Background Session 的 Isolation Guard
aliases: [isolation guard, bgIsolation]
tags: [claude-code, fork, background-session, git-worktree]
created: 2026-09-22
related:
  - "[[01-branch-vs-fork-vs-subtask]]"
  - "[[01-fork-in-practice]]"
---

# Claude Code — Background Session 的 Isolation Guard

> [!summary] TL;DR
> - 在 git repo 裡，background session（包含 `/fork` 出來的）用 Edit/Write 寫共用 checkout 會被擋；Claude 要先把 session 搬進 `.claude/worktrees/` 下自己的 git worktree 才能改。
> - Guard 是「預設安全」：平行的 session 可以讀同一份 checkout，但各自寫到自己的 worktree。
> - `worktree.bgIsolation: "none"` 可關掉 guard，但只對**之後新開**的 session 生效；只適合寫入範圍互不重疊的情況。

> [!info] 查證
> - 查證日期：2026-09-29；Claude Code 2.1.284。
> - 機制、設定 key 與例外條件都對照了官方 Agent view 文件。
> - 「只對新 session 生效」來自 2.1.283 實測（見 <u>Section 0</u>；摘要也在 [fork/01-fork-in-practice.md](fork/01-fork-in-practice.md) <u>Section 5.1</u>）。

---
## 0. 遇到的問題

Fork 寫檔被`隔離守衛擋住`

```mermaid
flowchart TD
    A["Fork 用 Write / Edit 寫<br/>notes_draft/Day7/...md"] -->|"❌ 目標在共用 checkout"| B["隔離守衛：<br/>須先搬進 git worktree"]
    B --> S1["A. 回主線寫"]
    B --> S2["B. 讓 fork 進 worktree"]
    B --> S3["C. 關掉守衛"]
    S3 --> F["Edit .claude/settings.json<br/>worktree.bgIsolation = none"]
    F -->|"✅ 寫得進去"| G["但對當前 session 無效<br/>要新開的 session 才生效"]
```

- 轉錄 fork 沒被擋：檔案由 Python script 經 shell 寫入，不是用 Edit/Write tool，符合守衛「blocks Edit/Write」的範圍描述。**未查證：**「shell 寫入筆記檔確實不被擋」這半句本 session 沒實測。
- **設定 key 已確認**（官方文件）：`"worktree": {"bgIsolation": "none"}`，放在專案 `.claude/settings.json`。

**改了不一定馬上有用。** 實測（claude 2.1.283）：在一個已經跑起來的 background session 裡把 `bgIsolation` 設成 `"none"`，該 session 的守衛**不會**解除；生效的是**之後新開**的 fork / background session。

原因的推測（**未查證**，官方文件只記載 `worktree.bgIsolation`，沒提下面第 1、2 層）：隔離模式有三層優先序，`.claude/settings.json` 是最低層；第 2 層只要 job state 存在就直接採用，讀不到第 3 層。

```mermaid
flowchart LR
    E1["1. env var<br/>CLAUDE_BG_ISOLATION"] --> E2["2. 該 job 的 state.json<br/>~/.claude/jobs/(id)/bgIsolation"]
    E2 --> E3["3. .claude/settings.json<br/>worktree.bgIsolation"]
```

- 箭頭是查找順序：前一層有值就直接用，不會再看後面。
- 改 `settings.json` 對已經在跑的 session 沒反應，推測是第 2 層的 `state.json` 先被採用（未查證，見上文）。

> [!warning] 這不是死結
> 早期版本把這裡記成「守衛保護自己的設定檔 → 死結」。實際上 `.claude/settings.json` **可以**被 Edit／Write 改——守衛自己的錯誤訊息就是叫你去改那個檔，不可能同時擋它。真正讓人以為「關不掉」的是設定只對新 session 生效，不是權限被鎖死。

**解法：**

| 方法 | 做法 | 備註 |
|---|---|---|
| **A. 回主線寫 note**（推薦） | 在主線輸入「從 day7 Part C 開始寫 note」 | 分工最清楚 |
| B. 讓 fork 用 worktree | 回答 fork「好，開 git worktree」，寫完 merge 回 main | 適合多個 fork 並行寫 note |
| C. 關掉守衛 | 設好 `worktree.bgIsolation: "none"` 之後**另開** fork；或以 `CLAUDE_BG_ISOLATION=none` 啟動（**未查證**） | 救不了當前 session。有多個 fork 並行時，仍有互相覆蓋 `progress.md` 等共用檔案的風險 |

---
## 1. 基本概念

- **checkout**：專案實際展開在磁碟上的 working directory（working copy）。`.git` 存歷史，checkout 是取出來可編輯的那份檔案。
- **共用 checkout**：多個 session（主 session、background session／fork）指向同一份 working directory。
- **git worktree**：從同一個 repository 額外建立的獨立 working directory，可 checkout 不同 branch，彼此不影響。
- **Isolation guard**：background session 用 **Edit/Write** 寫入前，檢查目標是否在共用 checkout；若是就擋下，要求先搬進 git worktree。經 shell（例如 Python script）寫檔不在這個範圍內（見 [fork/01-fork-in-practice.md](fork/01-fork-in-practice.md) <u>Section 5.1</u>）。

```mermaid
flowchart TD
    S["Background session<br/>啟動在你的 working directory"] --> W{"要用 Edit/Write 改檔"}
    W -->|"屬於例外（見 Section 2）"| OK["直接寫"]
    W -->|"bgIsolation = none"| OK
    W -->|"其他情況"| G["擋下 → Claude 把 session 搬進<br/>.claude/worktrees/ 下的 worktree"]
    G --> OK2["在自己的 worktree 寫"]
```

- 只有「不屬於例外、也沒關掉 `bgIsolation`」時才會被擋。
- 被擋不是終點：Claude 會把 session 搬進 worktree，再繼續寫。

---
## 2. 不會觸發 guard 的情況（官方列出）

- session 本身已經在一個 linked git worktree 裡
- 要改的檔案位於某個 linked git worktree 裡
- working directory 不是 git repo，且沒有設定 `WorktreeCreate` hook
- 寫入目標在 working directory 之外

---
## 3. 為什麼需要 guard

預設安全：避免主 session 與 fork 同時修改同一份 working directory，造成：

- 檔案互相覆蓋
- 不預期的 conflict
- 主 session 的內容被悄悄改掉，難以追查

---
## 4. 被擋下時

三個選項（A. 回主線寫／B. 讓 fork 進 worktree／C. 關掉 guard）:

| 情況 | 選擇 |
|---|---|
| 兩個 session 可能改到同一批檔案 | B（worktree） |
| 寫作需要審閱，或只是偶爾寫一下 | A（回主線） |
| 寫入範圍確定互不重疊（見 <u>Section 6</u>） | C（關掉 guard） |

---
## 5. 關掉 guard

```json
{
  "worktree": {
    "bgIsolation": "none"
  }
}
```

- 放在專案 `.claude/settings.json`。設成 `"none"` 後，background session 直接改你的 working copy，不搬進 worktree。
- **只對新開的 session 生效**，已經在跑的 session 不受影響（2.1.283 實測）。
- 要在啟動時就關掉，可用 env var `CLAUDE_BG_ISOLATION=none`（**未查證**，官方文件沒列）。

---
### 5.1 關掉的風險

1. **檔案互相覆蓋**：後寫的蓋掉先寫的，而且沒有警告。
2. **主 session context 過時**：主 session 根據舊內容做 Edit，可能失敗，或悄悄寫出錯誤結果。
3. **Git 狀態混亂**：`git status`／`git diff` 分不清是誰改的；commit 可能混入不該一起的內容；`git checkout`、`git stash`、`git reset --hard` 可能讓另一邊未 commit 的修改遺失。
4. **難以 debug 與回溯**：沒有獨立 branch 或 worktree 可以對照。

---
## 6. 關掉時風險較低的情況

- Fork 只寫**全新的獨立檔案**（例如 `notes_draft/Day7/...md`），主 session 不碰同一路徑
- 同一時間只有一個 session 在寫入
- 專案已 commit 或有備份，最壞情況可還原
