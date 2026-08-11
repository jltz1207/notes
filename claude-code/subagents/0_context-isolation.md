---
type: mechanism
status: draft
prerequisites: []
related: [subagents/1_custom-agent-frontmatter]
last_reviewed: 2026-08-06
checked_against_version: null
---

# Subagent 的 Context 隔離:零繼承對話記憶

## 是什麼

透過 Task 工具(或 `/subtask`)啟動的 subagent,**不會繼承目前對話的任何內容**。它的起點只有:

1. 你在呼叫當下給它的 prompt 文字。
2. 它自己的 system prompt / 角色定義與工具權限(若是自訂 subagent,見 `subagents/1_custom-agent-frontmatter.md`)。

主對話裡讀過的檔案、討論過的架構決策、之前 turn 建立的共識——subagent 一概不知道,除非你在 prompt 裡重新交代,或給它路徑讓它自己去讀。

**例外**:`/fork` 產生的 session 會繼承 parent conversation 與 system prompt,是目前已知唯一不遵守這條零繼承規則的委派方式。

## 選用判準

這篇本身不是「該不該用 subagent」的判準(那是 `decisions/4_subagent-vs-solo.md` 要回答的),而是「一旦決定要用,prompt 該怎麼寫」的前提事實:

- 任務需要主對話已建立的上下文(例如「延續我們剛才討論的那個方案」)→ 必須手動把相關內容摘要進 prompt,或明確給檔案路徑讓 subagent 自己讀,不能假設它「知道」。
- 任務本質上是自包含的(給定路徑/給定規格就能獨立完成)→ 零記憶不是問題,隔離帶來的乾淨環境反而是優點——不會被主對話裡無關的上下文汙染判斷。

## Context 成本

- Subagent 的探索過程(讀檔、跑指令)**不會**灌進主對話的 context——只有它最後回報的結果會回到主對話。這是委派本身節省主對話 context 的核心機制。
- 但 subagent 要重新讀一遍它需要的檔案(因為它不繼承主對話已讀過的內容),等於同一批檔案在 token 成本上多花了一次,只是這次花在 subagent 自己的 context 裡,不進主對話——對這次對話的 context 預算是省的,但不代表整體 token 花費是零。

## 失效模式

**症狀**:Subagent 回報的結果跟你以為它該知道的前提脫節,或它反問一個「我們剛才不是討論過了嗎」類型的問題。

**根本原因**:呼叫時的 prompt 沒有把必要上下文帶進去,誤以為委派等同於「叫一個知道現況的助手」。

**Debug 路徑**:刻意 spawn 一個 subagent、故意不給它任何背景,只問一件只在主對話裡討論過的事,觀察它是否答不出來或編造答案——這是驗證「零繼承」最直接的方法。

## 我什麼時候會用它,什麼時候不會
> TODO: 填寫後才可將 status 改為 solid

## 我實際跑出來的觀察
> TODO: 填寫後才可將 status 改為 solid

## 未解問題
> TODO: 填寫後才可將 status 改為 solid

## References
- Subagents / Task tool 官方文件(URL 待查證,見下方 VERIFY)
- 對照:`claude-md/05-auto-memory.md`(Subagents 小節,提到 fork 繼承 parent conversation 的例外,以及 subagent 可透過 `memory` 欄位擁有獨立 auto memory)

> [VERIFY]: References 裡的官方文件確切 URL 本 session 未查證,不可捏造連結,補上前請先核對。
