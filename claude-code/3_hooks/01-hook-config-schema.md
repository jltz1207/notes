---
title: Claude Code — Hook 設定結構（settings.json）
aliases: [hook config schema, matcher, hooks schema]
tags: [claude-code, hooks, settings]
created: 2026-08-07
type: mechanism
status: draft
prerequisites: []
related:
  - "[[00-basic]]"
  - "[[02-exit-code-vs-json-decision-channel]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# Hook 設定結構（`settings.json`）

> [!summary] TL;DR
> - 結構是「event 名稱 → 陣列 → `{matcher, hooks: [...]}`」兩層巢狀，不是扁平的 `{command, match, if}`。
> - `matcher` 限定對哪些 tool 生效（`"Write|Edit"`）；非 tool-bound event 可以省略（`PreCompact` 省略時正常觸發，實測 2.1.285）。
> - hook 本身不佔 LLM context，只有送回 Claude 的 stdout / stderr 才佔 token；執行時間是另一種成本。
> - 扁平寫法會**靜默不觸發、沒有錯誤訊息**（`PreCompact` 實測）；用 `/hooks` 或印出可辨識字串的 command 來確認。

---
## 是什麼

Hook 定義在 `settings.json` 的 `hooks` 區塊，結構是「event 名稱 → 陣列 → `{matcher, hooks:[...]}`」的巢狀格式，不是扁平的 `{command, match, if}` 物件：

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "scripts/check-dangerous-command.sh"
          }
        ]
      }
    ]
  }
}
```

- `matcher`:限定這條規則對哪些工具生效,可用 `|` 表示多個(例如 `"Write|Edit"`)。
- `hooks`:同一個 `matcher` 下可掛多個 command,彼此平行執行、順序不保證(見 [00-basic.md](00-basic.md) <u>Section 3</u>)。
- 每個 hook 物件目前已知的 `type` 值是 `"command"`,對應一個 shell 指令字串。

`hooks/concept.md` 目前記載的是**已知錯誤版本**(扁平的 `if`/`match` 欄位、`$CLAUDE_TOOL_FILE_PATH` 環境變數)——本篇是修正版,兩者衝突時以本篇為準,修正依據見 `claude-code-progress.md`。

> [VERIFY]: `matcher` 留空/省略時的確切行為(對所有工具生效,或該 event 根本沒有這個欄位)。本節結構整理自 `claude-code-progress.md` 的自我審計修正版本,尚未在本 session 對照 `/hooks` 或官方文件重新確認。

---
## 選用判準

這篇談的是「怎麼寫」,不是「該不該用 hook」——後者是 `2_context-and-cost/claude-md/07-enforcement.md` 已覆蓋的決策(hook vs CLAUDE.md vs `permissions.deny`)。本篇的判準僅限同一個 hook 內部:

- 需要精準攔一種工具(例如只擋 `Bash`)→ 寫明確的 `matcher`。
- 需要對「這個時間點無論什麼工具都要跑」(例如 `PreCompact` 存檔)→ 通常不需要 `matcher`,或該欄位在此 event 下語意不適用。

> [VERIFY]: 非 tool-bound events(`SessionStart`/`SessionEnd`/`PreCompact`/`Stop` 等)的 config 物件是否仍要求 `matcher` 欄位存在但填空字串,還是這些 event 下該欄位完全不出現。
>
> **部分實測(2026-09-29,Claude Code 2.1.285)**:`PreCompact` 的 matcher group **完全省略 `matcher`**(`[{"hooks": [{"type": "command", ...}]}]`)時,`/compact` 會正常觸發 hook。其他 non-tool events 未測。

---
## Context 成本

Hook 本身不佔用 LLM context——它是 client 端執行的 shell 指令,不是灌進 prompt 的文字(對照 `2_context-and-cost/claude-md/07-enforcement.md` 的「Client 強制執行 vs Context」二層架構)。真正的成本是:

- Hook 的 stdout/stderr 若被送回 Claude(見 `3_hooks/02-exit-code-vs-json-decision-channel.md`),那段輸出才會真的佔 token。
- Hook 指令本身的執行時間會拖慢對應事件的 round-trip,這是時間成本而非 context 成本,規格未另立欄位,在此一併註記。

---
## 失效模式

**症狀**:照抄舊版 `hooks/concept.md` 的扁平 schema(`{"command": "...", "match": "Write|Edit", "if": "..."}` 直接放進事件陣列),hook 表面上「寫完了」但沒有正確攔截。

**根本原因**:巢狀層級錯誤——真正的 schema 要求 `matcher` 與 `hooks` 是同一層的兩個 key,而 `command`/`type` 要再往下一層放進 `hooks` 陣列裡的物件。

**Debug 路徑**:跑 `/hooks` 檢查目前 session 實際生效的 hook 設定是否如預期只對 `matcher` 指定的工具生效;或建一個會印出可辨識字串的 command,實際觸發一次對應工具呼叫,觀察是否印出。

> [VERIFY]:「寫錯 schema 時具體會靜默不觸發、還是報錯、還是對所有工具都觸發」——這三種可能性未在本 session 實測,僅為根據結構差異的推論。
>
> **部分實測(2026-09-29,Claude Code 2.1.285)**:`PreCompact` 用扁平寫法(`[{"type": "command", "command": ...}]`,少了內層 `hooks`),在 `claude -p --continue "/compact"` 下**靜默不觸發,沒有任何錯誤訊息**。實驗細節見 [00-long-session-best-practices.md](../1_basic/workflows/00-long-session-best-practices.md) <u>Section 2</u>。interactive session 下 `/hooks` 或啟動時會不會顯示警告,未測。

---
## References
- Hooks guide:`/docs/en/hooks-guide`(版本敏感,連結不抄表)
- `/hooks` 指令(session 內即時檢查目前生效的 hook 設定)
- 修正依據:`claude-code-progress.md`(舊版 `hooks/concept.md` 造假紀錄)
