---
title: Claude Code — Plugin 的 Context Cost 與 Not used recently
aliases: [context cost, always-on, on-invoke, Not used recently, plugin token cost]
concept: plugins
topic: context-cost
tags: [claude-code, plugins, context, cost]
created: 2026-12-24
related: ["[[claude-code/5_plugins/00-concept]]", "[[01-plugin-essentials]]", "[[06-marketplace-and-lifecycle]]"]
---

# Claude Code — Plugin 的 Context Cost 與 Not used recently

> [!summary] TL;DR
> - **Context cost** 是 plugin 佔用的 context window token 數：每一輪都會送給模型，影響費用，也壓縮可用的 context。
> - 分兩種計價：
>     - **Always-on（裝了就付）**：skill / agent / command 的名稱和 `description`，每個 session 都載入。
>     - **On-invoke（觸發才付）**：`SKILL.md` 內文、`reference/`、agent prompt、MCP tool schema、hook 輸出。
> - 同一個元件通常兩種都有：`SKILL.md` 的 `description` 是 always-on，內文是 on-invoke。
> - MCP server 在 tool search **關閉**時 always-on 最大；開啟後 schema 移到 on-invoke。
> - `claude plugin details` **不估算** hook 和 MCP；要看 MCP 佔多少，在 session 裡跑 `/context`。
> - **Not used recently** 列出至少 14 天、跨 10 個 session 沒用過的 plugin。

<br/>

> [!note] 查證
> - 查證日期：2026-12-24，Claude Code 2.1.332，Windows 11
> - 內容還原自 2026-08-12 的舊筆記，再對照官方文件 [measure](https://code.claude.com/docs/en/plugins/measure)、[discover-plugins](https://code.claude.com/docs/en/discover-plugins)。
> - 標「實測」的在這個版本跑過；標「舊筆記」的，這次沒有在官方文件找到對應說法。其餘引自官方文件，未實測。

---
## 1. 兩種計價：裝了就付，還是用到才付？

### 1.1 用 `sync` 看一次

`claude plugin details sync@jason-plugins` 的實測輸出（節錄，數字是估計值）：

```text
Projected token cost
  Always-on:   ~195 tok   added to every session

Per-component (rounded)
  component              always-on  on-invoke
  sync-all-desk-session       ~100       ~660
  sync-wsl                     ~90       ~530
```

```mermaid
flowchart LR
    I["裝了 sync@jason-plugins"] --> A["每個 session 都付<br>always-on 約 195 tok<br>兩個 skill 的名稱 + description"]
    A --> Q{"有沒有觸發 skill"}
    Q -->|"沒有"| Z["on-invoke = 0"]
    Q -->|"/sync:sync-wsl"| B["再付約 530 tok<br>sync-wsl 的 SKILL.md 內文"]
```

- 完全沒用 `sync` 的 session，仍然付約 195 tokens。
- 只觸發 `sync-wsl` 時，付的是 195 + 530，不會付到另一個 skill 的 660。

---
### 1.2 兩種計價對照

| | Always-on | On-invoke |
| --- | --- | --- |
| 何時產生 | 每個 session 無條件加入 | 元件實際觸發時 |
| 內容 | listing text：skill、agent 的 description，command 名稱 | 該元件載入或執行時注入的內容 |
| 受使用頻率影響嗎 | 否，裝了就付 | 是，沒觸發就是 0 |
| 顯示方式 | 整個 plugin 一個數字，另有逐元件的欄位 | **只有逐元件**，沒有 plugin 總和 |
| 為何存在 | progressive disclosure 第一層：Claude 要先看見有什麼可用，才能判斷何時載入 | 第二、三層：實際內容 |
| 怎麼減少 | 精簡 `description`；移除閒置的 plugin | 拆分 reference 檔案，延後載入 |

> [!warning] 不要把各元件的 on-invoke 加起來當預期成本
> `sync` 的 660 + 530 = 1,190 是「兩個 skill 都跑」的上限，不是平常的花費。

- Always-on 計入的是元件名稱，加上 frontmatter 的 `description` 和 `when_to_use`。
- `description` 也是 Claude 判斷要不要觸發 skill 的依據，縮太短可能就不觸發了。縮完要重新測試觸發。

---
## 2. 一個 plugin 裡，哪些部分要付錢？

### 2.1 對應到檔案

```text
my-eval-plugin/
├── .claude-plugin/plugin.json
├── skills/
│   └── run-eval/
│       ├── SKILL.md          ← frontmatter description = always-on
│       │                        內文 = on-invoke
│       └── reference/
│           └── metrics.md    ← on-invoke（而且要 Claude 主動讀才載入）
├── agents/
│   └── eval-reviewer.md      ← description = always-on
│                                prompt 內文 = on-invoke
├── hooks/hooks.json          ← 多半是 0（harness-only，由 Claude Code 執行，模型看不到）
└── .mcp.json                 ← tool 名稱 = always-on
                                 tool schema = on-invoke（tool search 開啟時）
```

（目錄是示意。）**多數元件同時有兩種成本**，只是比例不同。

---
### 2.2 逐元件比較

| 元件 | Always-on 的部分 | On-invoke 的部分 | 比例 |
| --- | --- | --- | --- |
| Skill | description（1–2 行） | 內文 + reference（可能上千行） | always-on 佔比極小 |
| Agent | description | 整段 prompt | 同上 |
| Command | 名稱（+ 短描述） | 內文 | always-on 最小 |
| MCP server | tool 名稱 + server instructions；tool search 關閉時連 JSON schema 也算 | tool search 開啟時：各 tool 的 JSON schema | tool search 關閉時 **always-on 佔比最大**；開啟後只剩名稱 + instructions |
| Hook | 通常沒有 | 執行後注入的輸出 | 近乎全部 on-invoke |
| LSP | 幾乎沒有 | diagnostics 回應 | 同上 |

- 這張表來自舊筆記，未逐項實測。

> [!warning] `plugin details` 看不到 MCP 和 hook 的成本
> - Hook 顯示 `harness-only — no model context cost`，MCP 顯示 `tool schemas resolved at runtime; not counted`，兩者都沒有逐元件的列。
> - 所以含 MCP server 的 plugin，`Always-on` 數字會低估。要看 MCP tool 佔多少，在 session 裡跑 `/context`，看 `MCP tools` 那一類。
> - Command 會併入 `Skills` 一起計算，不會另外列一行。

---
### 2.3 為什麼 MCP 的 always-on 最大（tool search 關閉時）？

前提是 **tool search 關閉**：每個 tool 的完整 JSON schema 都在 always-on。數字來自舊筆記，未實測：

- 一個 MCP server 可能有 50 個 tool，每個都要讓 Claude 知道它存在。
- 單一 tool definition 可能就要 200–800 tokens。
- 3 個 server、各 50 個 tool，光 tool definition 就要 60,000 tokens。
    - 換算：3 × 50 × 400 = 60,000，等於每個 tool 400 tokens，在 200–800 的範圍內。
    - 每一輪都付。
    - 模型還沒讀到任何訊息，就已經付了。

這就是 tool search 存在的原因：把 schema 從 always-on 推到 on-invoke，只留下名稱。

<br/>

> **Tool search 開啟後呢？**
> - MCP 的 always-on 只剩 tool 名稱 + server instructions，不一定還是最大。
> - 成本轉到 on-invoke：Claude 搜尋並載入某個 tool 的 schema 時才付。

---
## 3. 在哪裡看成本？

| 途徑 | 指令 / 位置 | 看得到什麼 | 限制 |
| --- | --- | --- | --- |
| CLI | `claude plugin details <plugin>@<marketplace>` | 元件清單（Skills / Agents / Hooks / MCP / LSP）+ token 估算 | 不估算 hook 和 MCP |
| 安裝前 | `/plugin` → 選中 plugin | **Will install** 清單；官方 marketplace 的 plugin 另有 **Context cost**、**Last updated** | 自建或本地 marketplace 沒有 Context cost |
| 安裝後 | `/plugin` → **Installed** → Enter 進詳情 | 元件清單、**Last used** | 設了 `strictKnownMarketplaces` 時，不顯示 Last used |
| Session 內 | `/context` | 實際載入的 token，包括 MCP tool | 只看當前 session |

- **Context cost** 有兩行：`Every turn`（always-on）和 `When invoked`（on-invoke）。`Every turn` 達 2,000 tokens 會特別標示。
- 自建或本地 marketplace 沒有資料時，**Will install** 顯示 `Components will be discovered at installation`。

---
## 4. Not used recently：還在付錢，但已經沒在用

### 4.1 在哪裡看到

在 `/plugin` 的 **Installed** 分頁，是清單裡的一個分組標題：

```text
/plugin
  ├─ Discover      ← 瀏覽可安裝的 plugin
  ├─ Installed     ← Not used recently 在這裡
  ├─ Marketplaces
  └─ Errors
```

---
### 4.2 觸發條件（要同時符合）

| 條件 | 門檻 |
| --- | --- |
| 安裝來源 | 你自己從 marketplace 安裝，而且是啟用狀態 |
| 時間 | 至少 14 天沒用 |
| session 數 | 至少 10 個 session 沒用 |

---
### 4.3 怎樣才算「用過」？

靠 **invocation（呼叫紀錄）** 判斷。以下都會留下紀錄：
- 你跑了 `/my-plugin:commit`
- Claude 載入了某個 skill
- 某個 agent 被派任務

但有些 plugin **從來不會被「呼叫」**，一啟用就持續生效：
- 照 invocation 統計，它們永遠是零紀錄。
- 14 天後就會被誤標成「沒在用」，其實每一秒都在用。

官方 marketplace 的兩個 output style plugin 就是這樣：

| Plugin | 效果 |
| --- | --- |
| `explanatory-output-style` | 寫程式時附帶說明實作選擇背後的原因 |
| `learning-output-style` | 互動式學習模式，適合邊做邊學 |

- 裝了 `explanatory-output-style` 之後，你**永遠不會打 `/explanatory`**。
- 它改寫的是 Claude 回答的底層風格，問任何問題都自動帶教學性質。

---
### 4.4 哪些不會被列入？

| 豁免依據 | 涵蓋範圍 | 為什麼 |
| --- | --- | --- |
| **A. 你無權處置，或正在開發** | managed settings 啟用的、seed directory 提供的、`--plugin-dir` 或 skills 目錄載入的 | 前兩種你關不掉，提示沒有意義；後兩種是開發中的本地 plugin，本來就在反覆測試 |
| **B. 沒有 invocation 可追蹤** | 含 theme、output style、monitor、workflow 的 plugin | 被動生效，不需要下任何指令 |
| **C. 你標了 favorite** | 在 **Installed** 分頁按 `f` 標記的 | 你已經表明要留著 |

- A 的理由是舊筆記的解釋，官方文件只列出範圍。
- 組織設了 `strictKnownMarketplaces` 時，這個標題完全不會出現。

以下**會**列入：

| 類別 | 怎樣算「用過」 |
| --- | --- |
| 含 LSP server 的 plugin | 回報 diagnostics，或回應 code navigation 請求（舊筆記：v2.1.203+ 才列入） |
| 一般 skill / agent / command plugin | 依 invocation 紀錄 |

---
### 4.5 該怎麼處理？

```mermaid
flowchart TD
    A["Installed 分頁列出 X：Not used recently"] --> B{"X 帶 MCP server 嗎"}
    B -->|"有"| C["優先處理：always-on 可能最高"]
    B -->|"沒有"| D{"之後還會用嗎"}
    C --> D
    D -->|"偶爾會用，只是最近沒碰"| E["claude plugin disable X<br>保留安裝，隨時 enable 回來"]
    D -->|"確定不再需要"| F["claude plugin uninstall X<br>徹底移除"]
```

- MCP 優先處理的理由見 <u>Section 2.3</u>，前提是 tool search 關閉。
- 只貢獻 theme 或 output style 的 plugin 不必處理：成本低，而且持續生效。

---
### 4.6 其他找閒置元件的指令

| 指令 | 作用 |
| --- | --- |
| `/skill-doctor` | 每個 skill 的成本和使用次數，標出從未觸發過的 |
| `/doctor` | 列出你自己裝的 skill、MCP server、plugin，建議停用沒在用的 |
| `/usage` | 近期用量按 skill、subagent、plugin、MCP server 拆分的佔比 |
