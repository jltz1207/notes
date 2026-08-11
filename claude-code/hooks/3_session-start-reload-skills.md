---
type: mechanism
status: draft
prerequisites: [hooks/1_hook-config-schema]
related: [hooks/4_event-decision-matrix, skills/1_skill-md-frontmatter]
last_reviewed: 2026-08-10
checked_against_version: "code.claude.com/docs/en/hooks (fetched 2026-08-10)"
---

# SessionStart 的 `reloadSkills` 與其他特例輸出欄位

## 是什麼

`SessionStart` 在「能否阻擋」這件事上跟其他 event 不一樣:它**沒有**阻擋/決策控制能力,純粹用來注入 context 或做一次性的 side effect(記錄、清理)。官方文件(`code.claude.com/docs/en/hooks`,2026-08-10 查證)證實 `hooks/0_basic.md` 既有的「SessionStart:能否阻擋=❌,僅注入上下文」判斷是對的。

**輸入端**:除了通用欄位(`session_id`/`cwd`/`permission_mode`/`hook_event_name`/`transcript_path`),`SessionStart` 特有:

- `source`:這次 session 怎麼開始的,值是 `"startup"`/`"resume"`/`"clear"`/`"compact"`/`"fork"` 之一。用 `--continue`/`--resume` 時是 `"resume"`,用 `--fork-session` 時是 `"fork"`。
- `model`:不保證存在;**只有** `SessionStart` 的 hook 能拿到這個欄位。

**輸出端(`hookSpecificOutput`)**——這是本篇要解的 gap-analysis 1.7:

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

**Session resume 時會重跑**:用 `--continue`/`--resume` 恢復舊 session,`SessionStart` hook 會**再跑一次**(`source: "resume"`),`--fork-session` 則是 `source: "fork"`——這讓你可以在恢復時刷新時效性內容(例如重新讀一次目前的 git 狀態),不是只有全新 session 才觸發。

## 選用判準

`reloadSkills: true` 解決的問題很具體:**skill 的 description 索引預設只在 session 啟動時建立一次**(見既有 `claude-md/06-when-to-load.md` 的 eager loading 論述)。如果有其他機制(例如另一個 hook、或外部腳本)在 session 進行中新增/修改了 `SKILL.md` 檔案,Claude 不會自動注意到——除非:

- 重啟 session(成本最高,會打斷當前對話),或
- 觸發一次帶 `reloadSkills: true` 的 `SessionStart`(但 `SessionStart` 本身通常只在開始/恢復時觸發,不是任意時間點都能手動叫用——這意味著 `reloadSkills` 實務上主要在 `resume`/`fork` 這類「session 重新進場」的時間點有意義,而不是「session 進行中臨時刷新」的通用手段)。

> [VERIFY]:是否存在其他方式(例如 `/reload-plugins` 之於 plugin,見 `plugins/1_plugin-anatomy.md`)可以在**不重啟、不 resume** 的情況下單獨觸發 skill 重新索引——官方文件在本篇查證範圍內沒有提到 skill 專屬的等價指令,`reloadSkills` 目前看起來綁定在 `SessionStart` 的生命週期上,未實測確認是否有其他觸發路徑。

## Context 成本

`reloadSkills: true` 本身不直接佔 token——它觸發的是「重新建立 skill description 索引」這個動作,而 skill description 索引本身的 context 成本已經在 `decisions/2_skill-vs-claude-md.md` 與既有 `claude-md/06-when-to-load.md` 討論過(輕量、常駐)。真正的成本增量只有:重新索引後,若新增了 skill,description 清單會變長一點。

## 失效模式

**症狀**:一個外部流程動態產生了新的 `SKILL.md`,但 Claude 在當前對話裡完全不知道這個 skill 存在,即使檔案路徑正確。

**根本原因**:skill 索引是啟動時建立的快照,新增檔案不會自動觸發重新掃描。

**Debug 路徑**:確認是否有任何 `SessionStart` hook 在這次 session 生命週期內以 `reloadSkills: true` 觸發過(多半是 `resume`/`fork` 時);若沒有,唯一可靠的手段是重啟或 resume session,而不是原地等待。

## 我什麼時候會用它,什麼時候不會
> TODO: 填寫後才可將 status 改為 solid

## 我實際跑出來的觀察
> TODO: 填寫後才可將 status 改為 solid

## 未解問題
> TODO: 填寫後才可將 status 改為 solid

## References
- 官方文件:`code.claude.com/docs/en/hooks`(fetched 2026-08-10,`SessionStart` 章節)
- `hooks/1_hook-config-schema.md`、`hooks/4_event-decision-matrix.md`
- `claude-md/06-when-to-load.md`(skill 索引屬於 eager loading 的既有論述)
