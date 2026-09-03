# Pine Script: `strategy()` vs `indicator()`

> One-line：`indicator()` 只**畫**與**提示**；`strategy()` 會**模擬下單**並產生**績效統計**。

---

## 核心分別

| 面向 | `indicator()` | `strategy()` |
|---|---|---|
| 主要用途 | 視覺化、alert | 回測、模擬交易 |
| 能下單模擬 | ❌ | ✅ `strategy.entry / exit / close` |
| 績效統計（PF、勝率、drawdown） | ❌ | ✅ 內建 Strategy Tester |
| Performance panel | 無 | 有（equity curve、逐筆盈虧） |
| position sizing / commission / slippage | 無概念 | ✅ 宣告即可設定 |
| 畫圖 `plot / plotshape` | ✅ | ✅ |
| `alertcondition` | ✅ | ✅ |
| 可加進圖表數量 | 多個 | 通常一個（有 equity 面板） |

---

## 為什麼「獲利因子」只能靠 `strategy()`

`獲利因子 / 勝率 / 最大回撤` 都是「對逐筆交易做統計」的結果。
`indicator()` 沒有「交易」這個概念——它只是一連串畫在圖上的值，**沒有 entry/exit 狀態機**，自然算不出這些數字。

> Rationale：統計數字的前提是「有成交紀錄」。沒有 `strategy.entry`，就沒有 trade log，也就沒有 PF。

---

## 宣告差異（syntax）

```pine
//@version=6
indicator("My Ind", overlay = true)          // 純視覺 / alert

//@version=6
strategy("My Strat", overlay = true,          // 可回測
     initial_capital  = 100000,
     commission_type  = strategy.commission.percent,
     commission_value = 0.03,
     slippage         = 2)
```

- `indicator()` 沒有 `initial_capital`、`commission`、`slippage` 這些參數。
- `strategy()` 專屬 namespace：`strategy.entry`、`strategy.exit`、`strategy.position_size`、`strategy.grossprofit` 等。

---

## 何時用哪個

| 需求 | 選擇 |
|---|---|
| 只要 BUY/SELL 箭頭 + 手機 alert | `indicator()` |
| 要驗證這套邏輯歷史上賺不賺錢 | `strategy()` |
| 想掛到自動下單 webhook（純訊號、輕量） | `indicator()` + alert |
| 要看 PF / 勝率 / drawdown | `strategy()` |

---

## 常見實務 pattern：一套邏輯，兩份腳本

把 signal 邏輯（trend / trigger / confirm）寫成共用部分，複製成兩個檔：

- **strategy 版**：跑回測、看績效、調參。
- **indicator 版**：上線掛 alert，輕量、可多開、不受 Strategy Tester 限制。

> 兩者的 signal 條件必須**逐行一致**，否則「回測賺錢的」跟「實際發訊號的」是兩套東西。

---

## 陷阱（trap）

- 高勝率 / 高 PF 幾乎都出自 `strategy()` 回測 → 要先懷疑 **repaint** 與 **overfit**，再相信數字。
- `indicator()` 的 alert 若用了會偷看未來的寫法（如 `request.security(..., lookahead_on)`），一樣會 repaint，只是它不會用「績效數字」騙你，比較隱蔽。

---

## Related
- [[GMMA Ribbon System]]
- [[Repaint / look-ahead bias]]
- [[Profit Factor 拆解]]