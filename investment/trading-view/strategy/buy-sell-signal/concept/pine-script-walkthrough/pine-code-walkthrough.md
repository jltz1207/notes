# Pine Script 逐段解讀

## 第 0 段：`strategy()` 開頭

```pine
strategy(
     title                 = "GMMA Ribbon + Entry Scorecard",
     overlay               = true,
     initial_capital       = 100000,
     default_qty_type      = strategy.fixed,
     default_qty_value     = 0,
     commission_type       = strategy.commission.percent,
     commission_value      = 0.05,
     slippage              = 2,
     calc_on_every_tick    = false,
     process_orders_on_close = true,
     pyramiding            = 0,
     max_labels_count      = 500)
```

逐項：

| 參數 | 意思 |
|------|------|
| `overlay = true` | 畫在 K 線圖上面，不是另開一個副圖 |
| `initial_capital` | 起始資金 10 萬 |
| `default_qty_type = strategy.fixed` | 股數由我自己算，不要幫我決定 |
| `default_qty_value = 0` | 預設 0，強迫每次下單都明確給股數 |
| `commission_value = 0.05` | 手續費 0.05%，**這個一定要開** |
| `slippage = 2` | 滑價 2 個跳動點 |
| `calc_on_every_tick = false` | 只在 K 線收完才算，不要每一跳都算 |
| `process_orders_on_close = true` | 訊號出現的那根收盤價成交 |
| `pyramiding = 0` | 有倉位時不再加碼 |

**`commission` 和 `slippage` 是最重要的兩行。** 預設值是 0，很多漂亮的回測曲線就是這樣來的——一套一天進出十次的系統，扣掉成本可能根本是虧的。

**`process_orders_on_close = true` 的意思**：訊號在這根收盤成立，就用這根的收盤價成交。這是誠實的假設。如果設 false，Pine 會用下一根的開盤價，那也合理，但要一致。

---

## 第 1 段：走勢外測試視窗

```pine
wfMode = input.string("All", "Segment", options = ["All", "In-Sample", "Out-of-Sample"])
isStart  = input.time(timestamp("01 Jan 2015 00:00 +0000"), "IS  start")
isEnd    = input.time(timestamp("01 Jan 2022 00:00 +0000"), "IS  end / OOS start")
oosEnd   = input.time(timestamp("01 Jan 2030 00:00 +0000"), "OOS end")

inWindow = switch wfMode
    "In-Sample"     => time >= isStart and time < isEnd
    "Out-of-Sample" => time >= isEnd   and time < oosEnd
    =>                 true
```

`input.xxx()` 產生的東西會出現在 TradingView 的設定面板，可以用滑鼠調，不用改程式碼。

`inWindow` 是一個 true/false，代表「這根 K 線在不在我現在要測的那段時間裡」。

`switch` 最後那行 `=> true` 是預設值，對應 `"All"`。

**用法**：先選 In-Sample，在 2015–2022 這段調參數。都調好之後切到 Out-of-Sample，跑一次 2022 之後——**只跑一次**。如果結果難看就回去改參數，那 Out-of-Sample 就被污染了，等於沒有測。

---
### InWindow

#### 用途一：擋住進場

```pine
if flat and longSignal and inWindow and qty > 0 and barstate.isconfirmed
    strategy.entry("LONG", strategy.long, qty = qty)
```

視窗外的 K 線，就算訊號成立也不下單。

#### 用途二：視窗結束強制平倉

```pine
if strategy.position_size > 0 and not inWindow
    strategy.close_all()
```

如果視窗結束那一刻手上還有倉位，直接平掉。

不然一筆從 2021 年 12 月進場、2022 年 3 月才出場的交易，會同時橫跨 In-Sample 和 Out-of-Sample。這筆的損益要算給誰？算給誰都不對——兩段的統計就互相污染了。

---
`inWindow` 做的事就是把資料鎖起來一半：

```
2015 ─────── 2022 ─────── 現在
   調參數用      鎖起來不准碰
```

你在前段愛怎麼調就怎麼調，調一百次都行。後段那幾年程式根本不會下單，所以無論你怎麼折騰，它都還是乾淨的。

等你確定了一組參數，切到 Out-of-Sample 跑一次——**這一次的數字才是有意義的**，因為那段資料從來沒影響過你的決定。

---

## 第 2 段：GMMA

```pine
s1 = ta.ema(srcMA, input.int(3,  "Short 1"))
s2 = ta.ema(srcMA, input.int(5,  "2"))
...
l6 = ta.ema(srcMA, input.int(60, "6"))
```

十二條 EMA，`s1`–`s6` 是快線組，`l1`–`l6` 是慢線組。

```pine
shortMax = math.max(s1, s2, s3, s4, s5, s6)
shortMin = math.min(s1, s2, s3, s4, s5, s6)
longMax  = math.max(l1, l2, l3, l4, l5, l6)
longMin  = math.min(l1, l2, l3, l4, l5, l6)
```

不需要知道六條線各自在哪，只需要知道**這一束的上緣和下緣**。

判斷「兩組完全分開」就變成一行：`shortMin > longMax`（快線組最低的那條，還高過慢線組最高的那條）。

```pine
longWidth  = (longMax - longMin)  / longMin  * 100
shortWidth = (shortMax - shortMin) / shortMin * 100
```

線束的寬度。除以價格再乘 100，是把它變成百分比。

**為什麼要除**：50 元的股票線束寬 2 元，和 500 元的股票線束寬 2 元，意義完全不同。除掉價格之後才能跨股票比較，門檻也才能通用。

```pine
atr = ta.atr(atrLen)
```

ATR，之後算停損和股數要用。

---

## 第 3 段：五個條件

### C1 兩組線分開

```pine
c1 = shortMin > longMax
```

一行，就是上面說的。

### C2 慢線組張開

```pine
c2 = longWidth > ta.sma(longWidth, lwLen) and longWidth > longWidth[3]
```

兩個條件都要成立：

- `longWidth > ta.sma(longWidth, 20)` — 現在的寬度高於過去 20 根的平均寬度
- `longWidth > longWidth[3]` — 比三根之前寬

**為什麼要第二個**：單看「高於平均」，寬度可能已經到頂在縮了但還沒跌破平均。加上「比三根前寬」確認它還在擴張中。

用 `[3]` 而不是 `[1]` 是為了避開單根的雜訊。

### C3 回檔後站回

```pine
touched = ta.barssince(low <= shortMax) <= pbLook
c3 = touched and close > shortMax and close > open
```

`ta.barssince(X)` = 「距離上次 X 成立過了幾根」。

所以第一行是：最近 6 根之內，價格曾經跌進快線組裡面。

第二行三個條件串起來：**曾經跌進去** + **現在收在快線組上方** + **這根是紅K（收盤高於開盤）**。

也就是「跌下去又站回來」這個動作。

### C4 成交量放大

```pine
c4 = na(volume) ? false : volume > ta.sma(volume, volLen) * volMult
```

`條件 ? A : B` 是三元運算，「如果條件成立就 A，否則 B」。

`na(volume)` 檢查有沒有成交量資料——有些商品（例如外匯）沒有。沒有就直接 false，不要讓程式出錯。

有資料的話：成交量高於 20 根平均的 1.3 倍。

### C5 突破前高

```pine
var float lastPH = na
ph = ta.pivothigh(high, pvL, pvR)
if not na(ph)
    lastPH := ph
c5 = not na(lastPH) and close > lastPH
```

**這段是全份程式碼最需要小心的地方。**

`ta.pivothigh(high, 5, 5)` 找的是「左邊 5 根和右邊 5 根都比它低」的高點。

問題來了：要確認右邊 5 根都比它低，**必須等那 5 根走完**。所以這個函式回傳的永遠是 5 根之前的事，而且大部分 K 線上它回傳 `na`（沒有）。

如果直接寫 `close > ta.pivothigh(...)`，回測時 Pine 會把那個高點畫在它「真正發生」的位置——也就是**你在當下根本還不知道的位置**。這叫偷看未來，回測績效會虛高，實盤完全不是這樣。

正確做法就是上面這四行：用 `var` 開一個記憶格，每次 `pivothigh` 真的回報了（不是 `na`），就把值存進去。這樣 `lastPH` 永遠是「當下這一刻已經確認的最近高點」。

**檢查方法**：用 TradingView 的重播模式，一根一根往前放。如果歷史上的箭頭會移動或消失，代表有偷看未來，整份回測作廢。

### 加總

```pine
wSum  = w1 + w2 + w3 + w4 + w5
rawSc = (c1 ? w1 : 0) + (c2 ? w2 : 0) + (c3 ? w3 : 0) + (c4 ? w4 : 0) + (c5 ? w5 : 0)
score = wSum == 0 ? 0 : rawSc / wSum * 100
```

每個條件成立就拿它的分數，不成立拿 0。

最後除以總權重再乘 100，把分數換算成 0–100。

**為什麼要換算**：這樣你改權重的時候，門檻 70 的意思不會跟著變。否則調高任何一個權重，總分上限就變了，70 分的嚴格度也跟著變——兩個東西糾纏在一起，沒辦法分開調。

`wSum == 0` 那個檢查是防呆，避免有人把所有權重設成 0 造成除以零。

### 進場訊號

```pine
longSignal = score >= scoreThreshold and (not hardFilter or c1)
```

後半段那個括號有點繞，拆開看：

- `hardFilter` 關掉 → `not hardFilter` 是 true → 整個括號 true → 只看分數
- `hardFilter` 打開 → `not hardFilter` 是 false → 括號變成要看 `c1` → C1 必須成立

這就是「資格」的實作。C1 不成立時，不管分數多高都不進場。

---

## 第 4 段：買幾股

```pine
stopDist  = atr * stopMult                    // 停損距離 = 2 倍 ATR
riskCash  = strategy.equity * riskPct / 100   // 這次願意虧的錢
rawQty    = stopDist > 0 ? riskCash / stopDist : 0
capQty    = strategy.equity * maxPosPct / 100 / close
qty       = math.floor(math.min(rawQty, capQty))
```

`strategy.equity` 是目前總權益（會隨著賺賠變動，所以部位大小會自動跟著調整）。

`rawQty` 就是風險公式：願意虧的錢 ÷ 每股會虧的錢。

`capQty` 是硬上限：總資金的 25% 除以股價 = 最多能買幾股。

`math.min` 取兩者較小的，`math.floor` 無條件捨去（不能買 0.7 股）。

`stopDist > 0` 的檢查是防止 ATR 算不出來時除以零。

---

## 第 5 段：出場用的記憶格

```pine
var float riskUnit = na   // 1R 是多少錢，進場當下鎖定
var float hardStop = na   // 停損價
var float trailSt  = na   // 移動停損價
var bool  t1Hit    = false // 有沒有碰過第一目標
```

四個都要 `var`，因為它們必須**跨 K 線記住**。進場時寫進去，之後每根 K 線讀出來用。

`riskUnit` 特別重要：它在進場那一刻鎖定，之後 ATR 怎麼變都不改。否則目標價會一直漂移，「+1R」就不是一個固定的價位了。

---

## 第 6 段：實際下單

### 進場

```pine
flat = strategy.position_size == 0

if flat and longSignal and inWindow and qty > 0 and barstate.isconfirmed
    riskUnit := stopDist
    hardStop := close - stopDist
    trailSt  := na
    t1Hit    := false
    strategy.entry("LONG", strategy.long, qty = qty)
```

五個條件全部要成立才下單：沒倉位、訊號成立、在測試視窗內、股數算得出來、這根 K 線已經收完。

`barstate.isconfirmed` = 「這根 K 線收完了」。實盤時，未收完的 K 線數字還會變，收盤前訊號可能出現又消失。加這個條件，等收完才動作。

進場的同時把四個記憶格寫好。`trailSt := na` 和 `t1Hit := false` 是重置，避免用到上一筆交易留下的值。

### 管理倉位

```pine
if strategy.position_size > 0
    avg = strategy.position_avg_price
    tp1 = avg + riskUnit * r1     // +1R
    tp2 = avg + riskUnit * r2     // +2R
```

`strategy.position_avg_price` 是實際成交均價（含滑價），比用 `close` 準。

```pine
    if not t1Hit and high >= tp1
        t1Hit := true
```

一旦碰過第一目標就記下來。用 `high` 不用 `close`——盤中觸到就算。

```pine
    stopNow = useBE and t1Hit ? math.max(hardStop, avg) : hardStop
```

碰過第一目標之後，停損往上移到成本價。`math.max` 確保只會往上不會往下。

```pine
    if t1Hit
        cand = ta.highest(high, trailLen) - atr * trailMult
        trailSt := na(trailSt) ? cand : math.max(trailSt, cand)
        stopNow := math.max(stopNow, trailSt)
```

移動停損（吊燈停損）：最近 22 根的最高點往下 3 個 ATR。

`math.max(trailSt, cand)` 是關鍵——**只准往上爬**。價格回落時新算的 `cand` 會變低，但因為取 max，`trailSt` 不動。

第一行 `na(trailSt) ? cand : ...` 處理第一次的情況（還沒有舊值可以比）。

```pine
    strategy.exit("X1", from_entry = "LONG", qty_percent = exit1Pct, limit = tp1, stop = stopNow)
    strategy.exit("X2", from_entry = "LONG", qty_percent = exit2Pct, limit = tp2, stop = stopNow)
    strategy.exit("X3", from_entry = "LONG",                          stop = stopNow)
```

三張出場單同時掛著：

- X1：40% 在 +1R 出，或碰到停損出
- X2：50% 在 +2R 出，或碰到停損出
- X3：剩下的只有停損（跟著移動停損跑）

**`qty_percent` 算的是當下剩餘部位**，不是原始部位。所以 40% 之後的 50%，實際是原始的 30%，最後剩 30%。想留 30% 就要填 50%，這裡很容易寫錯。

每張單都掛 `stop = stopNow`，代表停損被觸發時三張一起出。

### 視窗結束強制平倉

```pine
if strategy.position_size > 0 and not inWindow
    strategy.close_all()
```

測試時段結束時如果還有倉位，直接平掉。

否則一筆橫跨 In-Sample 和 Out-of-Sample 邊界的交易，會讓兩段的統計互相污染。

---

## 第 7 段：畫圖

```pine
plot(s1, "S1", cShort), plot(s2, "S2", cShort), ...
```

十二條線畫出來。

```pine
pShortMin = plot(shortMin, "shortMin", display = display.none)
pLongMax  = plot(longMax,  "longMax",  display = display.none)
fill(pShortMin, pLongMax, color = c1 ? color.new(color.green, 88) : color.new(color.red, 92))
```

`fill()` 需要兩個 `plot` 當邊界，所以先畫兩條隱形線（`display.none`），再填它們之間的顏色。

C1 成立填綠，否則填紅。這樣一眼就能看出環境對不對，不用去分辨十二條線。

`color.new(顏色, 88)` 的 88 是透明度，數字愈大愈透明。

```pine
plot(strategy.position_size > 0 ? hardStop : na, "Init stop", color.red, style = plot.style_linebr)
```

有倉位才畫停損線，沒倉位畫 `na`。

`plot.style_linebr` 的 br 是 break——遇到 `na` 就斷開，不會硬把兩段連成一條斜線。

### 診斷表

```pine
var table tbl = table.new(position.top_right, 2, 7, border_width = 1)
if barstate.islast
    table.cell(tbl, 0, 1, "C1 align")
    table.cell(tbl, 1, 1, c1 ? "Y" : "N", bgcolor = c1 ? ok : no)
    ...
```

`barstate.islast` = 只在最新那根 K 線執行。表格只需要顯示當下狀態，不用每根都重畫。

這張表是必要的，不是裝飾。沒有它你只看得到「86 分」，不知道是哪四項在支撐——那 scorecard 就退化成黑箱了。

---

## 讀完之後值得做的三件事

**一、驗證有沒有偷看未來。** 開重播模式，一根一根往前，看歷史箭頭會不會動。

**二、確認成本有生效。** 把 `commission_value` 從 0.05 改成 0.5，看績效有沒有明顯變差。沒變差代表哪裡設定錯了。

**三、跑一次 ablation。** 把 `w3` 設成 0，比較前後。記得看第四份 note——差幾個百分點通常不算數。
