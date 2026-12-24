---
title: Attention 的 Q / K / V 機制
aliases: [QKV, Query Key Value, Scaled Dot-Product Attention, self-attention 計算]
tags: [llm, transformer, attention, deep-learning]
created: 2026-10-22
related: [transformer, rag-pipeline, embedding, softmax, backpropagation]
---

# Attention 的 Q / K / V 機制

> 查證日期：2026-10-22
> 測試環境：Python 3.13.16、numpy 2.5.3（<u>Section 8</u> Demo 6–9 以 Python 3.14.4、numpy 2.5.4 執行）
> 本筆記所有數字都來自 <u>Section 8</u> 和 <u>Section 5.4</u> 第 2 步 script 的實際輸出。

---
## TL;DR

- Attention 讓每個 token 依上下文，從其他 token **動態加權**地拿取資訊。
- 每個 token 的 embedding `x` 乘上三個學出來的矩陣，得到三個 vector：
  - **Q（query）**：我要找什麼
  - **K（key）**：我能被怎麼比對
  - **V（value）**：被選中時，我實際交出的內容
- 流程：`q · k` → `÷ √d_k` → `softmax` → 用權重加權平均所有 `v`。
- **q 本身沒有意義**。它「在找什麼」取決於它跟 K 的搭配，也就是 `W_Q` 和 `W_K` 一起決定的。
- `W_Q`、`W_K`、`W_V` 不是人設計的，而是從隨機值開始，靠 gradient descent 訓練出來的。
- 一組 `W_Q`、`W_K`、`W_V` 稱為一個 **head**。一層有很多個 head，每個都讀完整輸入、各自輸出一小塊，concat 後由 `W_O` 混合。
- **d_k** 是 q、k 的維度。除以 √d_k 是因為 q·k 的標準差約為 √d_k。

$$\text{Attention}(Q,K,V) = \text{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}\right)V$$

---
## 1. Attention 在做什麼

每個 token 一開始只有自己的 embedding，不知道上下文。Attention 讓它問：「這句話裡哪些 token 跟我有關？我該從它們那裡拿多少資訊？」

例句：`The animal crossed the street because it`

處理 `it` 時，我們希望它主要從 `animal` 拿資訊，這樣新的 `it` 才會帶有「指的是一個動物」的語意。

```mermaid
flowchart LR
    X["x（每個 token 的 embedding）"] --> WQ["× W_Q"] --> Q["q"]
    X --> WK["× W_K"] --> K["k"]
    X --> WV["× W_V"] --> V["v"]
    Q --> S["score = q · k"]
    K --> S
    S --> D["÷ √d_k"] --> SM["softmax → 權重 w"]
    SM --> O["Σ w · v"]
    V --> O
    O --> R["+ x（residual）→ 新的表示"]
```

- 同一個 `x` 走三條路，乘上三個不同的矩陣，得到 q、k、v。
- q 和 k 只用來算權重；真正被加總、傳到下一步的內容是 v。

---
## 2. Q / K / V 三個角色

### 2.1 搜尋引擎比喻

| | 搜尋引擎 | attention |
|---|---|---|
| Q | 你在搜尋框打的字 | 這個 token 想找什麼樣的資訊 |
| K | 每支影片的標題、tag | 每個 token 用來被比對的「標籤」 |
| V | 影片內容本身 | 被選中後實際傳過去的資訊 |

流程：**拿 Q 去比對所有 K，決定要看誰，再取走對方的 V。**

每個 token **同時扮演三種角色**：它既是發問者（Q），也是被比對的對象（K、V）。

---
### 2.2 為什麼 K 和 V 要分開

「**憑什麼判斷相關**」和「**要傳什麼內容**」是兩回事。

以 `it` 找 `animal` 為例：

- `it` 的 Q：我在找「名詞，而且是生物」
- `animal` 的 K：我是名詞、我是生物（只用來比對）
- `animal` 的 V：animal 的具體語意（被選中後才交出去）

如果 K 和 V 共用同一個 vector，「好被找到」和「內容有用」就必須擠在同一組數字裡，彈性差很多。

---
### 2.3 三個矩陣是共用的

同一層、同一個 head 裡，**所有 token 共用同一組 `W_Q`、`W_K`、`W_V`**。不同 token 得到不同的 q、k、v，是因為它們的 `x` 不同。

---
## 3. 矩陣的形狀

```
x (1×d_model)  ·  W_Q (d_model×d_k)  =  q (1×d_k)
```

- **列數 = d_model**：這是被規定的，必須等於 embedding 維度，矩陣乘法才成立。
- **欄數 = d_k**：這是自己選的，決定 q、k 的維度（head dimension）。

| 矩陣 | 形狀 | 限制 |
|---|---|---|
| W_Q | d_model × d_k | 欄數必須跟 W_K **相同**，因為 q·k 要做內積 |
| W_K | d_model × d_k | 同上 |
| W_V | d_model × d_v | d_v 可以不同 |

本筆記的玩具例子：d_model = 4、d_k = 2、W_V 用 4×4 單位矩陣（d_v = 4）。

---
### 3.1 d_k 是什麼

**d_k 就是 q 和 k 的維度**，也就是 W_Q、W_K 的欄數。下標 k 代表 key。v 的維度另外稱為 **d_v**，實務上通常設成跟 d_k 一樣。

| | d_model | d_k |
|---|---|---|
| 本筆記的玩具例子 | 4 | 2（q = [3, 3]、k = [1, 1]） |
| 4096 維、32 head 的模型 | 4096 | 128（= 4096 / 32） |

<br/>

> **為什麼是 ÷ 32**：
>
> 先說 head 是什麼（詳見 <u>Section 4.1</u>）：
> - **一個 head** = 一組自己的 `W_Q`、`W_K`、`W_V`，完整做一次 attention（<u>Section 5</u> 的 `it` 找 `animal` 就是一個 head 做的事）。
> - **head 數** = 一層裡同時跑幾個 head。每個 head 找不同的東西，最後把結果並排接起來（concat）。
>
> ```
> d_model = 4096，head 數 = 32
> → 每個 head 輸出 4096 / 32 = 128 維（d_k）
> → 32 個 head × 128 維 = 4096 維，剛好接回原本的大小
> ```
>
> - 32 是這個模型選的 **head 數**，不是固定值；換一個模型就不同。
> - 先決定 d_model 和 head 數，d_k 就跟著是 d_model / head 數。這是設計慣例，不是硬性規定（原因見 <u>Section 4.6</u>）。
>
> | 模型 | d_model | head 數 | d_k |
> |---|---|---|---|
> | GPT-2 small | 768 | 12 | 64 |
> | Llama 2 7B | 4096 | 32 | 128 |
>
> - 上表數字憑記憶，未查證。
>
> > 真正自由選擇的是 head 數；d_k 是除出來的結果。

d_k 出現在兩個地方：

1. **決定 q、k 有幾維**。兩者要做內積，所以 d_k 必須相同。
2. **公式裡的 √d_k**。原因見 <u>Section 5.4</u> 第 2 步。

真實模型的大小，以及「為什麼 d_k 常常等於 d_model / head 數」，見 <u>Section 4</u>。

---
## 4. Multi-head attention

### 4.1 head 是什麼

**一個 head 就是一組獨立的 `W_Q`、`W_K`、`W_V`**，負責完整跑一次 attention：`算 q·k、÷ √d_k、softmax、加權平均 v`。

> <u>Section 5</u> 的整個計算，就是**一個 head** 做的事。

**名詞區分**

- **一個 head** = 一次 scaled dot-product attention（一組 W_Q、W_K、W_V）
- **一個 multi-head attention 層** = 多個 head 平行運算 + concat + W_O

平常說「attention 層」時，通常指整個 multi-head 層，而不是單一個 head。

---
### 4.2 每個 head 都完整做一次 attention 計算

有兩點要注意：

#### **(1) 一次 attention `包含所有 token`**

<u>Section 5</u> 只示範了 `it` 這一個 token。實際上一個 head 做一次 attention，會**同時幫所有 token 算**：

```
Q · Kᵀ          → n×n 的分數表（每個 token 對每個 token）
÷ √d_k, softmax → 每一列各自做 softmax
× V             → 每個 token 都得到新的表示
```

句子有 n 個 token，一個 head 就一次算出 n×n 個分數，n 個 token 各自得到一組權重。
- <u>Section 5</u> 的例句 n = 7，所以是 7×7 = 49 個分數；`it` 的那組權重只是其中一列。
- 真實模型的 n 是 context 長度，可能有數千個 token，做法一樣。

這不是 for loop：
- 分數表的第 i 列，就等於「token i 拿自己的 q 去比對所有 k」那一次迭代。
- 這 n 次迭代彼此獨立，所以能寫成一次矩陣乘法，在 GPU 上平行算。

實測（<u>Section 8</u> Demo 6，用 <u>Section 5</u> 的例句）：

```
Q @ K.T =
 [[0. 0. 0. 0. 0. 0. 0.]     # The
 [0. 0. 0. 0. 0. 0. 0.]      # animal
 [0. 0. 0. 0. 0. 0. 0.]      # crossed
 [0. 0. 0. 0. 0. 0. 0.]      # the
 [0. 0. 0. 0. 0. 0. 0.]      # street
 [0. 0. 0. 0. 0. 0. 0.]      # because
 [0. 6. 0. 0. 3. 0. 0.]]     # it
same as loop: True
```

- 逐個 token loop 算出的表，和一次 `Q @ K.T` 完全相同。
- 只有 `it` 那一列不是 0：本例 W_Q 只有「代名詞」列非零，其他 token 的 q 都是 `[0, 0]`（見 <u>Section 5.3</u>）。

**causal mask：每個 token 只看自己和前面**

decoder 模型裡，分數表右上半（未來的 token）會設成 `-inf`，softmax 之後權重變成 0。實測（÷ √d_k 再 softmax）：

```
The      [1. 0. 0. 0. 0. 0. 0.]
animal   [0.5 0.5 0.  0.  0.  0.  0. ]
crossed  [0.333 0.333 0.333 0.    0.    0.    0.   ]
the      [0.25 0.25 0.25 0.25 0.   0.   0.  ]
street   [0.2 0.2 0.2 0.2 0.2 0.  0. ]
because  [0.167 0.167 0.167 0.167 0.167 0.167 0.   ]
it       [0.012 0.839 0.012 0.012 0.101 0.012 0.012]
```

- 每一列只有對角線以左有權重。
- 前 6 個 token 的分數全是 0，所以在看得到的範圍內平均分配：`animal` 各 0.5、`crossed` 各 0.333。
- `it` 是最後一個 token，mask 不影響它，`animal` 0.839 和 <u>Section 5.5</u> 一樣。

<br/>

> **生成文字時，才是一個 token 一個 token 算**：
>
> - 訓練、讀入 prompt（prefill）時，所有 token 一次算完，如上。
> - 生成新 token（decode）時，每一步只算**新 token** 的 q；前面 token 的 k、v 存在 KV cache 裡直接重用（一般做法，本筆記未實測真實模型）。
> - 實測：只算 `q_it` 一個 q，乘上全部 k，得到 `[0, 6, 0, 0, 3, 0, 0]`，和上面分數表最後一列相同。
>
> > 同一次 attention 裡所有 token 平行算；「一個接一個」的 loop 是跨生成步驟的，每一步只多算一列。

<br/>

> **一個 500 token 的 chunk，每個 token 都要跟其餘 499 個 k 做內積嗎？**
>
> 不一定，要看 token 在第幾個位置。causal mask 下，每個 token 只跟**前面的 token 加上自己**做內積：
>
> | token 位置 | 要跟幾個 k 做內積 |
> |---|---|
> | 第 1 個 | 1 個（只有自己） |
> | 第 250 個 | 250 個 |
> | 第 500 個 | 500 個（前 499 個 + 自己） |
>
> - **k 每個 token 只算一次，大家共用**：500 個 k 由一次 `K = X · W_K` 算出（500 × d_k）；第 250 和第 500 個 token 用的是同一份 K，不會各自重算。
> - **重複的是內積**：500 個 q 各自跟看得到的 k 做內積，共 1 + 2 + … + 500 = 500 × 501 / 2 = 125,250 次。attention 成本隨長度 n² 增長，原因在這裡。
>
> 實測（<u>Section 8</u> Demo 8，500 個隨機 token，逐個 loop 計數）：
>
> ```
> K shape: (500, 2)
>   token 1: 1 dot products
>   token 250: 250 dot products
>   token 500: 500 dot products
> total dot products: 125250 | n(n+1)/2 = 125250
> same as Q @ K.T (masked): True
> ```
>
> - `K shape` 只有一份 500 × 2，loop 裡每個 token 都用它，沒有重算。
> - 最後一行：loop 結果和一次 `Q @ K.T` 在 mask 範圍內完全相同。
>
> - **residual 幾乎不花成本**：它只是 `x + output` 一次逐維相加；成本在前面的內積、softmax、加權平均 V。
> - **以上是 1 個 head、1 個 layer**：每個 head、每個 layer 都用自己的 W_K 重做一次。
> - **decode 時**：前面 token 的 k、v 已在 KV cache，新 token 只算自己的 q、k、v，再跟 cache 裡的 k 做內積。
>
> 例外：RAG 裡把 chunk 轉成 embedding 的 model 很多是 BERT 類 encoder，沒有 causal mask，每個 token 都看全部 500 個（未查證）。
>
> > 一次 attention 的成本在 q · k 內積（約 n² / 2 次），不在算 k，也不在 residual。

---
#### **(2) 同一層的 head 是「同時」做，不是一個接一個**

同一層的所有 head 讀的是**同一份輸入 x**，各自計算、彼此看不到對方的結果，最後才 concat。head 2 不會用到 head 1 的結果。

「一個接一個、後面用前面結果」的是 layer，見 <u>Section 4.8</u>。

---
### 4.3 為什麼要多個 head

一個 head 在每個位置只算出**一組權重**，所以一次只能表達一種「該看誰」的偏好。但一個 token 往往同時需要好幾種資訊。

以 `it` 為例（分工是假設的，為了說明）：

| head | 學到的規則 | `it` 主要看 |
|---|---|---|
| Head 1 | 代名詞 → 找生物名詞 | `animal` |
| Head 2 | 看前一個 token | `because` |
| Head 3 | 找句子的主要動詞 | `crossed` |

只有一個 head 的話，它必須把三種需求混成一組權重，可能每種都做不好。分成多個 head，每個專心做一件事，最後再合併。

> 真實模型的分工是訓練出來的。有些 head 可以解讀（例如 induction head、previous-token head），很多則看不出明確意義。

---
### 4.4 結構

```mermaid
flowchart LR
    X["x（4096 維）"] --> H1["Head 1<br/>W_Q¹ W_K¹ W_V¹"]
    X --> H2["Head 2<br/>W_Q² W_K² W_V²"]
    X --> H3["..."]
    X --> HN["Head 32<br/>W_Q³² W_K³² W_V³²"]
    H1 -->|"128 維"| C["concat（4096 維）"]
    H2 -->|"128 維"| C
    H3 --> C
    HN -->|"128 維"| C
    C --> O["× W_O → 輸出（4096 維）"]
```

- 每個 head 都從完整的 4096 維 `x` 出發，各自輸出 128 維。
- 32 個 128 維接起來剛好是 4096 維，再乘 `W_O` 混合成最後輸出。

---
### 4.5 常見誤解：head 不是把輸入切開

**每個 head 都讀完整的 4096 維輸入。**

```
x (1×4096) · W_Q (4096×128) = q (1×128)
```

W_Q 有 4096 列，所以每個 head 都看得到 x 的全部維度。「head 1 只看第 1–128 維」是錯的理解。

每個 head 做的事，是`從完整的 4096 維裡，投影出自己關心的 128 維`。就像 <u>Section 5</u> 的 W_Q 從 4 維裡只取出「名詞、生物」這 2 維。

**被切成小塊的只有輸出**：

```
head 1 輸出：128 維  → concat 後的第 1–128 維
head 2 輸出：128 維  → 第 129–256 維
...
head 32 輸出：128 維 → 第 3969–4096 維
```

concat 只是把 32 個小結果並排，每個 head 不需要負責 4096 維。

---
### 4.6 為什麼 d_k = d_model / head 數

這是**設計慣例，不是硬性規定**。這樣選有兩個好處：

1. **成本跟一個大 head 差不多**。32 個 4096×128 的 W_Q，參數量是 32 × 4096 × 128 = 4096 × 4096，跟單一個 4096×4096 的 W_Q 一樣。多個 head 的好處等於免費得到。
2. **concat 後剛好等於 d_model**，方便接回 residual connection（`x + attention 輸出` 兩邊維度要相同）。

就算不剛好相等也沒關係，因為後面還有 W_O：

```
concat (1 × h·d_v) · W_O (h·d_v × d_model) = 輸出 (1 × d_model)
```

---
### 4.7 W_O 的作用

concat 只是並排，各 head 的結果還是分開的。**W_O 把它們混合**，所以最終輸出的每一維都可能同時包含多個 head 的資訊。

---
### 4.8 head、layer 的關係

- **head**：一層 attention 裡的其中一組 Q/K/V。
- **layer（層）**：一組 multi-head attention 加上一個 FFN。模型會疊很多層。

| | 關係 | 後面的能用前面的結果嗎 |
|---|---|---|
| 同一層的多個 head | 平行 | 不能，都讀同一份輸入 |
| 不同 layer | 串接 | 能，第 2 層讀第 1 層加工過的輸出 |

「32 層、每層 32 個 head」的模型，總共有 32 × 32 = 1024 個 head，每個都有自己的 W_Q、W_K、W_V。

---
## 5. 完整例子：`it` 找 `animal`

為了好懂，embedding 的每一維代表一個特徵（真實模型不是這樣，見 <u>Section 9</u>）。

---
### 5.1 Embedding

維度：`[名詞, 生物, 代名詞, 其他]`

| token | x |
|---|---|
| The / crossed / the / because | [0, 0, 0, 1] |
| animal | [1, 1, 0, 0] |
| street | [1, 0, 0, 0] |
| it | [0, 0, 1, 0] |

---
### 5.2 三個權重矩陣（手動設計）
 
- **row** = d_model = 4：輸入 x 的所有維度，每一列對應一個特徵 （prod e.x.：4096）
- **column** = d_k = 2：真實模型常設成 `d_model / head 數`（prod e.x.：4096 / 32 = 128）

```python
# 維度：[名詞, 生物, 代名詞, 其他]
# 本例只有 1 個 head，d_k = 2 是手選的，不是 4 / 1

W_Q = [[0, 0],   
       [0, 0],  
       [3, 3],  
       [0, 0]]  

W_K = [[1, 0],   
       [0, 1],   
       [0, 0],   
       [0, 0]]   

W_V = I(4)       # 單位矩陣：原樣傳遞語意
```

<br/>

> **W_Q 代表什麼：**
>
> | | 欄 1：找名詞 | 欄 2：找生物 |
> |---|---|---|
> | 列 1：我是名詞 | 0 | 0 |
> | 列 2：我是生物 | 0 | 0 |
> | 列 3：**我是代名詞** | **3** | **3** |
> | 列 4：我是其他 | 0 | 0 |
>
> **`W_Q[i][j]` 的意思是：「有特徵 i 的 token，對 k 的第 j 維有多想要」。**

<br/>

> **改變第 3 列，規則就變了**（分數與權重的算法見 <u>Section 5.4</u>、<u>Section 5.5</u>）
>
> | W_Q 第 3 列 | 意思 | 分數 animal / street | 權重 animal / street / 其他各 |
> |---|---|---|---|
> | `[1, 1]` | 找名詞和生物（弱） | 2 / 1 | 0.369 / 0.182 / 0.090 |
> | `[3, 3]` | 找名詞和生物（強） | 6 / 3 | 0.839 / 0.101 / 0.012 |
> | `[3, 0]` | 只找名詞 | 3 / 3 | 0.385 / 0.385 / 0.046 |
> | `[0, 3]` | 只找生物 | 3 / 0 | 0.582 / 0.070 / 0.070 |
> | `[3, -3]` | 找名詞，但排斥生物 | 0 / 3 | 0.070 / 0.582 / 0.070 |
>
> 觀察：
>
> - **數字大小 = 強度**。`[1,1]` 和 `[3,3]` 方向一樣，但 3 讓分數差距更大，softmax 之後權重更集中。
> - **只找名詞分不出 animal 和 street**，因為兩者都是名詞。
> - **負數代表排斥**。

<br/>

> **W_K 代表什麼**：
>
> W_K 把每個 token 的 x（4 維）轉成 k（2 維），決定**每個 token 對外公開哪些「可以被找到」的標籤**。
>
> - **列（row）= 輸入特徵**：對應 x 的維度。
> - **欄（column）= k 的維度**：k 的第 1 維代表「名詞」、第 2 維代表「生物」。
>
> | | 欄 1：k 的「名詞」 | 欄 2：k 的「生物」 | 作用 |
> |---|---|---|---|
> | 列 1：名詞 | 1 | 0 | 搬到 k 的第 1 維 |
> | 列 2：生物 | 0 | 1 | 搬到 k 的第 2 維 |
> | 列 3：代名詞 | 0 | 0 | 丟掉 |
> | 列 4：其他 | 0 | 0 | 丟掉 |
>
> - 後兩列全是 0：「代名詞、其他」不會出現在 k 裡，對發問的 q 來說是隱形的。
> - 算出來的 k：animal `[1, 1]`、street `[1, 0]`、it 和其他 `[0, 0]`（算法見 <u>Section 5.3</u>）。
>
> | 矩陣 | 決定什麼 | 本例 |
> |---|---|---|
> | W_Q | 每個 token **想找什麼** | 只有代名詞會發 query：找名詞、找生物 |
> | W_K | 每個 token **能被怎麼找到** | 只公開名詞、生物這兩個標籤 |
>
> > W_Q 是「評分表上列了哪些項目」，W_K 是「履歷上寫了哪些項目」；兩邊的項目要對得上，內積才有意義（反例見 <u>Section 6</u>）。

<br/>

> **`I(4)` 是什麼**：
>
> `I(4)` 是數學記號，不是 Python，代表 **4×4 的單位矩陣（identity matrix）**：主對角線全是 1，其他全是 0。程式碼裡寫成 `np.eye(4)`（見 <u>Section 8</u>）。
>
> ```
> I(4) = [[1, 0, 0, 0],
>         [0, 1, 0, 0],
>         [0, 0, 1, 0],
>         [0, 0, 0, 1]]
> ```
>
> - 任何向量乘上它都不變：`x · I = x`。
>     - 例如 `v_animal = [1, 1, 0, 0] · I = [1, 1, 0, 0]`。
> - 所以本例的 v 就等於 x，<u>Section 5.6</u> 加權平均出來的結果，每一維仍然讀得出「名詞、生物、代名詞、其他」。
> - 這是為了只示範 Q / K 怎麼決定「看誰」。真實模型的 W_V 也是訓練出來的，形狀是 d_model × d_v，不是單位矩陣。
>
> W_V 設成單位矩陣，等於讓每個 token 原封不動地交出自己的 embedding。

---
### 5.3 得到 q、k

```
q_it      = [3, 3]     # 想找：名詞 + 生物
k_animal  = [1, 1]     # 我是名詞，也是生物
k_street  = [1, 0]     # 我是名詞，但不是生物
k_其他     = [0, 0]     # 沒有可比對的標籤
```

<br/>

> **`q_it = [3, 3]` 怎麼算出來**：
>
>- `q_it = x_it · W_Q`
>- 形狀是 **1×4 乘 4×2**，得到 **1×2**。
>
> ```
> x_it = [0, 0, 1, 0]   # [名詞, 生物, 代名詞, 其他]
>
> W_Q  = [[0, 0],       # 名詞列
>         [0, 0],       # 生物列
>         [3, 3],       # 代名詞列
>         [0, 0]]       # 其他列
> ```
>
> **算法** 
>
> ```
> 第 1 格：[0, 0, 1, 0] · [0, 0, 3, 0] = 0×0 + 0×0 + 1×3 + 0×0 = 3
> 第 2 格：[0, 0, 1, 0] · [0, 0, 3, 0] = 0×0 + 0×0 + 1×3 + 0×0 = 3
> q_it = [3, 3]
> ```
>
> W_Q 的每一列是一條規則：「x 有這個特徵時，要發出什麼 query」。x 有哪些特徵，就啟用哪幾條規則再相加（見 <u>Section 5.2</u> 的規則表）。

<br/>

> **k 怎麼算出來**：
>
>- 每個 token 用**自己的 x** 乘上共用的 W_K：`k_animal = x_animal · W_K`。
>
> ```
> x_animal = [1, 1, 0, 0]   # [名詞, 生物, 代名詞, 其他]
> x_street = [1, 0, 0, 0]
> x_其他    = [0, 0, 0, 1]   # The、crossed、the、because
> x_it     = [0, 0, 1, 0]
>
> W_K  = [[1, 0],           # 名詞列 → k 的第 1 維
>         [0, 1],           # 生物列 → k 的第 2 維
>         [0, 0],           # 代名詞列 → 丟掉
>         [0, 0]]           # 其他列 → 丟掉
> ```
>
> **算法**（W_K 第 1 欄 = `[1, 0, 0, 0]`，第 2 欄 = `[0, 1, 0, 0]`）
>
> ```
> # animal
> 第 1 格：[1, 1, 0, 0] · [1, 0, 0, 0] = 1×1 + 1×0 + 0×0 + 0×0 = 1
> 第 2 格：[1, 1, 0, 0] · [0, 1, 0, 0] = 1×0 + 1×1 + 0×0 + 0×0 = 1
> k_animal = [1, 1]
>
> # street
> 第 1 格：[1, 0, 0, 0] · [1, 0, 0, 0] = 1×1 + 0×0 + 0×0 + 0×0 = 1
> 第 2 格：[1, 0, 0, 0] · [0, 1, 0, 0] = 1×0 + 0×1 + 0×0 + 0×0 = 0
> k_street = [1, 0]
>
> # 其他（The、crossed、the、because）
> 第 1 格：[0, 0, 0, 1] · [1, 0, 0, 0] = 0×1 + 0×0 + 0×0 + 1×0 = 0
> 第 2 格：[0, 0, 0, 1] · [0, 1, 0, 0] = 0×0 + 0×1 + 0×0 + 1×0 = 0
> k_其他 = [0, 0]
>
> # it
> 第 1 格：[0, 0, 1, 0] · [1, 0, 0, 0] = 0×1 + 0×0 + 1×0 + 0×0 = 0
> 第 2 格：[0, 0, 1, 0] · [0, 1, 0, 0] = 0×0 + 0×1 + 1×0 + 0×0 = 0
> k_it = [0, 0]
> ```
>
> - 所有 token 共用同一個 W_K，k 不同是因為 x 不同。
> - `it` 自己的 k 是 `[0, 0]`：
>   - 它只有「代名詞」特徵，而 W_K 把這一維丟掉了。
>

---
### 5.4 分數：q_it · k，再 ÷ √d_k

`it` 拿著自己的 `q_it = [3, 3]`，去和句子裡**每一個 token 的 k**（包括 `it` 自己）做內積，得到「這個 token 有多符合我要找的」。

<br/>

> **這裡的 k 是什麼**：
>
> - k 是「每個token 的 x 乘過 W_K 之後的結果」
> - 下表的「k」,每一行就是該 token 的 `k_token`

<br/>

> **k 的每一維代表什麼**：
>
> k 是每個 token 對外公開的「標籤卡」：我身上有哪些**可以被找到**的特徵。每一維的意思由 W_K 決定（見 <u>Section 5.2</u>、<u>Section 5.3</u>）：
>
> ```
> k = [名詞?, 生物?]      # 1 = 有，0 = 沒有
>
> animal   [1, 1]   我是名詞，也是生物
> street   [1, 0]   我是名詞，但不是生物
> The 等   [0, 0]   沒有任何可被找到的標籤
> it       [0, 0]   我只有「代名詞」，但這一維被 W_K 丟掉了
> ```
>
> - q 和 k 的同一維講的是同一件事：
>     - `q_it = [3, 3]`：想找名詞（重要 3 分）、想找生物（重要 3 分）。
>     - `k_animal = [1, 1]`：有名詞、有生物。
> - 內積就是逐維把「想要多少 × 有沒有」加起來，所以 animal 得 6、street 得 3（見下方第 1 步「為什麼用內積」補充裡的「評分表 × 履歷」）。
>
> > q 的第 j 維 = 「我有多想要特徵 j」，k 的第 j 維 = 「我有沒有特徵 j」；兩者意義對得上，內積才有意義（<u>Section 6</u>：換掉 W_K，同一個 q 就找錯東西）。


---
**📌第 1 步：逐個 token 做內積**

`q · k` = 兩個向量逐維相乘再加總：

```
token     k         q_it · k
The       [0, 0]    3×0 + 3×0 = 0
animal    [1, 1]    3×1 + 3×1 = 6   ← 名詞 ✓ 生物 ✓
crossed   [0, 0]    3×0 + 3×0 = 0
the       [0, 0]    3×0 + 3×0 = 0
street    [1, 0]    3×1 + 3×0 = 3   ← 名詞 ✓ 生物 ✗
because   [0, 0]    3×0 + 3×0 = 0
it        [0, 0]    3×0 + 3×0 = 0
```

- `animal` 兩個條件都符合，拿到 6。
- `street` 只符合「名詞」，拿到一半的 3。
- 其他 token 的 k 是 `[0, 0]`，沒有任何可比對的特徵，都是 0。

<br/>

> **為什麼用內積 `q · k` 當分數**：
>
> **分數要做到什麼**
>
> `it` 要給每個 token 打一個分數：「你有多符合我要找的？」
>
> 這個分數需要做到四件事：
> 1. 對方**有**我要的特徵 → 加分
> 2. 對方**沒有** → 不加分
> 3. 我**越想要**某個特徵 → 那一項加得越多
> 4. 對方有我**討厭**的特徵 → 扣分
>
> > 內積用一條公式，同時做到這四件事。

<br/>

> **內積怎麼做到：徵人評分表**
>
> 把 q 想成徵人的**評分表**，k 想成應徵者的**履歷**：
> - q：每一項「有多重要」
> - k：每一項「有沒有」
> - 總分：每一項（重要程度 × 有沒有）再加總
>
> 這個「逐項相乘再加總」就是內積：
>
> ```
> q · k = q[0]×k[0] + q[1]×k[1] + ...
> ```

<br/>

> **用本篇的例子走一次**
>
>`q_it = [3, 3]`，意思是「名詞」重要 3 分、「生物」重要 3 分：
>
> ```
>            名詞        生物
> q_it     = 3           3          ← 評分表
> k_animal = 1           1          ← 履歷：兩項都有
>            3×1    +    3×1   = 6
>
> k_street = 1           0          ← 履歷：只有名詞
>            3×1    +    3×0   = 3
>
> k_The    = 0           0          ← 履歷：都沒有
>            3×0    +    3×0   = 0
> ```
>
> 逐一對照上面的四件事：
> - **要求 1、2（有就加分，沒有不加）**：有的那一項 ×1 計入，沒有的那一項 ×0 消失，所以 animal 6、street 3、The 0。
> - **要求 3（越想要加越多）**：把 q 從 `[1, 1]` 換成 `[3, 3]`，animal 從 2 變 6、street 從 1 變 3，差距從 1 拉大到 3。
> - **要求 4（討厭就扣分）**：q 寫負數就變成扣分。`q = [3, -3]`（找名詞，但排斥生物）時：
>     - animal = 3×1 + (−3)×1 = 0
>     - street = 3×1 + (−3)×0 = 3
>     - 結果反過來偏好 street。
>
> ```
> q          animal   street   The
> [1, 1]     2        1        0
> [3, 3]     6        3        0
> [3, -3]    0        3        0
> ```
>
> - 這三組分數和 <u>Section 5.2</u>「改變第 3 列」那張表一致。
>
> > 內積 = 「我對每個特徵的需求」×「你在每個特徵上有多少」，逐項相乘再加總。

<br/>


---
**📌第 2 步：全部 ÷ √d_k**

d_k 是 q、k 的維度，本例是 2，所以每個分數 ÷ √2 ≈ 1.414：

```
animal  6 ÷ 1.414 = 4.243
street  3 ÷ 1.414 = 2.121
其他    0 ÷ 1.414 = 0
```

> 排名不變，只是整體縮小。縮小是為了讓下一步 softmax 不要太極端，原因見下方補充。

<br/>

> **為什麼要 ÷ √d_k**：
>
> 維度越大，內積的數值越大（每多一維就多加一項）。`數值太大時`，softmax 會變得非常尖銳，幾乎所有`權重都集中在一個 token`，gradient 接近 0，訓練就會卡住。

<br/>

> **為什麼是 √d_k，不是 d_k？** 
>
>- 假設 q、k 的每一維都是平均 0、變異數 1 的獨立隨機數，那麼 q·k 是 d_k 項相加
>
>   - **variance 是 d_k，standard deviation 是 √d_k**。除以標準差，剛好`把分數拉回標準差約 1 的範圍`。

<br/>

---
### 5.5 Softmax → 權重

><u>Section 5.4</u> 的分數（`animal 4.243、street 2.121、其他 0`）不能直接當比例用：
>- 加起來不是 1。
>- 可能有負數（例如排斥時）。

#### 📌softmax 把分數換成**全部為正、加起來等於 1** 的權重：

```
1. 每個分數取 e^x（全部變成正數）
   animal    e^4.243 = 69.616
   street    e^2.121 =  8.339
   其他 5 個  e^0     =  1.0（各）

2. 加總
   69.616 + 8.339 + 1.0 × 5 = 82.956

3. 每個除以總和
   animal    69.616 / 82.956 = 0.839
   street     8.339 / 82.956 = 0.101
   其他        1.0  / 82.956 = 0.012（各）
```

- **e^x 會放大差距**：分數 4.243 對 2.121 只差 2 倍，權重 0.839 對 0.101 卻差約 8 倍，最高分拿走大部分權重。
- **分數 0 的權重不是 0**：其他 5 個 token 各拿 0.012。只有像 <u>Section 4.2</u> 的 causal mask 把分數設成 `-inf`，權重才會是 0。

結果：

| token | 權重 |
|---|---|
| **animal** | **0.839** |
| street | 0.101 |
| 其他 5 個 | 各 0.012 |

> 分數只說誰排第一；softmax 把它變成「每個 token 各拿多少」的比例，<u>Section 5.6</u> 再用這組比例對 v 做加權平均。

---
### 5.6 加權平均 V，加上 residual

加權平均 V：按照 <u>Section 5.5</u> 的權重比例，把每個 token 的 v 混合成一個**新向量**，也就是 `it` 從其他 token 收集到的資訊。

#### **📌第 1 步：每個 token 的 v**

W_V 是單位矩陣（見 <u>Section 5.2</u>），所以 v = x：

```
v_animal = [1, 1, 0, 0]   # [名詞, 生物, 代名詞, 其他]
v_street = [1, 0, 0, 0]
v_it     = [0, 0, 1, 0]
v_其他    = [0, 0, 0, 1]   # The、crossed、the、because
```

---
#### **📌第 2 步：按權重加權平均**

加權平均 = 每個 v 先按權重縮放，再全部相加。

**2A. 每個 token 的 v 乘上自己的權重**（權重來自 <u>Section 5.5</u>）

```
token     權重   ×  v                 =  拿到的部分
                    [名詞, 生物, 代名詞, 其他]
The       0.012  ×  [0, 0, 0, 1]      =  [0,     0,     0,     0.012]
animal    0.839  ×  [1, 1, 0, 0]      =  [0.839, 0.839, 0,     0    ]
crossed   0.012  ×  [0, 0, 0, 1]      =  [0,     0,     0,     0.012]
the       0.012  ×  [0, 0, 0, 1]      =  [0,     0,     0,     0.012]
street    0.101  ×  [1, 0, 0, 0]      =  [0.101, 0,     0,     0    ]
because   0.012  ×  [0, 0, 0, 1]      =  [0,     0,     0,     0.012]
it        0.012  ×  [0, 0, 1, 0]      =  [0,     0,     0.012, 0    ]
```

- 權重越大，那個 token 的 v 保留得越完整
    - animal 的 v 幾乎整個被拿走（× 0.839），其他 token 幾乎被縮成 0（× 0.012）。

**2B. 把所有 token 拿到的部分相加（每一欄由上往下加）**

向量相加 = 同一個位置的數字相加。2A 的結果上下排好，同一個位置就是同一欄：

```
                  名詞    生物    代名詞   其他
The             [0,     0,     0,      0.012]
animal          [0.839, 0.839, 0,      0    ]
crossed         [0,     0,     0,      0.012]
the             [0,     0,     0,      0.012]
street          [0.101, 0,     0,      0    ]
because         [0,     0,     0,      0.012]
it              [0,     0,     0.012,  0    ]
                  ↓       ↓      ↓        ↓     每一欄由上往下加
attention output [0.940, 0.839, 0.012,  0.048]
```

```
名詞   = 0 + 0.839 + 0 + 0 + 0.101 + 0 + 0               = 0.940
生物   = 0 + 0.839 + 0 + 0 + 0     + 0 + 0               = 0.839
代名詞 = 0 + 0     + 0 + 0 + 0     + 0 + 0.012           = 0.012
其他   = 0.012 + 0 + 0.012 + 0.012 + 0 + 0.012 + 0       = 0.048
```

- 句子有幾個 token，就加幾行；真實模型的 context 可能有數千個 token，做法一樣。

- 「名詞」那一維幾乎都來自 animal 和 street；「生物」那一維只來自 animal。

> 權重 0.839 的 animal 主導了結果，所以 attention output 看起來很像 `v_animal = [1, 1, 0, 0]`。

---
#### **📌第 3 步：加上 residual**

residual 是把 attention 的結果**加回**原本的 x，而不是取代 x：

```
x_it                = [0,    0,     1,     0    ]
+ attention output  = [0.94, 0.839, 0.012, 0.048]
= 新的 it           = [0.94, 0.839, 1.012, 0.048]
```

<br/>

> **有 residual 和沒有 residual 的對照**：
>
> ```
>                        名詞    生物    代名詞   其他
> v_animal             = [1,     1,     0,      0    ]   ← 對照用
>
> 沒有 residual
>   新的 it = output   = [0.94,  0.839, 0.012,  0.048]   ← 幾乎就是 animal
>
> 有 residual（x_it 和 output 逐維相加）
>   x_it               = [0,     0,     1,      0    ]
> + output             = [0.94,  0.839, 0.012,  0.048]
> = 新的 it             = [0.94,  0.839, 1.012,  0.048]   ← 仍是代名詞，又帶著 animal 的資訊
>
>   名詞：   0 + 0.94  = 0.94
>   生物：   0 + 0.839 = 0.839
>   代名詞： 1 + 0.012 = 1.012
>   其他：   0 + 0.048 = 0.048
> ```
>
> - **沒有 residual**：「代名詞」那一維的 1 被換成 0.012，整個向量幾乎等於 `v_animal`。
>     - 下一層看到的像是另一個 `animal`，分不出「這裡是一個代名詞，指向 animal」。
> - **有 residual**：「代名詞」保留了原本的 1（1.012），「名詞、生物」又多了 0.94、0.839。
>     - 下一層讀到的是「我是代名詞，而且我指的是一個生物名詞」。
>
> > attention 算出「要補上什麼」，residual 把它加回原本的自己。

<br/>

> **加上 residual 後，`新的 it` 代表什麼**：
>
> **① 它仍然是 `it`，只是多了 animal 的資訊**
>
> 這個向量還在 `it` 的位置上，不會變成 `animal`。逐維看：
>
> | 維度 | 值 | 來源 |
> |---|---|---|
> | 代名詞 | 1.012 | 幾乎全是 `x_it` 原本的 1 |
> | 名詞 | 0.94 | 從 `v_animal` 借來 |
> | 生物 | 0.839 | 從 `v_animal` 借來 |
> | 其他 | 0.048 | 其他 token 混進來的雜訊 |
>
> - 讀起來是：「我是代名詞，而且我指的是一個生物名詞」。
>
>---
> **② 是修改，不是替換**（一般說明，本筆記未實測）
>
> - attention output 是「要補上什麼」，相當於一份修改量（delta）。
>     - 本例的 delta 是 `[0.94, 0.839, 0.012, 0.048]`。
> - residual 把這份修改疊加到原本的 `x_it` 上。
> - 每一層都這樣做：x 是一條貫穿所有 layer 的向量，每層的 attention（和之後的 FFN）只往上加一點東西，不會整個重寫。這條向量常被叫做 **residual stream**。
>     - 下一層會在 `[0.94, 0.839, 1.012, 0.048]` 上再加。
>
>---
> **③ 這個例子沒有展示的部分**
>
> - **數值會越加越大**：本例「代名詞」已經是 1.012，超過 1；層數一多會持續累積。真實模型用 LayerNorm 把尺度拉回來，本筆記省略。
> - **維度在真實模型裡沒有名字**：「名詞、生物、代名詞」是本例手選的；真實模型的 4096 維不能這樣逐維解讀，但「保留自己＋疊加借來的資訊」這個機制相同（推論）。
> - **只知道「像 animal」，不知道「是哪一個 animal」**：句子裡有兩個同類名詞時，`it` 會兩個都混到，見下一個 blockquote。
>
> > 新的 it =「it 自己」+「it 從上下文借來、指向誰的資訊」，也就是 it 在這句話裡的 contextual 表示。

<br/>

> **加上 residual 後，`it` 更像 `animal` 了嗎？**
>
> 用 cosine similarity 量「兩個向量方向有多像」：內積 ÷ 兩個長度相乘。
> - 1 = 方向完全相同，0 = 完全沒有共同特徵。
> - 和內積不同，它不受向量長短影響。
>
> 實測（<u>Section 8</u> Demo 9）：
>
> | `it` 的向量 | 和 `animal` | 和 `street` | 和 `because` |
> |---|---|---|---|
> | 原本的 `x_it` `[0, 0, 1, 0]` | 0.000 | 0.000 | 0.000 |
> | 只有 output，沒有 residual | 0.998 | 0.745 | 0.038 |
> | `x_it + output`（有 residual） | **0.778** | 0.581 | 0.030 |
>
> 有 residual 那一列的算法（`x_animal = [1, 1, 0, 0]`、`x_street = [1, 0, 0, 0]`，數值取 3 位小數）：
>
> ```
> 新的 it = [0.94, 0.839, 1.012, 0.048]
>
> |新的 it| = √(0.94² + 0.839² + 1.012² + 0.048²)
>          = √(0.884 + 0.704 + 1.024 + 0.002) = √2.614 = 1.617
>
> 和 animal：
>   內積       = [0.94, 0.839, 1.012, 0.048] · [1, 1, 0, 0] = 0.94×1 + 0.839×1 + 1.012×0 + 0.048×0 = 1.779
>   |x_animal| = √(1² + 1² + 0² + 0²) = √2 = 1.414
>   cos        = 1.779 ÷ (1.617 × 1.414) = 1.779 ÷ 2.286 = 0.778
>
> 和 street：
>   內積       = [0.94, 0.839, 1.012, 0.048] · [1, 0, 0, 0] = 0.94×1 + 0.839×0 + 1.012×0 + 0.048×0 = 0.94
>   |x_street| = √(1² + 0² + 0² + 0²) = 1
>   cos        = 0.94 ÷ (1.617 × 1) = 0.581
> ```
>
> - **從 0 升到 0.778**：原本 `it` 和 `animal` 沒有共同特徵；多了「名詞、生物」之後變得很像 `animal`。
> - **比沒有 residual 的 0.998 低**：差在「代名詞」保留了 1.012，`it` 沒有被 `animal` 取代。
> - **`street` 也升到 0.581**：它和 `animal` 共有「名詞」一維；但 `it` 多拿了「生物」（0.839），所以更偏向 `animal`。
>
> 真實模型的 hidden state 也被觀察到會帶上指代對象的資訊，但和 `animal` 的 cosine similarity 會升多少，本筆記沒有實測（推論）。
>
> > 有 residual 的 `it`：像 `animal`，但仍然是 `it`。

<br/>

> **`it` 知道指的是「哪一個」animal 嗎？**
>
> attention 搬過來的是 v 的**內容**，不是一個指向原 token 的**連結**。本例的 v 只有「名詞、生物」這類特徵，沒有任何一維代表「animal 這個字」或「第 2 個位置」。
>
> 實測（<u>Section 8</u> Demo 7）：把 `street` 換成 `dog`，x 和 animal 一樣是 `[1, 1, 0, 0]`：
>
> ```
> 句子：The animal chased the dog because it
>
>   w_The      = 0.007
>   w_animal   = 0.483
>   w_chased   = 0.007
>   w_the      = 0.007
>   w_dog      = 0.483
>   w_because  = 0.007
>   w_it       = 0.007
> v_animal == v_dog: True
> x_it + output = [0.965 0.965 1.007 0.028]
> ```
>
> - `animal` 和 `dog` 的 k、v 完全相同，所以權重平分（各 0.483）。
> - 新的 `it` 只代表「一個指向生物名詞的代名詞」，看不出是 animal 還是 dog。
>
> 真實模型（一般說明，本筆記未查證）：
> - v 有數千維，可以帶著這個字特有的語意，也可以帶位置資訊（positional embedding、RoPE），所以 `it` 拿到的內容會更接近「那一個」字。
> - 但結果仍是多個 v 按比例混合的向量，沒有「指向第 N 個 token」的欄位；能不能分辨，取決於 v 編碼得夠不夠細，以及後面幾層、其他 head 的處理。
>
> > v 越細，`it` 越能「知道」是哪一個；玩具例子的 v 只有 2 個有用特徵，所以只知道「一個生物名詞」。

---
## 6. q 的意義來自 W_K

`q_it = [3, 3]` 單獨存在時沒有意義。展開內積：

```
score = q_it · k
      = 3 × k[0] + 3 × k[1]
      = 3 × (是名詞) + 3 × (是生物)    ← 只有在 W_K 這樣設計時才成立
```

**q 的每一維，是對 k 對應維度的「加分權重」。** 而 k 的每一維代表什麼，是 W_K 決定的。

---
### 6.1 反例：同一個 q，換掉 W_K

把 W_K 第 2 欄改成讀「其他」，不讀「生物」：

```python
W_K_bad = [[1, 0],   # 名詞 → k 的第 1 維
           [0, 0],
           [0, 0],
           [0, 1]]   # 其他 → k 的第 2 維
```

| token | k | score | 權重 |
|---|---|---|---|
| animal | [1, 0] | 3 | 0.163 |
| street | [1, 0] | 3 | 0.163 |
| The / crossed / the / because | [0, 1] | 3 | 0.163 |
| it | [0, 0] | 0 | 0.020 |

`q_it` 完全一樣，但現在**分不出 animal 和其他字**了。

結論：「q 在找什麼」不寫在 q 本身，而是寫在 **W_Q 和 W_K 的搭配關係**裡。

---
## 7. W_Q 是怎麼被定下來的

前面的 W_Q 是手動設計的。真實模型中，所有權重都從隨機值開始，靠訓練慢慢調整。

---
### 7.1 實驗：用 gradient descent 學 W_Q

設定：

- W_K 固定為 <u>Section 5</u> 的設計，只訓練 W_Q。
- W_Q 從 `N(0, 0.1)` 隨機初始化（seed 0）。
- loss = `-log(w_animal)`，learning rate 0.5，訓練 200 步。

> ⚠️ 這是簡化版。真實模型不會直接被告知「要看 animal」，唯一的目標是預測下一個 token。attention 該看誰，是模型為了預測更準而自己學會的。

| step | loss | w_animal | w_street | W_Q 第 3 列 |
|---|---|---|---|---|
| 0 | 1.951 | 0.142 | 0.139 | [-0.054, 0.036] |
| 1 | 1.648 | 0.192 | 0.151 | [0.201, 0.339] |
| 5 | 0.848 | 0.428 | 0.164 | [0.991, 1.357] |
| 20 | 0.208 | 0.812 | 0.088 | [2.107, 3.139] |
| 50 | 0.077 | 0.926 | 0.042 | [2.694, 4.366] |
| 200 | 0.018 | **0.982** | 0.013 | **[3.359, 6.171]** |

一開始 `it` 對每個 token 都差不多（約 0.14），訓練後把 98% 注意力放在 `animal`。

---
### 7.2 gradient 每一步做了什麼

```mermaid
flowchart TD
    A["算出目前權重 w"] --> B["誤差 dS = w − one_hot(animal)<br/>animal 格為負，其他格為正"]
    B --> C["dq = dS · K / √d_k"]
    C --> D["dW_Q = xᵀ · dq"]
    D --> E["W_Q −= lr × dW_Q"]
    E --> A
```

1. step 0 時，`dq = [-0.509, -0.607]`。
2. 更新是 `W_Q -= lr × dq`，所以 q 往 **+名詞、+生物** 移動，也就是往 `k_animal = [1, 1]` 的方向靠近。
3. **只有第 3 列會被更新**：`dW_Q = xᵀ · dq`，而 `x_it = [0, 0, 1, 0]` 只有第 3 維非零。實驗中其他三列在訓練後確實保持初始值不變。

---
### 7.3 「生物」比「名詞」長得更大

最後第 3 列是 `[3.36, 6.17]`，生物那一維大約是名詞的兩倍：

- `animal` 和 `street` **都是名詞**。加強「找名詞」會同時提高兩者的分數，對區分它們幫助有限。
- **只有 `animal` 是生物**。加強「找生物」才能真正把兩者分開。

gradient 自動把力氣放在「最能區分答案」的特徵上。手動設計的 `[3, 3]` 能用，但訓練出來的版本更有效率。

---
### 7.4 放大到真實模型

```
隨機初始化所有權重（W_Q、W_K、W_V、W_O、FFN ...）
重複數兆個 token：
    forward ：算出下一個 token 的預測
    loss    ：跟真正的下一個 token 比較（cross-entropy）
    backward：算出每個權重的 gradient
    update  ：每個權重微調一點點
```

W_Q 和 W_K **同時被訓練**，所以 q 和 k 的每一維代表什麼，也是一起被學出來的。

---
## 8. 完整程式碼

本筆記所有數字都來自這個 script。

```python
import numpy as np

np.set_printoptions(precision=3, suppress=True)

tokens = ["The", "animal", "crossed", "the", "street", "because", "it"]
# 維度：[名詞, 生物, 代名詞, 其他]
X = np.array([
    [0, 0, 0, 1],  # The
    [1, 1, 0, 0],  # animal
    [0, 0, 0, 1],  # crossed
    [0, 0, 0, 1],  # the
    [1, 0, 0, 0],  # street
    [0, 0, 0, 1],  # because
    [0, 0, 1, 0],  # it
], dtype=float)
IT = tokens.index("it")


def softmax(s):
    e = np.exp(s - s.max())  # 減掉最大值，避免 overflow
    return e / e.sum()


def attend(W_Q, W_K, W_V, i=IT):
    Q, K, V = X @ W_Q, X @ W_K, X @ W_V
    scores = Q[i] @ K.T                  # q_i 跟每個 k 做內積
    scaled = scores / np.sqrt(K.shape[1])  # ÷ √d_k
    w = softmax(scaled)
    return Q, K, scores, scaled, w, w @ V  # 最後一項：加權平均 v


W_Q = np.array([[0, 0], [0, 0], [3, 3], [0, 0]], dtype=float)  # 代名詞 → 找名詞 + 生物
W_K = np.array([[1, 0], [0, 1], [0, 0], [0, 0]], dtype=float)  # 標示名詞 / 生物
W_V = np.eye(4)                                                 # 原樣傳遞

# --- Demo 1：forward ---
Q, K, scores, scaled, w, out = attend(W_Q, W_K, W_V)
print("q_it =", Q[IT])
print("raw scores    =", scores)
print("scaled scores =", scaled)
for t, wi in zip(tokens, w):
    print(f"  w_{t:<8} = {wi:.3f}")
print("x_it + output =", X[IT] + out)

# --- Demo 3：改變 W_Q 第 3 列 ---
for row in ([1, 1], [3, 3], [3, 0], [0, 3], [3, -3]):
    Wq = W_Q.copy(); Wq[2] = row
    _, _, s, _, w, _ = attend(Wq, W_K, W_V)
    print(f"row3={row!s:<8} animal={s[1]:+.0f} street={s[4]:+.0f}"
          f" | w animal={w[1]:.3f} street={w[4]:.3f} other={w[0]:.3f}")

# --- Demo 4：同一個 q，換掉 W_K ---
W_K_bad = np.array([[1, 0], [0, 0], [0, 0], [0, 1]], dtype=float)
_, Kb, s, _, w, _ = attend(W_Q, W_K_bad, W_V)
for t, k, si, wi in zip(tokens, Kb, s, w):
    print(f"{t:<8} k={k} score={si:.0f} w={wi:.3f}")

# --- Demo 5：用 gradient descent 學 W_Q ---
rng = np.random.default_rng(0)
Wq = rng.normal(0, 0.1, (4, 2))
init = Wq.copy()
target, lr = tokens.index("animal"), 0.5
for step in range(201):
    _, _, _, _, w, _ = attend(Wq, W_K, W_V)
    loss = -np.log(w[target])
    if step in (0, 1, 5, 20, 50, 200):
        print(f"step {step:3d} loss={loss:.3f} w_animal={w[target]:.3f} W_Q[2]={Wq[2]}")
    dS = w.copy(); dS[target] -= 1        # softmax + cross-entropy 的 gradient
    dq = dS @ K / np.sqrt(K.shape[1])     # 傳回 q
    Wq -= lr * np.outer(X[IT], dq)        # 傳回 W_Q：只有 x 非零的列會動
print("只有第 3 列改變：", np.allclose(np.delete(Wq, 2, 0), np.delete(init, 2, 0)))

# --- Demo 6：一次算完所有 token + causal mask ---
S = Q @ K.T                                         # 7×7 分數表，第 i 列 = token i 的 q 對所有 k
S_loop = np.array([Q[i] @ K.T for i in range(len(tokens))])
print("Q @ K.T =\n", S)
print("same as loop:", np.allclose(S, S_loop))
mask = np.triu(np.ones_like(S, dtype=bool), k=1)    # 右上半 = 未來的 token
S_masked = np.where(mask, -np.inf, S / np.sqrt(K.shape[1]))
for t, row in zip(tokens, S_masked):
    print(f"{t:<8}", softmax(row))
# decode：新 token 只算自己的 q，前面 token 的 k 來自 KV cache
q_new = X[IT] @ W_Q
print("decode row =", q_new @ K.T, "same as last row:", np.allclose(q_new @ K.T, S[IT]))

# --- Demo 7：兩個特徵相同的生物名詞，it 分不出是哪一個 ---
tokens2 = ["The", "animal", "chased", "the", "dog", "because", "it"]
X2 = X.copy()
X2[4] = [1, 1, 0, 0]                                # dog：和 animal 一樣是名詞 + 生物
Q2, K2, V2 = X2 @ W_Q, X2 @ W_K, X2 @ W_V
w2 = softmax(Q2[IT] @ K2.T / np.sqrt(K2.shape[1]))
for t, wi in zip(tokens2, w2):
    print(f"  w_{t:<8} = {wi:.3f}")
print("v_animal == v_dog:", np.allclose(V2[1], V2[4]))
print("x_it + output =", X2[IT] + w2 @ V2)

# --- Demo 8：500 token 的 chunk，causal mask 下要做幾次 q · k ---
n = 500
rng = np.random.default_rng(0)
X8 = rng.normal(size=(n, 4))                        # 500 個隨機 token，d_model = 4
Q8, K8 = X8 @ W_Q, X8 @ W_K                         # K 只算一次：500 × d_k
print("K shape:", K8.shape)

dots = np.zeros(n, dtype=int)                       # 每個 token 做了幾次內積
rows = np.zeros((n, n))
for i in range(n):                                  # token i 只看位置 0..i（自己 + 前面）
    for j in range(i + 1):
        rows[i, j] = Q8[i] @ K8[j]                  # 每個 token 共用同一份 K8
        dots[i] += 1
for pos in (1, 250, 500):
    print(f"  token {pos}: {dots[pos - 1]} dot products")
print("total dot products:", dots.sum(), "| n(n+1)/2 =", n * (n + 1) // 2)

mask = np.tril(np.ones((n, n), dtype=bool))         # causal mask：對角線以左為 True
print("same as Q @ K.T (masked):", np.allclose(rows[mask], (Q8 @ K8.T)[mask]))

# --- Demo 9：加上 residual 後，it 和各 token 的 cosine similarity ---
def cos(a, b):
    return a @ b / (np.linalg.norm(a) * np.linalg.norm(b))


for name, vec in [("x_it (before)", X[IT]),
                  ("output only (no residual)", out),
                  ("x_it + output", X[IT] + out)]:
    print(f"{name:<26} animal={cos(vec, X[1]):.3f}  street={cos(vec, X[4]):.3f}  because={cos(vec, X[5]):.3f}")
```

---
## 9. 玩具例子與真實模型的差距

| | 本筆記 | 真實模型 |
|---|---|---|
| embedding 維度 | 4，每維有明確意思 | 數千維，意義分散在多維的組合裡 |
| 權重來源 | 手動設計，或只訓練 W_Q | 全部從隨機開始，一起訓練 |
| 訓練目標 | 直接要求「看 animal」 | 只有「預測下一個 token」 |
| head 數 | 1 | 每層數十個，各自學不同關係 |
| 層數 | 1 | 數十層，後面的層讀前面加工過的表示 |
| 可解讀性 | 一格一格看得懂 | 單看某一格看不出規則，需要 mechanistic interpretability 研究 |

---
## Self-Test

**Q1. Q、K、V 各自的角色是什麼？為什麼 K 和 V 要分開？**

<details>
<summary>答案</summary>

Q 代表「我要找什麼」，K 代表「我能被怎麼比對」，V 代表「被選中時交出的內容」。分開是因為「憑什麼判斷相關」和「要傳什麼內容」是兩回事。共用同一個 vector 的話，兩種需求會互相牽制。

</details>

**Q2. `x_it = [0, 0, 1, 0]`，`W_Q` 第 3 列是 `[3, 3]`，其他列全為 0。`q_it` 是多少？為什麼可以不做完整的矩陣乘法就知道答案？**

<details>
<summary>答案</summary>

`q_it = [3, 3]`。x 乘矩陣等於用 x 的元素當權重，把矩陣各列加起來。x 只有第 3 維是 1，所以結果就是 W_Q 的第 3 列。

</details>

**Q3. 為什麼說「`q_it = [3, 3]` 單獨存在時沒有意義」？**

<details>
<summary>答案</summary>

q 的每一維是對 k 對應維度的加分權重，而 k 的每一維代表什麼是 W_K 決定的。同一個 q，換一個 W_K，找的東西就完全不同（<u>Section 6.1</u> 的反例中，它變得分不出 animal 和其他字）。

</details>

**Q4. W_Q 第 3 列從 `[3, 3]` 改成 `[3, 0]`，`animal` 和 `street` 的權重會怎樣？**

<details>
<summary>答案</summary>

兩者都會是 0.385，分不出來。因為 `[3, 0]` 只找名詞，而 animal 和 street 都是名詞，分數都是 3。

</details>

**Q5. W_Q、W_K、W_V 的形狀有什麼限制？**

<details>
<summary>答案</summary>

三者的列數都必須等於 d_model。W_Q 和 W_K 的欄數（d_k）必須相同，因為 q·k 要做內積。W_V 的欄數（d_v）可以不同。

</details>

**Q6. 為什麼要除以 √d_k？**

<details>
<summary>答案</summary>

維度越大，內積數值越大。數值太大時 softmax 會變得太尖銳，gradient 接近 0，訓練會卡住。除以 √d_k 可以把數值拉回合理範圍。

</details>

**Q7. 在 <u>Section 7</u> 的訓練實驗中，為什麼只有 W_Q 的第 3 列被更新？**

<details>
<summary>答案</summary>

`dW_Q = xᵀ · dq`，W_Q 第 i 列的 gradient 等於 `x[i] × dq`。`x_it` 只有第 3 維非零，所以只有第 3 列有 gradient。

</details>

**Q8. 訓練後 W_Q 第 3 列變成 `[3.36, 6.17]`，「生物」那一維比「名詞」大很多。為什麼？**

<details>
<summary>答案</summary>

animal 和 street 都是名詞，加強「找名詞」會同時提高兩者分數，對區分幫助有限。只有 animal 是生物，所以加強「找生物」最能降低 loss。gradient 會自動把力氣放在最能區分答案的特徵上。

</details>

**Q9. 真實模型的 W_Q 是怎麼決定的？跟本筆記的訓練實驗有什麼不同？**

<details>
<summary>答案</summary>

從隨機值開始，跟 W_K、W_V、FFN 等所有權重一起，用「預測下一個 token」的 loss 透過 backpropagation 訓練出來。本筆記的實驗固定了 W_K，而且直接用「要看 animal」當目標，這在真實訓練中並不存在。

</details>

**Q10. 為什麼除以 √d_k，而不是除以 d_k？**

<details>
<summary>答案</summary>

若 q、k 每一維是獨立、平均 0、變異數 1 的隨機數，q·k 的變異數是 d_k，標準差是 √d_k。除以 √d_k 剛好讓標準差回到約 1。除以 d_k 會縮得太多，d_k 越大分數越接近 0，softmax 會接近平均分配（d_k = 128 時實測最大權重只有 0.138）。

</details>

**Q11. 一個 head 是什麼？為什麼一層要有多個 head？**

<details>
<summary>答案</summary>

一個 head 是一組獨立的 W_Q、W_K、W_V，完整跑一次 attention。一個 head 在每個位置只能算出一組權重，只能表達一種「該看誰」的偏好。多個 head 可以同時學不同的關係（指代、前一個 token、語法等），最後由 W_O 合併。

</details>

**Q12. 同一層裡，head 2 能不能用到 head 1 的結果？一個 head 做一次 attention，是只算一個 token 嗎？**

<details>
<summary>答案</summary>

不能。同一層的 head 平行計算，都讀同一份輸入，最後才 concat。會用到前面結果的是下一個 layer。一個 head 做一次 attention 會同時幫所有 token 算，`Q · Kᵀ` 是一張 n×n 的分數表，每一列是一個 token 的權重。

</details>

**Q13. d_model = 4096、32 個 head。head 1 是不是只看輸入的第 1–128 維？**

<details>
<summary>答案</summary>

不是。每個 head 的 W_Q 都是 4096×128，會讀完整的 4096 維輸入，再投影成自己的 128 維。被切成 128 維小塊的只有輸出，32 個輸出 concat 起來才是 4096 維。

</details>

**Q14. 為什麼常把 d_k 設成 d_model / head 數？這是必須的嗎？**

<details>
<summary>答案</summary>

不是必須的。好處有兩個：參數量和計算量跟單一個大 head 一樣（32 × 4096 × 128 = 4096 × 4096），以及 concat 後剛好等於 d_model，方便接 residual。不相等時，W_O 一樣能把 concat 結果轉回 d_model。

</details>