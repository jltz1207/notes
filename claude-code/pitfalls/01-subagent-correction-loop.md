---
title: Claude Code — Subagent 委派中的三種常見失效模式
aliases: [correction loop, phantom file path, shared module breakage]
tags: [claude-code, subagents, pitfall]
created: 2026-08-07
type: pitfall
status: draft
prerequisites: [subagents/00-context-isolation]
related:
  - "[[04-subagent-vs-solo]]"
  - "[[00-context-isolation]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# Subagent 委派中的三種常見失效模式

> [!summary] TL;DR
> - **Endless correction loop**：每輪糾正都遺失前幾輪的歷史；同一類錯誤糾正兩次還沒好就停損，自己接手或重寫 prompt。
> - **Phantom file path**：subagent 憑推測拼路徑；委派時給真實路徑，或讓它先用 `Glob` / `Grep` 確認。
> - **Shared module breakage**：只交代「做什麼」沒交代「誰還在用」；要求它先列出所有 call site 再動手。

---
## 症狀

**1. Endless correction loop(無限修正迴圈)**:你糾正 subagent 的輸出,它改了,但改錯了別的地方;你再糾正,它又改對了這個、改壞了另一個——始終收斂不到你要的結果。

**2. Phantom file path(幻覺路徑)**:Subagent 的回報裡引用或試圖寫入一個實際不存在的檔案路徑,像是它「以為」專案有這個檔案。

**3. Shared module breakage(共用模組破壞)**:Subagent 為了完成自己被交付的子任務,改動了一個其實被其他地方依賴的共用模組,而它自己看不到那些依賴方。

---
## 根本原因

三者都跟 `subagents/00-context-isolation.md` 講的零記憶特性有關,但機制略有不同:

- Correction loop 的根本原因通常是**每一輪糾正都遺失了前幾輪的糾正歷史**——如果你是每次都重新下一個獨立指令而非在同一個 subagent 對話裡延續,它對「你已經講過哪些不要」完全沒有記憶,於是在你沒盯住的維度上又犯一次錯。
- Phantom file path 的根本原因是 subagent 沒有主對話裡已經建立的、關於這個 codebase 實際長相的認知,只能憑 prompt 裡給的描述加上自己的推測拼湊路徑,推測錯了就是幻覺。
- Shared module breakage 的根本原因是委派時只交代了「做什麼」,沒交代「這個東西還有誰在用」——subagent 在自己被劃定的局部視角裡做出局部最優、但全局錯誤的判斷。

---
## 修法

- **Correction loop**:數你糾正的次數。同一類錯誤超過兩次還沒改對,就是訊號——不要疊加第三次糾正,停下來自己接手,或重寫一個更完整的 prompt 重新委派一次。
- **Phantom file path**:委派時附上真實的檔案路徑或先讓 subagent 自己用 `Glob`/`Grep` 確認過再動作,不要只給它「大概在哪」的描述。
- **Shared module breakage**:委派前明確要求 subagent 先列出目標模組的所有呼叫方(call site),再動手改動——把「這個東西還有誰在用」從隱性假設變成 subagent 執行步驟的一部分。

---
## 如何提早發現

不要等到燒了 10 個 turn 才意識到自己在迴圈裡——`decisions/04-subagent-vs-solo.md` 的成本估算是委派前的判斷,這篇是委派後的即時監控:每一輪 subagent 回報後,先問「這輪修正的東西,跟上一輪糾正的是同一類問題嗎?」,是的話立刻停損,而不是繼續給第三次機會。

---
## References
- `subagents/00-context-isolation.md`
- `decisions/04-subagent-vs-solo.md`
- `workflows/3_study-plan.md:78`(vault 裡最早點名這三個詞彙、但未展開的位置)
