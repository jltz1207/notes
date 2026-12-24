---
title: Claude Code — 長 session 最佳實踐
aliases: [long session, PreCompact, TodoWrite]
tags: [claude-code, workflow, compaction, hooks]
created: 2026-08-04
related:
  - "[[01-hook-config-schema]]"
  - "[[02-worktree-definition-corrected]]"
  - "[[01-compaction-threshold]]"
---

# Long-Session Best Practices（長 session 最佳實踐）

> [!summary] TL;DR
> - 讓 Claude 在獨立 feature branch 工作，大任務前先做 checkpoint commit；需要平行開發線時用 `git worktree`。
> - `PreCompact` hook 在 compaction 前觸發，stdin 收到的是 JSON（含 `transcript_path`），不是對話全文；要備份對話就複製 `transcript_path` 指向的檔案（實測，Claude Code 2.1.285）。
> - hook 設定必須是兩層（matcher group → `hooks` 陣列）；扁平寫法不會觸發，也不報錯。
> - 不要在 `PreCompact` hook 裡自動 `git add . && git commit`。
> - `TodoWrite` 管理當前 session 的待辦清單：追蹤多步驟工作、plan mode 可用、compaction 後可由 `PostCompact` hook 刷新。

---
## 1. Branch Isolation（分支隔離）

- **Branch**：要求 Claude 始終在獨立的 feature branch 中工作。
- **Checkpoint Commits**：執行大型任務前先 commit。
    - 如果 AI 的修改方向錯誤，開發者可以輕易還原到先前的穩定狀態。
- **Worktrees**：`git worktree` 讓同一個 repo 同時 checkout 多個分支到不同資料夾。
    - 共用同一份 `.git` 物件庫
    - 可以平行處理多條開發線，不用 stash

<br/>

> **修正說明**：此處原本誤把 worktree 描述為「每次 commit 儲存 Claude 改了什麼」，和 commit 本身的行為混為一談。
> - 正確定義見 `2_context-and-cost/claude-md/02-scopes-and-locations.md`
> - 修正記錄見 `pitfalls/02-worktree-definition-corrected.md`

---
## 2. PreCompact

在 compaction 把舊對話轉成簡短摘要之前，系統會先觸發 **`PreCompact` 事件**。

可以在 `settings.json` 的 hooks 區塊啟用：

```json
{
  "hooks": {
    "PreCompact": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "mkdir -p transcripts && cat - > transcripts/last_pre_compact.json"
          }
        ]
      }
    ]
  }
}
```

- 結構是兩層：`PreCompact` 陣列的每一項是一個 matcher group，真正的 command 放在它的 `hooks` 陣列裡（見 [3_hooks/01-hook-config-schema.md](../../3_hooks/01-hook-config-schema.md)）。
- stdin 收到的是 JSON（不是對話全文）。實測欄位：
    - `session_id`、`transcript_path`、`cwd`、`prompt_id`
    - `hook_event_name: "PreCompact"`
    - `trigger: "manual"`（`/compact` 觸發）
    - `custom_instructions: null`
- 要備份對話本身，應複製 `transcript_path` 指向的檔案。

<br/>

> **查證日期**：2026-09-29；Claude Code 2.1.285。
> **實測**：在 throwaway repo 用 `claude -p "..."`，再 `claude -p --continue "/compact"`：
> - 上面的兩層寫法 → hook 觸發，寫出 JSON。
> - 舊版筆記的扁平寫法（`"PreCompact": [{"type": "command", "command": ...}]`）→ **沒有觸發，也沒有任何錯誤訊息**。

<br/>

> [!warning] 不要在 hook 裡 `git add . && git commit`
> 舊版範例在每次 compaction 前自動 `git add .` 再 commit。
> - compaction 可能在任務做到一半時自動發生
> - 這會把半成品、甚至未加進 `.gitignore` 的敏感檔一起 commit
>
> 要 checkpoint 就手動 commit，或只備份 transcript。

---
## 3. TodoWrite（Tool）

在 Claude Code 的架構中，**`TodoWrite`** 是一個內建 tool，專門管理開發過程中的「短期記憶」與任務執行狀態。

---
### 3.1 進度追蹤（Progress Tracking）

- **Tool 本質**：`TodoWrite` 是**不需要使用者授權（None permission surface）**就能執行的內建 tool。
    - 主要副作用是**更新系統的內部狀態（Updates internal state）**。
- **Session 層級**：它建立的是 session-level 的待辦清單。
    - 隨著目前的對話進度動態更新
    - 記錄 Claude 在當前任務中已經執行過的步驟

---
### 3.2 維持任務聚焦（Task Focus）

- **多步驟導航**：最常見的用途是**追蹤多步驟工作（Track multi-step work）**。
    - 涉及多個檔案修改或複雜重構的任務，Claude 會用 todo 清單確保方向不偏離原定計畫。
- **Plan mode 的配套**：在 **plan mode** 下，`TodoWrite` 是少數被允許使用的 tool 之一。
    - Claude 會在正式改程式碼前，先用它擬定一份執行藍圖。
- **Compaction 後的延續性**：對話過長觸發 compaction 時，**`PostCompact` hook** 的典型用途之一就是**刷新 todo 狀態（Refresh todo state）**。
    - 即使舊的 tool 執行紀錄被捨棄，Claude 依然清楚接下來該做什麼。

---
### 3.3 避免遺失脈絡（Context Management）

- **和 `MEMORY.md` 的區別**：
    - **`MEMORY.md`**：存放**跨 session 持續（Persist across sessions）**的資訊，例如開發者的偏好或專案的特殊技術債。
    - **Todo 清單**：專注於**當前對話（Current conversation）**的即時細節。
- **防止無限循環**：明確標註「已完成」與「待處理」的子任務。
    - 引導 Claude 避開重複的檔案讀取或 Bash 指令
    - 降低進入**無限修正循環（Endless correction loop）**的風險
- **減輕機械負擔**：處理開發中的「機械性負擔（Mechanical burden）」。
    - 讓模型在大型 codebase 中導航時保持架構上的連貫性，而不只是局部修正。

> **總結**：`TodoWrite` 確保在很長的 context window 中，AI 始終清楚目前做到哪裡，讓複雜任務有序、不重複地推進。
