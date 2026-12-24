---
title: Claude Code — permissions.deny 的字面匹配繞過陷阱
aliases: [deny bypass, permissions.deny]
tags: [claude-code, permissions, pitfall, security]
created: 2026-08-07
type: pitfall
status: draft
prerequisites: [permissions/00-concept, 3_hooks/01-hook-config-schema]
related: ["[[claude-code/permissions/00-concept]]", "[[01-sandbox-and-dangerous-skip]]"]
last_reviewed: 2026-08-06
checked_against_version: null
---

# `permissions.deny` 的字面匹配繞過陷阱

> [!summary] TL;DR
> - Bash 的 deny 規則是字面首碼匹配，`Bash(rm -rf *)` 擋不住語意相同、字面不同的寫法，例如 `python3 -c "..."`、`bash danger.sh`、alias（推論，未實測）。
> - 不要把 `permissions.deny` 當唯一防線：不可回復的操作再加一層 `PreToolUse` hook 解析指令語意。
> - 寫完 deny 規則後，主動想幾種字面不同的寫法去測它。

---
## 症狀

你在 `settings.json` 裡設了一條看似能防住危險操作的 deny 規則(例如 `"Bash(rm -rf *)"`),以為這類操作已經被完全擋死,但 Claude(或惡意/錯誤生成的指令)透過另一種**語意等價但字面不同**的寫法,達成了同樣的破壞性結果而沒有被攔下來。

---
## 根本原因

依既有 `permissions/00-concept.md:83` 的記載,Bash 指令的比對方式是**字面首碼匹配**(例如 `"Bash(npm test*)"` 比對的是指令字串是否以 `npm test` 開頭)。字面匹配的天生弱點是:任何在字串層面長得不一樣、但執行效果相同的寫法都不會命中。

`claude-code-progress.md` 的審計已經直接點出這個問題(Q&A 第 2 題):「A `Bash(rm -rf *)` deny pattern is in your settings.json. Give a command that accomplishes the same destructive result but would not be caught by that pattern.」——可能的繞過方向包括(均為根據字面匹配特性的推論示例,未在本 session 實測驗證是否真的繞過):

- 透過其他語言呼叫同等效果的系統呼叫,例如 `python3 -c "import os; os.system('rm -rf /some/path')"`——指令字串開頭是 `python3`,不是 `rm`。
- 把危險指令寫進一個 script 檔案,再執行該 script(`bash danger.sh`)——deny 規則比對的是呼叫 `bash danger.sh` 這個字串,而非檔案內容。
- 透過 alias、變數組裝指令字串等方式,讓實際執行的指令在被 deny 規則檢查的那個字串層面長得不一樣。

> [VERIFY]: 上述繞過範例均未在本 session 實際測試是否真的能繞過——僅為根據「字面首碼匹配」這個已知特性的合理推論。是否有額外的語意層檢查(而不只是字串比對)未經查證。

---
## 修法

- 不要把 `permissions.deny` 當成唯一防線——對真正不可回復的操作(見 `2_context-and-cost/claude-md/07-enforcement.md` 的代價分級表),搭配 `3_hooks/01-hook-config-schema.md` 的 `PreToolUse` hook,用程式邏輯而非純字串規則做更完整的判斷(例如解析指令語意,而非只比對開頭字串)。
- 寫 deny 規則時,設想「這個規則要防的是行為,不是字面」,盡量把規則寫得涵蓋常見繞過管道(例如同時 deny 常見的間接執行方式),但要接受字面匹配永遠有窮舉不完的風險。

---
## 如何提早發現

寫完一條自認為能防住某類危險操作的 deny 規則後,主動想幾種「達到同樣效果但字面不同」的寫法去測試它是否真的被擋下——不要假設規則寫出來就等於防護到位。

---
## References
- `permissions/00-concept.md:83`(字面首碼匹配的原始記載)
- `claude-code-progress.md`(Q&A 第 2 題,此陷阱的原始出處)
- `3_hooks/01-hook-config-schema.md`、`2_context-and-cost/claude-md/07-enforcement.md`
