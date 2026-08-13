---
concept: TradingView Pine Script 指標開發與 backtesting 方法論
goal: 能設計出可驗證的進出場訊號系統，並用 backtest 客觀判斷它是否具有 statistical edge，而非靠主觀感覺。特別關注 sell signal 與 trend strength 的量化定義。
created: 2026-08-13
style: ../../.study/STYLE.md
pilot_reviewed: false
---

## 1. Pine Script Strategy 語法基礎
- [x] 1.1 strategy() 宣告與核心參數（initial_capital、default_qty_type、commission、slippage）
- [ ] 1.2 strategy.entry / strategy.close / strategy.exit 的語意差異與適用場景
- [ ] 1.3 市價、限價、停損單在 strategy.order 系列函式中的表達方式
- [ ] 1.4 Pyramiding 與同方向多次進場的部位管理參數
- [ ] 1.5 strategy.risk.* 系列函式：用程式化規則限制單筆風險

## 2. Backtest 引擎執行機制
- [ ] 2.1 Bar-by-bar 執行模型與 confirmed bar（barstate.isconfirmed）
- [ ] 2.2 process_orders_on_close 與訂單成交時機的差異
- [ ] 2.3 Look-ahead bias 的成因與 request.security 的 lookahead 參數
- [ ] 2.4 Repainting：定義、常見成因、如何在自建指標中檢測與避免
- [ ] 2.5 Bar Magnifier：盤中精度回測與它解決/不解決的問題

## 3. 量化 Sell Signal 與 Trend Strength
- [ ] 3.1 從主觀判斷轉為可程式化條件：sell signal 的形式化定義
- [ ] 3.2 Trend strength 的量化設計（斜率、ribbon 分離度、ADX 類方法的取捨）
- [ ] 3.3 結合 GMMA Ribbon 狀態機設計出場邏輯
- [ ] 3.4 出場訊號的靈敏度 vs. 穩健度：如何用參數化方式測試 trade-off
- [ ] 3.5 左側 / 右側出場邏輯在 Pine Script 中的不同實作方式

## 4. Strategy Tester 績效報告解讀
- [ ] 4.1 Net Profit / Gross Profit 陷阱：為何總報酬是最沒用的單一指標
- [ ] 4.2 Sharpe、Sortino、Profit Factor、Calmar 的意義與各自的誤導情境
- [ ] 4.3 Max Drawdown 與 Recovery Factor 的正確讀法
- [ ] 4.4 交易次數與統計顯著性：樣本數過少時如何判讀報告
- [ ] 4.5 勝率（Percent Profitable）的誤導性：勝率 vs. 賺賠比的取捨

## 5. 過擬合辨識（Overfitting Detection）
- [ ] 5.1 參數敏感度分析：參數高原 vs. 參數尖峰
- [ ] 5.2 多重檢定問題：測試越多組參數，最佳結果越不可信
- [ ] 5.3 曲線擬合的徵兆清單（參數數量、勝率過高、交易次數過少）
- [ ] 5.4 Deflated Sharpe Ratio 的概念與為何原始 Sharpe 會虛高

## 6. 樣本外驗證方法論
- [ ] 6.1 In-sample / out-of-sample 時間切分的實務規則
- [ ] 6.2 Walk-forward analysis 概念與如何在 TradingView 上手動模擬
- [ ] 6.3 Bar Replay 作為訊號系統的行為驗證工具（非只是練習工具）
- [ ] 6.4 判斷何時該重新校準參數、何時該放棄整個策略

## 7. 從 Backtest 到可信策略的整合檢查
- [ ] 7.1 突破驗證五準則如何轉譯成 Pine Script 可判讀的條件
- [ ] 7.2 交易成本與滑價假設對 backtest 結果的實際影響幅度
- [ ] 7.3 Pine Script backtest 常見陷阱總結 checklist
- [ ] 7.4 從 backtest 通過到進入 paper trading 的判斷標準
