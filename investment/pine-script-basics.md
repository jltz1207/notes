# Pine Script 最基本的東西

## Pine 是什麼

TradingView 專用的程式語言，只能做一件事：**在圖表上算東西、畫東西、模擬買賣**。

它不是通用語言。你不能用它讀檔案、發網路請求、跑機器學習。它的世界就是一張圖表。

**程式只在 TradingView 的伺服器上跑。** 你可以在 VS Code 寫，但要貼回 TradingView 才能執行——本機沒有 Pine 的直譯器。

---

## 第一件事：程式怎麼跑

這是 Pine 最反直覺的地方，也是所有誤解的來源。

一般程式是「從上到下跑一次，結束」。

**Pine 不是。它從圖表最左邊那根 K 線開始，一根一根往右走，每走到一根就把整份程式碼從頭到尾跑一次。**

圖上有 5000 根 K 線，你的程式就被執行 5000 次。

### 這帶來一個重要保證

跑到第 500 根時，程式**只知道**第 1 到 500 根的事。第 501 根還沒發生。

所以 Pine 天然防止偷看未來。回測結果不會用到當下不存在的資訊——除非你用某些特殊函式繞過去（後面會講）。

---

## 第二件事：變數不是一個數字，是一整條

寫 `close`，你以為是「收盤價」一個數字。

實際上它是**整條收盤價序列**。你在第 500 根讀 `close`，拿到的是第 500 根的收盤價；在第 501 根讀，拿到第 501 根的。

### 往回看用方括號

```pine
close       // 這根的收盤價
close[1]    // 前一根
close[5]    // 五根之前
```

方括號裡的數字 = 往回幾根。

這對任何序列都成立，包括你自己算的：

```pine
myValue = high - low
myValue[3]        // 三根之前的 myValue
```

### 內建的基本序列

| 名稱 | 意思 |
|------|------|
| `open` | 開盤價 |
| `high` | 最高價 |
| `low` | 最低價 |
| `close` | 收盤價 |
| `volume` | 成交量 |
| `time` | 這根 K 線的時間戳 |
| `bar_index` | 這是第幾根（從 0 開始數） |

---

## 第三件事：`var` 是記憶

一般變數每根 K 線都重新開始：

```pine
counter = 0
counter := counter + 1
// 每根都是 1，因為每根都重新設成 0
```

加上 `var`，它就**跨 K 線活下來**：

```pine
var counter = 0
counter := counter + 1
// 1, 2, 3, 4, ... 一直累加
```

`var` 的初始化**只在第一根 K 線執行一次**，之後都跳過。

### `=` 和 `:=` 的差別

- `=` 宣告一個新變數
- `:=` 修改已經存在的變數

`var` 變數之後一定用 `:=`，不然會被當成新變數而失去記憶效果。

### 什麼時候需要 `var`

任何「要記住上一根發生什麼」的東西：

```pine
var float entryPrice = na    // 記住進場價
var bool  inPosition = false // 記住有沒有倉位
var int   winCount   = 0     // 累計次數
```

`na` 是「沒有值」，類似其他語言的 null。

---

## 第四件事：型別

Pine 有型別，但大部分時候可以不寫，它會自己推斷。

| 型別 | 例子 |
|------|------|
| `int` | 整數 `5` |
| `float` | 小數 `1.5` |
| `bool` | `true` / `false` |
| `string` | 文字 `"hello"` |
| `color` | `color.red` |

宣告 `var` 時建議寫清楚，可讀性比較好：

```pine
var float stopPrice = na
```

### `na` 會傳染

任何跟 `na` 做運算，結果都是 `na`：

```pine
x = na + 5      // na，不是 5
```

所以要檢查：

```pine
if not na(stopPrice)
    // 安全使用
```

或用 `nz()` 把 `na` 換成 0：

```pine
y = nz(x)       // x 是 na 就給 0
y = nz(x, 100)  // x 是 na 就給 100
```

---

## 第五件事：內建函式的命名空間

Pine 把函式分類放在不同前綴下：

| 前綴 | 內容 | 例子 |
|------|------|------|
| `ta.` | 技術分析 | `ta.ema()`、`ta.rsi()`、`ta.atr()` |
| `math.` | 數學 | `math.max()`、`math.abs()`、`math.floor()` |
| `str.` | 文字 | `str.tostring()`、`str.format()` |
| `array.` | 陣列 | `array.new_float()`、`array.push()` |
| `strategy.` | 交易 | `strategy.entry()`、`strategy.exit()` |
| `input.` | 使用者設定 | `input.int()`、`input.float()` |

（v4 以前沒有前綴，直接寫 `ema()`。看到舊教學要注意。）

### `ta.*` 有個重要限制

`ta.ema`、`ta.sma`、`ta.highest` 這類函式有**內部記憶**——今天的值要用到之前的資料。

所以它們**必須每根 K 線都被呼叫**，記憶鏈才連得起來。

```pine
// 錯誤：包在 if 裡面，某些 K 線跳過沒算
if someCondition
    x = ta.sma(close, 20)

// 正確：無條件計算，條件放後面
sma20 = ta.sma(close, 20)
if someCondition
    x = sma20
```

三元運算也一樣：

```pine
// 錯誤
y = cond ? ta.sma(close, 20) : 0

// 正確
sma20 = ta.sma(close, 20)
y = cond ? sma20 : 0
```

編譯器會提示 `CW10004` 警告。**它是警告不是錯誤，程式照樣能跑，但結果是錯的。**

---

## 第六件事：indicator 還是 strategy

每份 Pine 程式第一行要宣告版本，第二行要宣告類型：

```pine
//@version=6
indicator("我的指標", overlay = true)
```

或

```pine
//@version=6
strategy("我的策略", overlay = true)
```

**差別**：

| | `indicator()` | `strategy()` |
|---|---|---|
| 用途 | 只畫圖、算數值 | 模擬買賣 |
| 可用函式 | 沒有 `strategy.*` | 多了 `strategy.entry()` 等 |
| 輸出 | 線、箭頭、標籤 | 加上一份績效報告 |

`overlay = true` 代表畫在 K 線上；`false` 會另開一個副圖（RSI、MACD 那種）。

---

## 第七件事：輸出

### `plot()` 畫線

```pine
plot(ta.ema(close, 20), "EMA 20", color.blue)
```

畫 `na` 的地方會斷掉。想要斷得乾淨用：

```pine
plot(cond ? value : na, style = plot.style_linebr)
```

### `plotshape()` 畫記號

```pine
plotshape(buySignal, style = shape.triangleup, location = location.belowbar, color = color.green)
```

### `label` / `line` / `box` 畫物件

比較彈性，但**有數量上限**（預設 50，最多 500）。超過會自動刪掉最舊的。

```pine
if buySignal
    label.new(bar_index, low, "買")
```

---

## 第八件事：`input.*` 讓參數可調

```pine
length = input.int(20, "均線長度", minval = 1)
src    = input.source(close, "來源")
useX   = input.bool(true, "啟用 X")
```

這些會出現在 TradingView 的設定面板，可以用滑鼠改，不用動程式碼。

**強烈建議所有數字都用 `input`**，否則每次調參數都要改 code 再重新編譯。

---

## 第九件事：條件與迴圈

### `if`

```pine
if close > open
    x := 1
else
    x := 0
```

用**縮排**分區塊，沒有大括號。縮排必須是 4 個空格或 1 個 tab，混用會出錯。

### 三元運算

```pine
x = close > open ? 1 : 0
```

`條件 ? 成立時 : 不成立時`。單行的話比 `if` 好讀。

### `switch`

```pine
result = switch mode
    "A" => 1
    "B" => 2
    => 0        // 預設值
```

### 迴圈

有 `for` 和 `while`，但**盡量少用**。Pine 有執行時間上限，迴圈跑太多會直接超時。

大部分需求用內建函式就能解決，例如「過去 20 根的最高點」不要自己寫迴圈，用 `ta.highest(high, 20)`。

---

## 第十件事：什麼時候執行

已經走完的 K 線：**每根執行一次**，用那根的最終數值。

正在形成的那根：看設定。

```pine
strategy("...", calc_on_every_tick = false)
```

- `false` — 只在收盤那一刻執行一次
- `true` — 每來一筆報價就整份重跑

**建議用 `false`**，因為回測本來就是每根收盤算一次。設 true 會讓實盤行為跟回測對不上。

相關的還有 `barstate.*`：

| | 意思 |
|---|---|
| `barstate.isconfirmed` | 這根 K 線收完了 |
| `barstate.islast` | 這是圖上最新的一根 |
| `barstate.isrealtime` | 這根還在形成中 |

---

## 最常見的三個坑

### 一、`ta.*` 寫在條件裡

上面講過。編譯器只給警告，但結果是錯的。

### 二、偷看未來（repainting）

有些寫法會用到當下還不存在的資訊，導致回測績效虛高、實盤完全不同。

最常見兩個來源：

**`request.security()` 抓別的時間框架。** 用日線資料時，日線還沒收盤你就拿到了收盤價。要加 `lookahead_off`。

**`ta.pivothigh()` 這類需要「右邊確認」的函式。** `ta.pivothigh(high, 5, 5)` 要等右邊 5 根走完才能確認，所以它回報的永遠是 5 根之前的事。直接用會讓程式以為當下就知道了。

**檢查方法**：用重播模式（Replay）一根一根往前放，看歷史上的箭頭會不會移動或消失。會動就是有問題。

### 三、縮排錯誤

Pine 對縮排非常嚴格，而且錯誤訊息常常指到不相關的行。看到看不懂的語法錯誤，先檢查縮排。

---

## 一份最小的完整範例

```pine
//@version=6
indicator("EMA 交叉", overlay = true)

fastLen = input.int(10, "快線", minval = 1)
slowLen = input.int(30, "慢線", minval = 1)

fast = ta.ema(close, fastLen)
slow = ta.ema(close, slowLen)

crossUp   = ta.crossover(fast, slow)
crossDown = ta.crossunder(fast, slow)

plot(fast, "快線", color.blue)
plot(slow, "慢線", color.orange)

plotshape(crossUp,   style = shape.triangleup,   location = location.belowbar, color = color.green)
plotshape(crossDown, style = shape.triangledown, location = location.abovebar, color = color.red)
```

十幾行，涵蓋了版本宣告、類型宣告、`input`、`ta.*`、畫線、畫記號。看懂這份就能開始改東西了。

---

## 一句話

> Pine 從左到右一根一根跑，每根跑一次完整的程式碼。
> 變數是序列不是數字，`[1]` 往回看一根，`var` 讓值活過這一根。
> `ta.*` 有記憶，必須每根都呼叫。
