# 00 · Mental Model（心智模型）

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** 無 — 先讀這一篇。

---

## 必須先拋棄的誤解

CLAUDE.md **不是** system prompt。

它的內容是以一則 **user message** 的形式，接在 system prompt **之後**送進去的。Claude 會讀
它、也會盡量遵守，但沒有任何機制強制執行。這一個事實就解釋了大部分「奇怪行為」的來源；也
就是說，「把規則寫進 CLAUDE.md，Claude 就**一定**得照做」這句話，在機制層面上是錯的。

第二個誤解：以為各層級構成一條 **precedence chain**（優先權鏈），越具體的檔案會 override
（覆蓋）越廣泛的檔案。並不會。所有被找到的檔案都是被 **concatenate**（串接）進 context，
不會被過濾、也不會被取代。如果 user 層寫「2-space indent」、project 層寫「4-space indent」，
兩句話會同時存在於 context window 裡，Claude 只是從中挑一個 — 通常（但不保證）是最後讀到
的那個。

> 兩條規則互相矛盾時，Claude 可能會任意挑一條。Load order 只是一種 **soft weighting**（軟性
> 加權），不是解衝突的規則。**不要依賴它來設計**，該做的是把矛盾刪掉。

---

## 三條必須分開看的軸線

幾乎每一個「為什麼 Claude 不理我的規則？」，實際上都是這三者之一，而三者的除錯手法完全不同。

| 軸線 | 要問的問題 | 對應筆記 |
| --- | --- | --- |
| **What loads**（載入什麼） | 這個檔案到底有沒有進到 context window？ | `02`、`03`、`04` |
| **When it loads**（何時載入） | 啟動時載入，還是讀到檔案才載入？`/compact` 後還在嗎？ | `01`、`06` |
| **Whether it's obeyed**（是否被遵守） | 寫得夠明確嗎？有沒有互相矛盾？機制選對了嗎？ | `07` |

把這三者混為一談，是浪費除錯時間的根源。「規則根本沒載入」和「規則載入了但寫得太模糊」會
產生**完全相同的症狀**，但修法完全不同。

因此診斷順序永遠是：**有沒有載入 → 有沒有及時載入 → 是否可被遵守**。絕對不要從第三步開始。

---

## 兩套 memory 系統

跨 session 保留下來的東西有兩套，務必分清楚：

|  | **CLAUDE.md files** | **Auto memory** |
| --- | --- | --- |
| 誰寫的 | 你 | Claude |
| 內容 | 指令、規則、規範 | Claude 自己歸納出的心得 |
| 範圍 | Project / user / org | 以 git repository 為單位 |
| 載入 | 每個 session，完整載入 | 每個 session，前 200 行或 25KB |
| 對應筆記 | `01`–`04` | `05` |

兩者都在對話開始時載入。兩者都是 **context**，不是 configuration。

---

## 機制階梯（The mechanism ladder）

當你想要某個行為 X 時，選**能達成目的、但最弱**的那個機制：

```
CLAUDE.md / rules   →  guidance（引導）。Claude 讀到，通常會照做。
skills              →  guidance，但改成按需載入而非永遠載入。
hooks               →  在固定生命週期事件執行的 shell command。一定會跑。
permissions.deny    →  硬性阻擋，由 client 強制執行。
```

Guidance 便宜又有彈性，但是機率性的；enforcement 僵硬但確定。多數人在該用 hook 的時候，
伸手去改了 CLAUDE.md。詳見 `07`。

---

## Verify（動手驗證）

現在還沒有東西要跑，但請**先養成這個習慣**，再去看後面的細節：

```
/context
```

看 **Memory files** 那一段。那份清單就是「什麼被載入了」的 ground truth。這個資料夾裡其餘
所有筆記，某種意義上都只是在解釋「為什麼那份清單長這樣」。

---

## Next

`01-resolution-walk.md` — 產生那份清單的演算法。
