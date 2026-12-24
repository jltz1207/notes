---
title: Claude Code — Hook Exit Code × JSON 語意矩陣（逐 Event 版）
aliases: [hook decision matrix, exit code per event]
tags: [claude-code, hooks]
created: 2026-08-10
type: mechanism
status: draft
prerequisites: [3_hooks/01-hook-config-schema, 3_hooks/02-exit-code-vs-json-decision-channel]
related:
  - "[[02-exit-code-vs-json-decision-channel]]"
  - "[[03a-session-start-reload-skills]]"
last_reviewed: 2026-08-10
checked_against_version: "code.claude.com/docs/en/hooks (fetched 2026-08-10)"
---

# Exit Code × JSON 語意矩陣（逐 Event 版）

> [!summary] TL;DR
> - **Exit 0**：stdout 被解析（只有 `UserPromptSubmit`、`UserPromptExpansion`、`SessionStart` 會把 stdout 當 context 加給 Claude），stderr 只進 debug log。
> - **Exit 2**：stdout（含 JSON）被完全忽略，stderr 回饋給 Claude；效果依 event 而定，`PostToolUse` 這類事後 event 擋不了已經發生的動作。
> - **Exit 1 等其他非 0**：不阻擋，stderr 第一行以 `hook error` 顯示在 transcript。
> - `WorktreeCreate` 是唯一例外：任何非零 exit code 都會讓建立失敗。
> - 每個 event 的決策欄位不同：`PreToolUse` 用 `permissionDecision`，`PostToolUse` / `Stop` 用頂層 `decision: "block"`；不要套錯 schema。

---
## 是什麼

`3_hooks/02-exit-code-vs-json-decision-channel.md` 已經解釋了 exit code(0/2/其他)與 JSON stdout 兩條通道各自的基本語意,但沒有把「同一個 exit code,在不同 event 下實際效果不同」攤開成表——這正是 gap-analysis 1.6 要的矩陣。本篇對照官方文件(`code.claude.com/docs/en/hooks`,2026-08-10 查證)整理如下,並用它解決兩篇 P0 筆記留下的 [VERIFY] 標記。

**Exit code 0**:stdout 被解析(僅 `UserPromptSubmit`/`UserPromptExpansion`/`SessionStart` 會把 stdout 內容當作 context 加給 Claude);stderr 只進 debug log,Claude 完全看不到。

**Exit code 2**:stdout 被完全忽略(包含裡面任何 JSON);stderr 回饋給 Claude 當作錯誤訊息,但「回饋」的具體效果依 event 而定——見下表。

**Exit code 1(或除 2 以外的其他非 0)**:stdout 被忽略;stderr 的**第一行**會以「`<hook 名稱> hook error`」的形式顯示在 transcript 上,前綴是 `Failed with non-blocking status code:`;不阻擋動作。

> **修正舊筆記**:`3_hooks/02-exit-code-vs-json-decision-channel.md:22` 原本標記為 [VERIFY] 的說法(「exit 1 的 stderr 主要顯示給使用者,並非必然進 Claude context」)略有出入——官方文件明確說 stderr 第一行**會**顯示在 transcript,只是不具備 exit 2 那種「阻擋 + 當作理由回饋」的效果。這點本篇視為已查證,但因分工原則(P2 不回頭改 P0 檔案),`exit-code-vs-json-decision-channel.md` 本身的文字尚未同步更新,兩篇對照時以本篇引用的官方文件為準。

**逐 Event 的 Exit 2 效果矩陣**:

| Event | 可阻擋? | Exit 2 的效果 |
|---|---|---|
| `PreToolUse` | 是 | 阻擋這次工具調用 |
| `PermissionRequest` | 是 | 拒絕該權限請求 |
| `UserPromptSubmit` | 是 | 阻擋提示詞處理,並清除該提示 |
| `UserPromptExpansion` | 是 | 阻擋展開 |
| `Stop` | 是 | 阻止 Claude 停止,對話繼續 |
| `SubagentStop` | 是 | 阻止子代理停止 |
| `PostToolUse` | 否 | stderr 顯示給 Claude,但工具已經執行完畢 |
| `PostToolUseFailure` | 否 | stderr 顯示給 Claude,但工具已經失敗過了 |
| `PostToolBatch` | 是 | 中止 agentic loop,發生在下一次模型呼叫之前 |
| `WorktreeCreate` | 是(特例) | **任何非零 exit code**(不只 2)都會讓 worktree 建立失敗 |

`WorktreeCreate` 是唯一「非 2 也算阻擋」的例外,寫這個 hook 時不能沿用「只有 2 才擋」的預設心智模型。

---
## JSON Stdout 通用欄位(所有 event 共用)

```json
{
  "continue": false,
  "stopReason": "...",
  "suppressOutput": false,
  "systemMessage": "...",
  "terminalSequence": "...",
  "additionalContext": "..."
}
```

- `continue`(boolean,預設 true)、`stopReason`(continue=false 時顯示給使用者)
- `suppressOutput`(boolean,預設 false):把 hook 的 stdout 從 transcript 隱藏
- `systemMessage`:顯示給使用者的警告訊息
- `terminalSequence`:OSC escape sequence,用於終端通知
- `additionalContext`:頂層也有這個欄位,但多數 event 實際上是透過 `hookSpecificOutput.additionalContext` 傳遞,語意上兩者不是同一件事,寫的時候要看清楚是哪個層級

---
## 各 Event 專屬的 `hookSpecificOutput` 決策欄位

| Event | 決策欄位 |
|---|---|
| `PreToolUse` | `permissionDecision: allow\|deny\|ask\|defer`、`permissionDecisionReason`、`updatedInput`、`additionalContext` |
| `PostToolUse` | 頂層 `decision: "block"` + `reason`;`hookSpecificOutput.updatedToolOutput`、`additionalContext` |
| `PostToolUseFailure` | 同 `PostToolUse` 結構 |
| `PermissionRequest` | `hookSpecificOutput.decision.behavior: allow\|deny`、`updatedInput`、`ruleAdditions` |
| `PermissionDenied` | `hookSpecificOutput.retry: true`(告訴模型可以重試被拒的工具呼叫;此 event 的 exit code 被忽略) |
| `UserPromptSubmit` / `UserPromptExpansion` | 頂層 `decision: "block"` + `reason`;`hookSpecificOutput.additionalContext` |
| `Stop` / `SubagentStop` | 頂層 `decision: "block"` + `reason`;`hookSpecificOutput.additionalContext`(非阻擋時的補充回饋) |
| `PostToolBatch` | 同 `Stop` 結構 |
| `ConfigChange` / `PreCompact` | 頂層 `decision: "block"` + `reason`(無 `hookSpecificOutput` 專屬欄位) |
| `Elicitation` / `ElicitationResult` | `hookSpecificOutput.action: accept\|decline\|cancel`、`content` |
| `MessageDisplay` | `hookSpecificOutput.displayContent`(只改螢幕顯示,不改 transcript 或 Claude 端內容) |
| `WorktreeCreate` | `hookSpecificOutput.worktreePath` |
| `SessionStart` | 見 `3_hooks/03a-session-start-reload-skills.md`(`initialUserMessage`/`watchPaths`/`sessionTitle`/`reloadSkills`) |

`hookSpecificOutput.hookEventName` 是使用 `hookSpecificOutput` 時的必要欄位,值等於觸發這次 hook 的 event 名稱(例如 `"PreToolUse"`)。

---
## 選用判準

延續 `3_hooks/02-exit-code-vs-json-decision-channel.md` 的判準(二元用 exit code、三態或需要理由用 JSON),本篇補上的判準是:**同一個 event,決策欄位是固定的**,不能把 `PreToolUse` 的 `permissionDecision` 語法套用到 `PostToolUse`——後者用的是頂層 `decision: "block"`,不是 `permissionDecision`。寫 hook 前先查上表對應的 event 用哪組欄位,不要假設所有 event 共用同一套決策 schema。

---
## Context 成本

- Exit code 與頂層 `continue`/`suppressOutput` 等控制欄位不佔 token。
- `additionalContext`、`systemMessage`、`stopReason`、`reason`、exit 2 的 stderr、exit 1 顯示在 transcript 的第一行 stderr——這些字串內容都會進入 Claude 或使用者看到的畫面,字數即成本,與既有 `3_hooks/02-exit-code-vs-json-decision-channel.md` 的成本論述一致。

---
## 失效模式

**症狀**:在 `PostToolUse` hook 裡輸出 `hookSpecificOutput.permissionDecision`,期待它能像 `PreToolUse` 一樣擋下動作,結果毫無效果。

**根本原因**:`permissionDecision` 只在 `PreToolUse` 的 schema 裡有意義;`PostToolUse` 這個時間點工具已經執行完畢,沒有「准不准」可言,它的決策欄位是「要不要 block 讓 Claude 看到這是個問題」(`decision: "block"` + `reason`),語意完全不同。

**Debug 路徑**:對照上面「各 Event 專屬的 `hookSpecificOutput` 決策欄位」表,確認你寫的欄位名稱與值域是否對應正確的 event;用 `/hooks` 或官方文件列出的 debug log(`claude --debug`)檢查 hook 實際被記錄的 exit code 與輸出。

---
## References
- 官方文件:`code.claude.com/docs/en/hooks`(fetched 2026-08-10,完整 exit code / JSON schema 表格出處)
- `3_hooks/01-hook-config-schema.md`、`3_hooks/02-exit-code-vs-json-decision-channel.md`(P0 既有筆記,部分 [VERIFY] 已被本篇的官方文件查證結果解決,但 P0 檔案本身未回頭修改)
