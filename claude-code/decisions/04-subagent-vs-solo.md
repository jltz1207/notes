---
title: Claude Code — Subagent vs 自己做：何時委派划得來
aliases: [subagent vs solo, 委派]
tags: [claude-code, subagents, decision]
created: 2026-08-07
type: decision
status: draft
prerequisites: [subagents/00-context-isolation]
related:
  - "[[01-subagent-correction-loop]]"
  - "[[02-foreground-vs-background]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# Subagent vs 自己做：何時委派划得來

> [!summary] TL;DR
> - 問：把這件事講清楚給一個什麼都不知道的人聽，需要幾句話？一兩句 → 委派划算；要倒一堆前提 → 自己做。
> - 估算：委派成本 ≈ 交代背景的字數；不委派成本 ≈ 在主對話做完、含所有探索過程的字數。
> - 例外：要平行推進時，即使不划算也可能該委派（省的是時間）；需要來回討論、隨時拍板的任務，即使划算也不適合委派。

---
## 兩者各自解決什麼問題

自己做(留在主對話裡處理)解決的是「任務需要主對話已建立的完整脈絡」的情況——不用重新交代任何背景,直接接續現有的心智模型往下做,溝通開銷是零。

委派給 subagent 解決的是「任務的探索/執行過程本身很龐大」的情況——大量讀檔、跑指令、甚至走過幾條錯誤路徑才找到答案,這些過程細節如果留在主對話裡做,會整批灌進主對話的 context;委派出去,主對話只收到 subagent 最後回報的摘要,探索過程的成本被隔離在 subagent 自己的 context 裡(見 `subagents/00-context-isolation.md`)。

兩者的取捨核心是同一件事的兩面:主對話的既有脈絡,委派時進不去 subagent(得重講);subagent 的探索過程,不委派時會全部進主對話(躲不掉)。

---
## 決策測試

問自己一句:**把這件事講清楚給一個什麼都不知道的人聽,需要幾句話?**

- 只需要一兩句(任務本身自包含,不依賴主對話裡零散建立的共識)→ 委派划算。你損失的只是這一兩句的溝通開銷,換到的是整段探索過程不進主對話 context。
- 需要把主對話裡累積的大量前提都倒給它才能開始 → 委派不划算。你花在「重建背景給 subagent」的力氣,不會少於自己直接做完這件事本身。

更具體的估算方式:**委派成本 ≈ 把必要背景講給 subagent 聽所需的字數;不委派成本 ≈ 這件事在主對話裡直接做完、含所有探索過程會佔用的字數。** 探索量越大、背景需求越小,委派越划算;反之則反。

---
## 邊界案例

**即使算下來不划算,仍可能該委派的情況**:多個任務需要同時推進(平行工作)。這時委派的價值不是省 context,是省時間——你可以在等 subagent 跑的同時繼續處理別的事。這是對上面決策測試的一個例外,不是它的延伸。

**即使算下來划算,仍可能不該委派的情況**:任務本質上需要跟你來回討論、拍板(例如 Plan Mode 那種需要你隨時介入修正方向的工作)。Subagent 通常是「交出去、等它回報」的模式,中途你沒有自然的介入點。

> [VERIFY]: Subagent 是否有機制可以在執行過程中主動回頭問你問題(而非只能在最後一次性回報),本 session 未查證,若存在,上述邊界案例的適用範圍需要縮小。

---
## References
- `subagents/00-context-isolation.md`(零記憶前提,本篇決策測試的基礎)
- `pitfalls/01-subagent-correction-loop.md`(委派後仍要辨識何時該停損)
