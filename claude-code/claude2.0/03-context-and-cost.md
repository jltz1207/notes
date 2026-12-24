---
title: Claude 2.0 — Context 用量面板、/advisor、/insights
aliases: [context panel, 背景資訊, advisor, insights, context usage]
concept: claude2.0
topic: context-and-cost
tags: [claude-code, desktop-app, claude2.0, context, cost]
created: 2026-11-30
related: ["[[claude-code/claude2.0/00-overview]]", "[[00-prompt-cache-invalidation]]", "[[01-compaction-threshold]]", "[[04-slash-commands-and-mods]]"]
---

# Context 用量與省 token：面板、`/advisor`、`/insights`

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Claude Code CLI 2.1.332、Python 3.14.2（統計 transcript）
> - 來源縮寫見 [00-overview.md](00-overview.md)：影片 A、影片 B、官方文件。

> [!summary] TL;DR
> - Desktop 的 session 詳情面板有 **Context** 卡片，顯示 context window 用了幾 %；`/context` 在對話裡列出各類別用了多少（官方文件）。
> - 影片 B 的畫面：100 萬 token 的 context window，一開對話就用了 10 萬，拆成 messages、MCP tools、skills、custom agents 等類別。
> - `/advisor`（平常用便宜的 model，難題才換強的）和 `/insights`（使用報告）只有影片 B 講，讀過的官方文件都沒寫。
> - 實測：本機 transcript 用過 `/context` 17 次，`/advisor`、`/insights` 都沒用過；但有 12,140 行帶著 `advisorModel` 欄位，值都是 `claude-opus-5-5`。

---
## 1. 為什麼要看 context 用量

### 1.1 問題：不知道什麼時候快滿

> 這個 session 還能撐多久？什麼時候該總結、開新的？

- Context 滿了，Claude 會自動總結對話再繼續（官方文件）；總結會丟掉細節，見 [../2_context-and-cost/01-compaction-threshold.md](../2_context-and-cost/01-compaction-threshold.md)。
- 影片 B：以前看不到每一項用了多少 token，現在可以在快到上限前，自己決定做總結、`/clear` 或開新的 session。

---
## 2. Context 用量面板

### 2.1 圖解：影片 B 畫面上的數字

```mermaid
pie title "影片 B：開新對話時的 context（示意，只知道總數）"
    "已使用：約 10 萬 token" : 10
    "剩餘：約 90 萬 token" : 90
```

- 數字引自影片 B：model 是 Opus 5.5，window 是 100 萬 token，開對話時已用 10 萬。
- 影片列出的類別有 messages、MCP tools、skills、custom agents，但沒有念出每一類的數字，所以圖裡只能畫總數。

---
### 2.2 在哪裡看

| 位置 | 顯示什麼 | 來源 |
|---|---|---|
| session 詳情面板的 **Context** 卡片 | 標題列顯示用了幾 % | 官方文件 |
| model 選單旁的用量圓環（舊版面） | 方案的用量 | 官方文件 |
| 輸入 `/context` | 這個 session 各類別的 context 用量，顯示在對話裡 | 官方文件 |
| 影片裡叫「背景資訊」的面板 | 總 window、已用、各類別 | 影片 B |

- 「背景資訊」應該就是官方文件的 Context 卡片（中文介面的翻譯，推論）。
- **實測**：統計本機全部 transcript，`<command-name>/context</command-name>` 出現 17 次，這個指令在本機確實被用過。

<br/>

> **Context 和方案用量是兩件事**：
>
> - Context：這個 session 的對話塞了多少，滿了會自動總結。
> - 方案用量：帳號在一段時間內用了多少額度，例如影片 B 的 mod 畫面顯示「5 小時 13%」。
> - 前者影響這個 session 能不能繼續，後者影響整個帳號還能不能用。

---
## 3. `/advisor`：平常用便宜的 model

### 3.1 影片 B 怎麼說

- 對話一律從比較便宜的 model（例如 Sonnet）開始。
- 遇到比較複雜的問題，才自動找 Opus 或 Fable。
- 目的：省 token。

```mermaid
flowchart LR
    Q1["簡單的問題"] -->|"Sonnet 回答"| A1["回答"]
    Q2["複雜的問題"] -->|"Sonnet 判斷太難"| ADV["找 Opus 或 Fable"]
    ADV --> A2["回答"]
```

- 流程引自影片 B（示意）；什麼算「複雜」、怎麼判斷，影片沒有說。

---
### 3.2 實測：transcript 裡有 `advisorModel` 欄位

統計本機全部 `.jsonl`：

| 項目 | 結果 |
|---|---|
| 帶 `advisorModel` 欄位的行數 | 12,140 |
| 這個欄位的值 | 全部是 `claude-opus-5-5` |
| 輸入過 `/advisor` 的次數 | 0 |

- 沒用過 `/advisor`，欄位卻一直有值，推論是預設就設了一個 advisor model，`/advisor` 用來改它；未查證。
- 官方文件讀過的三頁都沒有 `/advisor`。

---
## 4. `/insights`：使用報告

- 影片 B：產生一份 report，說明你平常怎麼用 Claude Code，附建議。
- **實測**：本機 transcript 沒有用過 `/insights`。
- 讀過的官方文件沒有寫。

> 這個 session 另外有一個 `explain-usage` skill，說明是「解釋這個 session 的 token 用在哪」。它只看一個 session，和影片描述的 `/insights` 不同（依說明文字比較，兩者都未實測）。

---
## 5. 限制

- **面板沒有截圖實測**：<u>Section 2.2</u> 的面板位置來自官方文件和影片，本篇沒有截圖核對中文介面的名稱。
- **prompt cache**：影片 B 的 mod 把 cache 保持「warm 60 分鐘」來省 token，那是 mod 的功能，見 [04-slash-commands-and-mods.md](04-slash-commands-and-mods.md) <u>Section 3.2</u>；cache 本身的失效條件見 [../2_context-and-cost/00-prompt-cache-invalidation.md](../2_context-and-cost/00-prompt-cache-invalidation.md)。
