"""指標實作骨架。

命名慣例：
- 函式名對應筆記檔名的指標，全小寫、底線分隔（例：`ema`, `macd`, `atr`）。
- 若同一指標回傳多條序列（如 MACD 的 line/signal/histogram），回傳一個
  欄位已命名好的 DataFrame，而不是回傳多個 Series 或 tuple。
- 單一序列的指標（如 `sma`, `ema`, `rsi`）回傳 Series，index 對齊輸入。

函式簽名約定：
- 第一個參數固定吃 `pd.DataFrame`（OHLCV，欄位小寫：open/high/low/close/volume）。
- 其餘為指標參數（期間、乘數等），一律用具名關鍵字參數並給預設值。
- 回傳型別是 `pd.Series` 或 `pd.DataFrame`，不修改輸入的 DataFrame。
- 所有函式必須有完整 type hints 與 docstring（說明公式、預設參數依據、
  對應筆記檔名）。

技術約定：
- pandas `ewm()` 一律 `adjust=False`，以對齊 TradingView 計算方式。
- 價格資料假設已完成除權調整。

依 `CLAUDE.md` 的執行節奏，函式隨對應筆記完成才新增。
目前已完成：`01-moving-averages.md` → sma / ema / wma。
"""

import numpy as np
import pandas as pd


def sma(df: pd.DataFrame, length: int = 20, column: str = "close") -> pd.Series:
    """簡單移動平均（Simple Moving Average）。

    有限脈衝響應（FIR）低通濾波器，box-car 窗、等權重。
    Center of mass（相位延遲）= (length - 1) / 2 根 K 線。
    見 `notes/01-moving-averages.md` 第 2、3 節推導。

    Args:
        df: 需含 `column` 欄位的 OHLCV DataFrame。
        length: 視窗長度（根數）。
        column: 計算欄位，預設 "close"。

    Returns:
        Series，name 為 f"sma_{length}"，前 length-1 筆為 NaN（暖機期）。
    """
    result = df[column].rolling(window=length).mean()
    result.name = f"sma_{length}"
    return result


def ema(df: pd.DataFrame, length: int = 20, column: str = "close") -> pd.Series:
    """指數移動平均（Exponential Moving Average），遞迴形式。

    無限脈衝響應（IIR）單極點低通濾波器：EMA_t = α·P_t + (1-α)·EMA_{t-1}，
    α = 2 / (length + 1)。此 α 的選取使 EMA 的 center of mass 與同週期 SMA
    一致（皆為 (length-1)/2），見 `notes/01-moving-averages.md` 第 4 節。

    `adjust=False` 直接對應此遞迴式（第一筆以自身為種子），對齊 TradingView
    計算方式，見 `CLAUDE.md` 技術約定。

    Args:
        df: 需含 `column` 欄位的 OHLCV DataFrame。
        length: 週期，換算 α = 2 / (length + 1)。
        column: 計算欄位，預設 "close"。

    Returns:
        Series，name 為 f"ema_{length}"，無暖機期 NaN。
    """
    result = df[column].ewm(span=length, adjust=False).mean()
    result.name = f"ema_{length}"
    return result


def wma(df: pd.DataFrame, length: int = 20, column: str = "close") -> pd.Series:
    """線性加權移動平均（Weighted Moving Average）。

    FIR 低通濾波器，權重線性遞減：最新一根權重 length，最舊一根權重 1。
    Center of mass = (length - 1) / 3 根 K 線，短於同週期 SMA/EMA 的
    (length-1)/2，見 `notes/01-moving-averages.md` 第 2、3 節推導。

    Args:
        df: 需含 `column` 欄位的 OHLCV DataFrame。
        length: 視窗長度（根數）。
        column: 計算欄位，預設 "close"。

    Returns:
        Series，name 為 f"wma_{length}"，前 length-1 筆為 NaN（暖機期）。
    """
    weights = np.arange(1, length + 1, dtype="float64")

    def _weighted(window: np.ndarray) -> float:
        return float(np.dot(window, weights) / weights.sum())

    result = df[column].rolling(window=length).apply(_weighted, raw=True)
    result.name = f"wma_{length}"
    return result
