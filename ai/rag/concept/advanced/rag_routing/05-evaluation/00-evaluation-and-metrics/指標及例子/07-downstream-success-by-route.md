---
title: Downstream success by route
aliases: [downstream success, faithfulness by route]
tags: [rag, routing, evaluation, metrics]
created: 2026-08-07
related: ["[[06-confidence-distribution]]", "[[08-route-distribution-drift]]"]
---

# 7. Downstream success by route

```text
route      分類準確率   答案 faithfulness
LOOKUP        0.91          0.88
GLOBAL        0.94          0.61   ← 問題在這
METADATA      0.65          0.93
```
- `faithfulness`(忠實度)量的是一件很窄、但很關鍵的事:**答案裡講的東西,有多少是「retrieved context 真的支撐得起來」的**。它抓的是「模型有沒有無中生有」,不是「答案對不對」。
    - `faithfulness = 能被 context 支撐的 claim 數 / 答案裡的總 claim 數`

```text
計算流程通常是 LLM-as-judge,兩步:

拆解:把生成的答案切成一組獨立、可驗證的陳述句。
驗證(entailment check):對每一句問裁判模型——「給定這段 context,這句能被推得出來嗎?」yes / no。
支撐數 ÷ 總數 = 分數。
```

---
### Prompt
```python
VERIFY_PROMPT = """給定 context,判斷每個 statement 能否被 context 直接推導或支持。
只能用 context 的資訊,不要用你自己的知識。

context:
{context}

statements:
{statements}

對每一句輸出 verdict:1 = context 支持,0 = context 未提及或矛盾。
只輸出 JSON: [{{"statement": "...", "verdict": 0 或 1, "reason": "..."}}]
"""
```

---

**GLOBAL：分類準確率 0.94，但 faithfulness 只有 0.61。**

Router 幾乎都判對了，走的也是正確路徑，但答案還是不可信。所以問題**不在 router**——在 GLOBAL 那條 map-reduce pipeline 本身。

可能是：map 階段的 chunk 摘要遺失細節、reduce 階段的 context window 塞不下所有摘要、或引註在聚合過程中對不回原文。

**這正是 7.1 那個陷阱的解藥。** 沒有這條指標，你看到「GLOBAL 的答案品質差」，最自然的反應是「是不是 router 分類不準」，於是花三週調 router——而 router 的準確率已經 0.94 了。

**METADATA：分類準確率 0.65，但 faithfulness 0.93。**

反過來：只要分類對了，答案就很好（因為走的是 SQL 路徑，本來就精確）。所以這一類**所有的投資都該花在 router 上**，pipeline 完全不用碰。

**兩個陷阱**：

- **只能在分類正確的樣本上算**。混進分類錯誤的樣本，兩種誤差就糊在一起，又回到歸因不明
- **各 route 的基線本來就不同**。GLOBAL 的 faithfulness 天生低於 LOOKUP（聚合必然損失細節），0.61 該跟 GLOBAL 自己上週的 0.74 比，不是跟 LOOKUP 的 0.88 比

---

⬅ [上一篇：Confidence 分佈](06-confidence-distribution.md) ｜ [回索引](README.md) ｜ 下一篇 → [線上 route 分佈漂移](08-route-distribution-drift.md)
