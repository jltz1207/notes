---
title: Claude Code — /subtask、/fork、/background 三種委派模式
aliases: [subtask vs fork vs background]
tags: [claude-code, subagents, fork, background-session]
created: 2026-08-07
type: mechanism
status: draft
prerequisites: [subagents/00-context-isolation]
related:
  - "[[04-subagent-vs-solo]]"
  - "[[01-branch-vs-fork-vs-subtask]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# Foreground vs Background：三種委派指令的執行模式

> [!summary] TL;DR
> - `/subtask`：交給 subagent，結果回報到目前對話；探索過程不進主 context。
> - `/fork`：把整個對話複製成獨立的背景 session，**繼承**完整脈絡；新 session 一開始的 context 就是原對話的份量。
> - `/background`：把目前整個 session 分離成背景 agent，釋放終端機，用 `claude agents` 監控。
> - 想要乾淨隔離的探索時別用 `/fork`，它是「帶著記憶」的分支。

---
## 是什麼

Vault 既有的 `0_summary/slash-cmd.md` 已經列出三個委派相關指令,本篇把它們放進一個「執行模式」的框架裡比較,而非重複解釋各指令語法:

- **`/subtask`**——把一個側支任務交給 subagent,結果**匯報回目前這個對話**。適合「想要摘要結果、不想把探索過程灌進 context」的情況(`0_summary/slash-cmd.md`)。
- **`/fork [prompt]`**——把整個對話**複製**成一個獨立的背景 session,你自己則繼續留在原本的對話工作。是目前已知**唯一會繼承 parent conversation 與 system prompt** 的委派模式(見 `2_context-and-cost/claude-md/05-auto-memory.md:183`),與 `subagents/00-context-isolation.md` 講的零記憶原則相反。
- **`/background [prompt]`**——把**整個目前的 session**都分離出去變成背景 agent,釋放終端機,用 `claude agents` 監控。適合「長任務,想直接放著不管」的情況。

---
## 選用判準

- 需要結果**回到當前對話**、且不想讓探索細節污染這裡的 context → `/subtask`。
- 需要**同時**嘗試兩個方向、且新方向需要用到目前對話已經建立的完整脈絡 → `/fork`(唯一能繼承脈絡的選項)。
- 任務跟目前對話已經沒什麼關係、純粹想丟著讓它自己跑完 → `/background`。

> [VERIFY]: `/subtask` 是否為阻塞式(你必須等它跑完才能繼續打字)、還是可以在它執行期間繼續跟主對話互動——`0_summary/slash-cmd.md` 的描述沒有明確講這點,本 session 未實測。這直接影響它跟 `/fork`/`/background` 在「是否讓你能繼續做別的事」這個維度上的實際差異。

---
## Context 成本

- `/subtask` 產生的 subagent 探索過程不進主對話 context,只有最終摘要回來——延續 `subagents/00-context-isolation.md` 的核心機制。
- `/fork` 因為複製了整個對話與 system prompt,新 session 一開始的 context 用量等同於原對話的完整份量,不是從零開始——這跟 `/subtask`/一般 subagent 的零繼承是相反的成本結構。
- `/background` 分離的是「目前這個 session 本身」,不是新開一個子任務,對主對話這邊來說是把整個工作階段轉移出去,原終端機不再持續佔用。

---
## 失效模式

**症狀**:用 `/fork` 想要一個「乾淨的、不受目前對話干擾」的新方向,結果新 session 還是把舊對話裡的假設帶了進來。

**根本原因**:誤把 `/fork` 當成一般的零記憶 subagent 使用——它的定位剛好相反,是「帶著記憶」的分支,不是「乾淨隔離」的委派。需要乾淨隔離時該用 `/subtask` 或一般 Task 委派,不是 `/fork`。

**Debug 路徑**:委派前先問自己「我要的是延續現有脈絡的另一條路,還是完全獨立、不受目前對話污染的探索?」——前者才是 `/fork` 的正確使用情境。

---
## References
- `0_summary/slash-cmd.md`(三個指令的原始描述與範例)
- `2_context-and-cost/claude-md/05-auto-memory.md:183`(fork 繼承 parent conversation 的例外記載)
- `subagents/00-context-isolation.md`
