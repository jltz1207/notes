# Long-Session Best Practices (長會話最佳實踐)

## 1. Branch Isolation (分支隔離)

- **Branch**：要求 Claude 始終在獨立的 Feature Branch 中工作
- **Checkpoint Commits**：執行大型任務前進行commit
  - 如果 AI 的修改方向錯誤，開發者可以輕易還原到先前的穩定狀態
- **Worktrees**:`git worktree` 讓同一個 repo 同時 checkout 多個分支到不同資料夾,共用同一份 `.git` 物件庫,可以平行處理多條開發線而不用 stash(修正說明:此處原本誤將 worktree 描述為「每次 commit 儲存 Claude 改了什麼」,與 commit 本身的行為混為一談;正確定義見 `2_context-and-cost/claude-md/02-scopes-and-locations.md`,修正記錄見 `pitfalls/2_worktree-definition-corrected.md`)

---

## 2. Precompact

在壓縮算法將舊對話轉換為簡短摘要之前，系統會先觸發 **PreCompact 事件**。

可以透過修改 settings.json 中的 hooks 區塊來啟用此功能：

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

- 結構是兩層：`PreCompact` 陣列的每一項是一個 matcher group，真正的 command 放在它的 `hooks` 陣列裡（見 [3_hooks/1_hook-config-schema.md](../3_hooks/1_hook-config-schema.md)）。
- stdin 收到的是 JSON（不是對話全文）。實測欄位：`session_id`、`transcript_path`、`cwd`、`prompt_id`、`hook_event_name: "PreCompact"`、`trigger: "manual"`（`/compact` 觸發）、`custom_instructions: null`。要備份對話本身，應複製 `transcript_path` 指向的檔案。

> 查證日期：2026-09-29；Claude Code 2.1.285。**實測**：在 throwaway repo 用 `claude -p "..."` 再 `claude -p --continue "/compact"`：
> - 上面的兩層寫法 → hook 觸發，寫出 JSON。
> - 舊版筆記的扁平寫法（`"PreCompact": [{"type": "command", "command": ...}]`）→ **沒有觸發，也沒有任何錯誤訊息**。

> [!warning] 不要在 hook 裡 `git add . && git commit`
> 舊版範例在每次 compaction 前自動 `git add .` 再 commit。compaction 可能在任務做到一半時自動發生，這會把半成品、甚至未加進 `.gitignore` 的敏感檔一起 commit。要 checkpoint 就手動 commit，或只備份 transcript。

---

## 3. TodoWrite (Tools)

在 Claude Code 的架構中，**`TodoWrite`** 是一個關鍵的內建工具，專門用於管理開發過程中的「短期記憶」與任務執行狀態。以下根據來源資料，深入解析您提到的三個重點：

### 3.1 進度追蹤 (Progress Tracking)

- **工具本質**：`TodoWrite` 是一個**無需使用者授權 (None permission surface)** 即可執行的內建工具，其主要副作用是**更新系統的內部狀態 (Updates internal state)**。
- **會話級別**：它建立的是「會話層級 (Session-level)」的待辦事項清單。這意味著它會隨著目前的對話進度動態更新，記錄下 Claude 在當前任務中已經執行過的步驟。

### 3.2 維持任務聚焦 (Task Focus)

- **多步驟導航**：這項工具最常見的用途是**追蹤多步驟工作 (Track multi-step work)**。對於涉及多個檔案修改或複雜邏輯重構的任務，Claude 會利用 Todo 列表來確保開發方向不偏離原定計畫。
- **計畫模式的配套**：在**計畫模式 (Plan Mode)** 下，`TodoWrite` 是少數被允許使用的工具之一。Claude 會在正式動手修改程式碼前，先利用此工具擬定一份詳細的執行藍圖。
- **壓縮後的延續性**：當對話過長觸發「內容壓縮 (Compaction)」時，**`PostCompact` 鉤子**的一個典型用途就是**重新整理待辦事項狀態 (Refresh todo state)**。這能確保即使舊的工具執行紀錄被捨棄，Claude 依然清楚接下來該做什麼。

### 3.3 避免遺失脈絡 (Context Management)

- **與 `MEMORY.md` 的區別**：
  - **`MEMORY.md`**：用於存放**跨會話持續 (Persist across sessions)** 的資訊，例如開發者的偏好或專案的特殊技術債。
  - **Todo 列表**：專注於**當前對話 (Current conversation)** 的即時細節。
- **防止無限循環**：透過明確標註「已完成」與「待處理」的子任務，`TodoWrite` 能有效引導 Claude 避開重複的檔案讀取或 Bash 指令執行，從而降低進入**無限修正循環 (Endless correction loop)** 的風險。
- **減輕機械負擔**：這項機制能處理開發中的「機械性負擔（Mechanical burden）」，讓模型在導航大型 codebase 時，始終保持架構上的連貫性，而非僅僅是局部修正。

**總結來說**：`TodoWrite` 是 Claude Code 的「戰術導航儀」。它確保在很長的上下文視窗中，AI 始終能精確掌握目前的進度座標，讓複雜的開發任務能以有序、不重複的方式推進。
