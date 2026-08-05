# 驗證資料說明

本資料夾存放 TradingView 匯出的對照 CSV，用於逐根比對
`src/indicators.py` 的指標實作結果（誤差需 < 1e-6，見 `CLAUDE.md`）。

## 欄位格式

```
date, open, high, low, close, volume, <indicator_cols>
```

- `date`：ISO 8601（`YYYY-MM-DD`），若含盤中資料則用 `YYYY-MM-DD HH:MM:SS`
- `open, high, low, close`：除權調整後價格
- `volume`：成交量
- `<indicator_cols>`：該次匯出的指標欄位，欄名直接沿用 TradingView 匯出時的名稱
  （例：`macd`, `macd_signal`, `macd_hist`, `atr_14`）

## 放置規則

- 每個指標一個檔案，檔名對應筆記編號與指標：`07-atr.csv`, `02-macd.csv`
- 同一指標若有多組參數設定，用後綴區分：`03-adx-dmi_len14.csv`
- 缺少對照 CSV 的指標，筆記第 8 節一律標註「待驗證」，不得憑空宣稱誤差通過
