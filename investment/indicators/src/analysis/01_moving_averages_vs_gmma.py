"""01-moving-averages 與既有 GMMA 緞帶系統的訊號重疊率分析。

待執行，缺兩項前置條件：
1. 歷史 OHLCV 資料（`data/validation/` 目前無對照 CSV，也未接上正式資料來源）。
2. `src/indicators.py` 尚無 GMMA 狀態判定函式——將於 `04-gmma-ribbon.md`
   完成後補上；在此之前 `dual_ma_state()` 只能單獨執行，無法與 GMMA 比較。

方法論（待資料到位後執行）：
1. 用 `dual_ma_state()` 產生本筆記代表訊號的多空狀態序列
   （SMA(50)/SMA(200) 黃金交叉，見 `notes/01-moving-averages.md` 第 6 節用法 1）。
2. 用 04 完成後的 GMMA 狀態函式產生緞帶三態序列。
3. 計算兩序列的相關係數與訊號重疊率（多頭一致比例、空頭一致比例、
   GMMA 判定糾結時雙均線的分佈）。
4. 把實際數字寫回 `notes/01-moving-averages.md` 第 9 節與
   `notes/00-taxonomy.md` 的冗餘度追蹤表。
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from indicators import sma  # noqa: E402


def dual_ma_state(df: pd.DataFrame, fast: int = 50, slow: int = 200) -> pd.Series:
    """雙均線多空狀態：1=多頭（fast>slow）、-1=空頭、NaN=暖機期。

    這是 `01-moving-averages.md` 第 6 節「黃金交叉/死亡交叉」用法的最小實作，
    做為與 GMMA 緞帶比較訊號重疊率的代表訊號，不代表本筆記建議採用它做交易依據。
    """
    fast_ma = sma(df, length=fast)
    slow_ma = sma(df, length=slow)
    state = pd.Series(index=df.index, dtype="float64", name="dual_ma_state")
    state[fast_ma > slow_ma] = 1.0
    state[fast_ma < slow_ma] = -1.0
    return state


def main() -> None:
    raise NotImplementedError(
        "待執行：缺歷史 OHLCV 資料，且 GMMA 狀態函式待 "
        "04-gmma-ribbon.md 完成後才會存在於 src/indicators.py"
    )


if __name__ == "__main__":
    main()
