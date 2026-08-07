# 7. Downstream success by route

```
route      分類準確率   答案 faithfulness
LOOKUP        0.91          0.88
GLOBAL        0.94          0.61   ← 問題在這
METADATA      0.65          0.93
```

這張表的讀法是個 2×2：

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
