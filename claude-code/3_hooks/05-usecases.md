---
title: Claude Code — Hook 的 10 個常見用途
aliases: [hook use cases, hook 用途]
tags: [claude-code, hooks]
created: 2026-08-11
related:
  - "[[00-basic]]"
  - "[[04-event-decision-matrix]]"
---

# Hook 的 10 個常見用途

> [!summary] TL;DR
> - `PostToolUse`：自動格式化、自動 lint 回饋、操作稽核日誌。
> - `PreToolUse`：敏感檔案守門、危險 Bash 指令攔截、用 `updatedInput` 遮蔽敏感資訊或改寫指令。
> - `SessionStart`：開場注入專案狀態、用 `CLAUDE_ENV_FILE` 持久化環境變數。
> - `Stop`：測試沒過不准停（要設逃生條件，避免無限迴圈）。
> - `Notification` / `Stop`：桌面或手機通知。

---
## 1. 自動格式化（PostToolUse）

最經典的。Claude 每次 `Write`/`Edit` 完,自動跑 formatter(`ruff format`、`prettier`、`gofmt`),讓程式碼風格永遠一致——不用你在 CLAUDE.md 一直叮嚀「請遵守格式」,也不用事後手動整理。

---
## 2. 敏感檔案守門（PreToolUse）

擋掉危險操作。在工具真的執行**之前**檢查 `tool_input`,如果 Claude 想讀 `.env`、動 production 設定、或跑 `rm -rf`,直接 exit 2 擋下並把理由回饋給它。這是安全類 hook 的頭號用途,官方教學的招牌範例就是「阻止 Claude 讀 .env」。

---
## 3. 自動 lint 回饋（PostToolUse）

改完檔案跑 linter,把「哪幾行沒過」透過 stderr(exit 2)或 `additionalContext` 講給 Claude 聽,讓它**自己**去修。等於給 Claude 裝了即時的錯誤偵測回路,不用你人工當 code reviewer。

---
## 4. Session 開場注入專案狀態（SessionStart）

你已經很熟這個。每次開工自動把 git 分支、未提交檔案、進行中的 issue、上次 progress 摘要用 `additionalContext` 塞給 Claude,讓它一開口就進入狀況。對你 AsistAi 那種「分好幾天反覆 resume」的開發特別有用。

---
## 5. 「測試沒過不准停」（Stop）

Claude 想結束對話時觸發。跑一次測試,沒過就 exit 2 擋掉「停止」這個動作,強迫它繼續修到綠燈。這就是社群常講的「don't stop until tests pass」。

> [!warning] 小心無限迴圈
> 一定要設好「幾次後放行」的逃生條件。

---
## 6. 危險 Bash 指令攔截（PreToolUse）

專門 match `Bash` 工具,用正則掃 command 字串,命中破壞性樣式(`rm -rf /`、`git push --force`、`DROP TABLE`)就擋。跟第 2 點類似但聚焦在指令而非檔案,是保護 shell 操作的核心防線。

---
## 7. 桌面/手機通知（Notification 或 Stop）

Claude 需要你輸入、或跑完一個長任務時,發個系統通知(macOS 的 `osascript`、或推到手機)。你就不用一直盯著螢幕等它,可以去做別的事,它需要你了才叫你。

---
## 8. 操作稽核日誌（PostToolUse,match `.*`）

把每一次工具呼叫(什麼工具、什麼參數、幾點)寫進一個 log 檔。這是**無回話**的純 side effect——Claude 不知道,但你事後有完整軌跡可回溯「它到底做了什麼」。對信任與除錯都重要,尤其你在跑比較自動化的 agent 流程時。

---
## 9. 敏感資訊遮蔽 / 指令改寫（PreToolUse 的 updatedInput）

進階但很強:在工具執行前**改寫**它的參數。例如把 Claude 指令裡不小心帶到的 API key、密碼在真正執行前抽換成佔位符。這用到你查證過的 `updatedInput` 欄位——不是擋掉,而是「悄悄修正後放行」。

---
## 10. 環境變數 / 狀態持久化（SessionStart 搭配 `CLAUDE_ENV_FILE`）

在 session 開場把需要的環境變數寫進 `CLAUDE_ENV_FILE`,讓它們**持續存在於之後每一次 Bash 呼叫**。適合設定專案專屬的 `NODE_ENV`、路徑、API endpoint 等,不用每次手動 export。
