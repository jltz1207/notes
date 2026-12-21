---
title: Eval set 是什麼
aliases: [eval set, evaluation set, 評估集, golden dataset]
tags: [ai, evaluation, eval-set]
created: 2026-12-21
related:
  - "[[02-building]]"
  - "[[00-evaluation-and-metrics]]"
---
# Eval set 是什麼

> [!summary] TL;DR
> - **Eval set = 一組固定的考題**，每題有「輸入」和「期望結果」。
> - 每次改 prompt、模型或檢索方式，都用同一組考題重跑，才能比較前後。
> - 不要只看總分。實測中總分由 6/12 升到 11/12，但有一條原本對的 case 被改壞了。

> [!info] 查證
> - 查證日期：2026-12-21；Python 3.14.2，只用標準庫。
> - 被測系統是關鍵字規則寫成的分類器，**不是 LLM**，所以每次結果都一樣。考題是為示範而編寫的，不是真實客服資料。
> - 換成 LLM，eval set 的用法相同，但輸出可能每次不同（<u>Section 4</u>）。

---
## 1. 改完之後，怎麼知道有沒有變好？

例子：一個客服分類器，把客人的訊息分成 `refund`、`login`、`shipping`。

- v1 看不懂「衣服有破洞，可以退錢嗎？」，因為規則只認得「退款」。
- 於是 v2 把規則放寬成「有『退』字就是 `refund`」。
- 手動再試一次，對了。

但「包裹被**退**回寄件人了，怎麼辦？」本來分對，現在變成 `refund`。

> 手動試，只會試到你正在修的那一句，看不到被你弄壞的那一句。

---
## 2. 把考題固定下來

**Eval set** 就是把這些句子連同正確答案存起來：

```jsonl
{"input": "衣服有破洞，可以退錢嗎？", "expected": "refund"}
{"input": "登入後找不到退款按鈕", "expected": "refund"}
{"input": "包裹被退回寄件人了，怎麼辦？", "expected": "shipping"}
```

- 一行是一個 **case（考題）**。
- `input`：交給系統的東西。
- `expected`：怎樣才算對。

跑一次 eval 需要三樣東西：

| 部分 | 回答的問題 | 本例 |
| :-- | :-- | :-- |
| Eval set | 考什麼？ | 12 句客人訊息 + 正確分類 |
| Grader（評分方式） | 怎樣算對？ | 輸出和 `expected` 完全相同 |
| Metric（指標） | 怎樣總結成數字？ | accuracy：答對幾條 / 全部幾條 |

---
## 3. 實測：總分上升，仍然弄壞了一條

```python
DEV = [
    ("我要退款", "refund"),
    ("衣服有破洞，可以退錢嗎？", "refund"),
    ("訂單取消了，錢什麼時候退回來？", "refund"),
    ("登入後找不到退款按鈕", "refund"),
    ("忘記密碼", "login"),
    ("登入一直顯示錯誤", "login"),
    ("收不到驗證碼", "login"),
    ("帳號被鎖住了", "login"),
    ("包裹被退回寄件人了，怎麼辦？", "shipping"),
    ("已經等了一星期還沒收到貨", "shipping"),
    ("可以改送貨地址嗎？", "shipping"),
    ("物流顯示已送達，但我沒收到", "shipping"),
]
# 由上到下比對，第一條符合的規則生效
V1 = [("login", ["登入", "密碼"]), ("refund", ["退款"]), ("shipping", ["包裹", "送貨", "物流"])]
V2 = [("refund", ["退"]), ("login", ["登入", "密碼", "驗證碼", "帳號"]), ("shipping", ["包裹", "送貨", "物流", "沒收到"])]

def classify(rules, text):
    return next((label for label, words in rules if any(w in text for w in words)), "other")

def evaluate(rules, cases):
    return [classify(rules, text) == expected for text, expected in cases]

r1, r2 = evaluate(V1, DEV), evaluate(V2, DEV)
print(f"v1 {sum(r1)}/{len(DEV)}   v2 {sum(r2)}/{len(DEV)}")
for (text, expected), before, after in zip(DEV, r1, r2):
    if before != after:
        print("fixed " if after else "BROKEN", expected, text, "->", classify(V2, text))
```

輸出（實測）：

```text
v1 6/12   v2 11/12
fixed  refund 衣服有破洞，可以退錢嗎？ -> refund
fixed  refund 訂單取消了，錢什麼時候退回來？ -> refund
fixed  refund 登入後找不到退款按鈕 -> refund
fixed  login 收不到驗證碼 -> login
fixed  login 帳號被鎖住了 -> login
BROKEN shipping 包裹被退回寄件人了，怎麼辦？ -> refund
fixed  shipping 已經等了一星期還沒收到貨 -> shipping
```

```mermaid
flowchart LR
    E["同一份 eval set<br>12 條"] --> A["v1：6/12"]
    E --> B["v2：11/12"]
    A --> D["逐條比較"]
    B --> D
    D --> F["修好 6 條<br>例：可以退錢嗎"]
    D --> G["弄壞 1 條<br>包裹被退回寄件人"]
```

- 弄壞原本正確的行為，叫 **regression（退化）**。
- 總分只說「多對 5 條」，逐條比較才看得到是「修好 6 條、弄壞 1 條」。

> 看總分決定方向，看逐條差異決定能不能上線。

---
## 4. 換成 LLM 時有什麼不同

以下是一般做法，本篇未實測：

- **輸出可能每次不同**：同一條 case 跑幾次，看答對的比例。
- **答案不只一種寫法**：自由文字不能用「完全相同」評分，要換 grader（[02-building.md](02-building.md) <u>Section 3</u>）。
- **先看判錯的原始輸出**：可能是評分錯，不是模型錯。實例見 [04-long-context-quality.md](../context-engineering/01-fundamentals/04-long-context-quality.md)。

---
## 5. 容易混淆的詞

| 名稱 | 用途 | 和 eval set 的分別 |
| :-- | :-- | :-- |
| Training set | 讓模型學習 | Eval set 只用來考，不能拿去訓練 |
| Few-shot examples | 放進 prompt 做示範 | 考題放進 prompt，等於洩漏答案 |
| Benchmark | 公開的共同考題，比較不同模型 | Eval set 考的是**你的任務** |
| Unit test | 檢查程式，通常要全部通過 | Eval 通常看通過率，未必要求 100% |

> **Golden dataset** 通常指答案經人工確認過的 eval set。各團隊用法不一，看到時先問清楚定義。
