---
title: Claude Code — SessionStart hook 能做什麼
aliases: [SessionStart, reloadSkills, additionalContext]
tags: [claude-code, hooks, session-start]
created: 2026-08-11
type: mechanism
status: draft
prerequisites: [3_hooks/01-hook-config-schema]
related:
  - "[[04-event-decision-matrix]]"
  - "[[01-skill-md-frontmatter]]"
  - "[[03b-session-start-columns]]"
last_reviewed: 2026-08-10
checked_against_version: "code.claude.com/docs/en/hooks (fetched 2026-08-10)"
---

# SessionStart 的 `reloadSkills` 與其他特例輸出欄位

> [!summary] TL;DR
> - `SessionStart` 沒有阻擋能力：觸發時還沒有任何「待決定的動作」，沒東西可擋。
> - 它的兩種用途：
>     - 印 JSON 的 `additionalContext` 注入 context，例如目前分支、未提交檔案、進行中的 issue。
>     - 做一次性的 side effect，例如記 log、清理暫存檔；這種不回任何 JSON。

---
## 1. `SessionStart`沒有**阻擋/決策控制能力**

### SessionStart沒有東西可以擋，因為它發生的時機根本沒有「待決定的動作」。
```text
SessionStart 觸發
      ↓
（此刻沒有任何「待決定的動作」存在）
      ↓
你的 hook 就算喊「擋！」——要擋什麼？沒東西可擋。
```

---
### 對比「能阻擋」的 event
```text
PreToolUse   → 工具「還沒跑」    → 擋得住（不讓它跑）
Stop         → Claude「想結束」  → 擋得住（不准停，繼續講）
UserPromptSubmit → 提示「還沒處理」→ 擋得住（丟掉這個提示）
```

---
## 2. 用來注入 context 
- 有回話（print json 給 Claude 看）

「注入 context」= 在對話正式開始前，主動把一些背景資訊塞進 Claude 的腦袋，讓它一開口就已經知道這些事，不用你手動打字告訴它。
最經典的例子就是官方那支 git 狀態注入：
- 注入的資料只是「餵給 Claude 看」，不改變任何流程、不擋任何動作
```python
# session-context.py — session 一開始就跑
output = {
    "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": "目前分支: feat/auth\n未提交檔案: auth.py, login.py\n進行中的 issue: #4211"
    }
}
print(json.dumps(output))
```
效果：你一打開 Claude Code，它已經知道你在哪個分支、有哪些沒存的檔案、在做哪個 issue——你完全沒開口，這些資訊就已經在它的 context 裡了。

---

其他你可以做的例子
- 讓 SessionStart 自動注入「上次的 progress.md 摘要」或「目前 RAG pipeline 改到哪」，這樣每次開工 Claude 都無縫接軌，不用你每次重講一遍脈絡。

---
## 3. 做一次性的 side effect(記錄、清理)

「side effect」（副作用）在這裡指**「跟回話給 Claude 無關、但你想順手做的動作」**。
- SessionStart 是個方便的觸發點，因為它保證「每次 session 一開始就會跑一次」。筆記舉了兩個：

- **記錄（logging）**：把「這個 session 幾點開的、在哪個專案、怎麼開的（startup/resume）」寫進一個 log 檔，方便你日後回顧。
- **清理（cleanup）**：刪掉上次遺留的暫存檔、重置某個狀態、清空一個 scratchpad。

```python
# 開場順手記一筆 log，跟 Claude 完全無關 (無回話，不print json)
import datetime, json, sys
payload = json.load(sys.stdin)
with open("session.log", "a") as f:
    f.write(f"{datetime.datetime.now()} session 開始, source={payload.get('source')}\n")
sys.exit(0)   # 什麼都不回，做完就走
```

這支 hook **不注入任何 context、也不回 JSON**——它純粹是「趁 session 開場，順手做件雜事」。這就是 side effect。

