---
title: Claude Code — SessionStart hook 的輸入與輸出欄位
aliases: [SessionStart fields, source, watchPaths, reloadSkills]
tags: [claude-code, hooks, session-start]
created: 2026-08-11
related:
  - "[[03a-session-start-reload-skills]]"
  - "[[04-event-decision-matrix]]"
source: https://code.claude.com/docs/en/hooks
---

# SessionStart hook 的輸入與輸出欄位

> [!summary] TL;DR
> - **輸入**（stdin JSON）：通用欄位 `session_id`、`cwd`、`permission_mode`、`hook_event_name`、`transcript_path`，加上專屬的 `source`（`startup` / `resume` / `clear` / `compact` / `fork`）。
> - **輸出**（`hookSpecificOutput`）：`initialUserMessage`、`watchPaths`（觸發 `FileChanged`）、`sessionTitle`、`reloadSkills`、`additionalContext`。
> - `--continue` / `--resume` 恢復 session 時會再跑一次 SessionStart（`source: "resume"`），可以在這時刷新 git 狀態等時效性內容。
> - skill 索引只在 session 啟動時建立；`reloadSkills: true` 實務上只在 resume / fork 這類重新進場的時間點有用，不是 session 進行中隨時刷新的手段。

---
## 整體框架：一進一出

先建立畫面。你的 SessionStart hook 就像一個關卡，資料一進一出：

```text
Claude Code ──(輸入端: 灌一包 JSON)──→ 你的 hook ──(輸出端: 回一包 JSON)──→ Claude Code
             session 怎麼開的等資訊              你想注入的 context 等
```

- **輸入端** = Claude Code 主動告訴你的事（你「讀」）。
- **輸出端** = 你想回給 Claude Code 的事（你「寫」）。

---
## 輸入端：你的 hook 收到哪些資料

### 你的 script 用 `json.load(sys.stdin)` 讀進來後，能拿到兩類欄位。

#### `(1) **通用欄位**`（每種 event 都有，不是 SessionStart 專屬）：

| 欄位 | 意思 |
|---|---|
| `session_id` | 這次對話的唯一編號 |
| `cwd` | 目前的工作目錄（在哪個資料夾） |
| `permission_mode` | 目前的權限模式 |
| `hook_event_name` | 觸發的 event 名稱（這裡會是 `"SessionStart"`） |
| `transcript_path` | 這次對話逐字稿的檔案路徑 |

---
#### `(2) **SessionStart 專屬欄位**`（只有這個 event 才給）：

**`source`——這次 session「怎麼開的」**

這是最有用的一個。它告訴你 session 的**啟動情境**，讓你的 hook 能「看情況做不同的事」：

```text
"startup"  → 全新開一個 session
"resume"   → 用 --continue / --resume 恢復舊 session
"clear"    → 清空後重開
"compact"  → 壓縮 transcript 後
"fork"     → 用 --fork-session 分岔出來
```

---
## **輸出端(`hookSpecificOutput`)**

```json
{
  "hookSpecificOutput": {
    "hookEventName": "SessionStart",
    "initialUserMessage": "字串,加在 Claude context 最前面",
    "watchPaths": ["glob/pattern1", "glob/pattern2"],
    "sessionTitle": "自訂 session 標題",
    "reloadSkills": true,
    "additionalContext": "字串,餵給 Claude"
  }
}
```

- **`initialUserMessage`**:字串,以初始 context 的形式插在最前面。
- **`watchPaths`**:glob pattern 陣列;符合的檔案在磁碟被修改時會觸發 `FileChanged` hook——這是 `SessionStart` 與 `FileChanged` 之間唯一的耦合點。
- **`sessionTitle`**:自訂這次 session 顯示的標題。
- **`reloadSkills`**:布林值,`true` 時強制重新載入 skill 索引(見下方選用判準)。
- **`additionalContext`**:以 system reminder 的形式加進 Claude 的 context。

---

**Session resume 時會重跑 SessionStart的hook**:
- `--continue`/`--resume` 恢復舊 session,`SessionStart` hook 會**再跑一次**(`source: "resume"`)
- `--fork-session` 則是 `source: "fork"`——這讓你可以在恢復時刷新時效性內容(例如重新讀一次目前的 git 狀態),不是只有全新 session 才觸發。

---
## `reloadSkills: true`

`reloadSkills: true` 解決的問題很具體:
- **skill 的 description 索引預設只在 `session 啟動時建立一次`**(見既有 `2_context-and-cost/claude-md/06-when-to-load.md` 的 eager loading 論述)。
- 如果有其他機制(例如另一個 hook、或外部腳本)在 session 進行中新增/修改了 `SKILL.md` 檔案,Claude 不會自動注意到——除非:
    - 重啟 session(成本最高,會打斷當前對話),或
    - 觸發一次帶 `reloadSkills: true` 的 `SessionStart`(但 `SessionStart` 本身通常只在開始/恢復時觸發,不是任意時間點都能手動叫用——這意味著 `reloadSkills` 實務上主要在 `resume`/`fork` 這類「session 重新進場」的時間點有意義,而不是「session 進行中臨時刷新」的通用手段)。

在 SessionStart hook 的 script 裡定義：
```python
output = {
    "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "reloadSkills": True      # ← 就在這裡「定義」
    }
}
print(json.dumps(output))         # ← 印到 stdout，Claude Code 讀到後就重掃 skill
sys.exit(0)
```
> [VERIFY]:是否存在其他方式(例如 `/reload-plugins` 之於 plugin,見 `5_plugins/00-concept.md`)可以在**不重啟、不 resume** 的情況下單獨觸發 skill 重新索引——官方文件在本篇查證範圍內沒有提到 skill 專屬的等價指令,`reloadSkills` 目前看起來綁定在 `SessionStart` 的生命週期上,未實測確認是否有其他觸發路徑。

---
## Context 成本

`reloadSkills: true` 本身不直接佔 token——它觸發的是「重新建立 skill description 索引」這個動作,而 skill description 索引本身的 context 成本已經在 `decisions/02-skill-vs-claude-md.md` 與既有 `2_context-and-cost/claude-md/06-when-to-load.md` 討論過(輕量、常駐)。真正的成本增量只有:重新索引後,若新增了 skill,description 清單會變長一點。

---
## 失效模式

**症狀**:一個外部流程動態產生了新的 `SKILL.md`,但 Claude 在當前對話裡完全不知道這個 skill 存在,即使檔案路徑正確。

**根本原因**:skill 索引是啟動時建立的快照,新增檔案不會自動觸發重新掃描。

**Debug 路徑**:確認是否有任何 `SessionStart` hook 在這次 session 生命週期內以 `reloadSkills: true` 觸發過(多半是 `resume`/`fork` 時);若沒有,唯一可靠的手段是重啟或 resume session,而不是原地等待。

---
## References
- 官方文件:`code.claude.com/docs/en/hooks`(fetched 2026-08-10,`SessionStart` 章節)
- `3_hooks/01-hook-config-schema.md`、`3_hooks/04-event-decision-matrix.md`
- `2_context-and-cost/claude-md/06-when-to-load.md`(skill 索引屬於 eager loading 的既有論述)
