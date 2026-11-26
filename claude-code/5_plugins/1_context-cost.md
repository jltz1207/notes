---
title: Claude Code — Plugin 的 Context Cost 與 Not used recently
aliases: [context cost, always-on, on-invoke, Not used recently]
tags: [claude-code, plugins, context, cost]
created: 2026-08-12
related:
  - "[[0_concept]]"
  - "[[3_marketplace-lifecycle]]"
---

# Claude Code — Plugin 的 Context Cost 與 Not used recently

> [!summary] TL;DR
> - **Context cost** 是 plugin 安裝後佔用的 context window token 數。
>     - 每一輪都會送給模型，所以影響費用
>     - 也會壓縮可用的 context 空間
> - 分兩種計價方式：
>     - **Always-on（裝了就付）**：每個 session 無條件載入，跟有沒有用無關。內容是 listing text：skill / agent 的 `description`、command name、MCP tool name。
>     - **On-invoke（觸發才付）**：元件真的被用到才注入，沒觸發就是 0。內容是 skill body、`reference/` 檔、agent prompt、MCP tool schema、hook 輸出。
> - 同一個元件通常兩種都有：`SKILL.md` 的 `description` 算 always-on，body 算 on-invoke。
> - MCP server 在 tool search 關閉時 always-on 佔比最大；開啟後 schema 移到 on-invoke。
> - `/plugin` → **Installed** 的 **Not used recently** 會列出兩週、跨 10 個 session 以上沒被 invoke 的 plugin；被動生效型（theme、output style 等）和你無權處置的（組織管理、`--plugin-dir`）不列入。

---
## 1. 兩種計價模型

| 維度 | Always-on | On-invoke |
| --- | --- | --- |
| 何時產生 | 每一個 session 無條件加入 | 元件實際觸發時才產生 |
| 內容組成 | plugin 的 listing text：skill descriptions、agent descriptions、command names | 該元件被載入/執行時注入的內容 |
| 是否受使用頻率影響 | 否，裝了就付 | 是，沒觸發就是 0 |
| 顯示方式 | plugin 層級的單一數字 | **逐元件顯示**，非 plugin 總和 |
| 為何存在 | progressive disclosure 第一層——Claude 必須先看見有什麼可用才能判斷何時載入 | 第二、三層的實際內容 |
| 優化手段 | 精簡 SKILL.md frontmatter 的 `description`；移除閒置 plugin | 拆分 reference 檔案、延後載入 |
| 常見誤判 | — | 不要把各元件數字加總當預期成本，那是「全部都跑」的上限 |

---
## 2. plugin 的實際成本結構

```
my-eval-plugin/
├── .claude-plugin/plugin.json
├── skills/
│   └── run-eval/
│       ├── SKILL.md          ← frontmatter description = always-on
│       │                        body = on-invoke
│       └── reference/
│           └── metrics.md    ← on-invoke（且要 Claude 主動讀才載入）
├── agents/
│   └── eval-reviewer.md      ← description = always-on
│                                prompt body = on-invoke
├── hooks/hooks.json          ← 多半 0（harness-only）
└── .mcp.json                 ← tool 名稱 = always-on
                                 tool schema = on-invoke（tool search 開啟時）
```

**幾乎每個元件都同時貢獻兩種成本**，只是比例不同。

| 元件 | always-on 的部分 | on-invoke 的部分 | 比例特徵 |
| --- | --- | --- | --- |
| Skill | description（1–2 行） | body + reference（可能上千行） | always-on 佔比極小 |
| Agent | description | 整段 prompt | 同上 |
| Command | name（+ 短描述） | body | always-on 最小 |
| MCP server | tool 名稱 + server instructions；tool search 關閉時連 JSON schema 也算 | tool search 開啟時：各 tool 的 JSON schema | tool search 關閉時 **always-on 佔比最大**（tool 多、schema 全部常駐）；開啟後只剩名稱 + instructions |
| Hook | 通常沒有 | 執行後注入的輸出 | 近乎全部 on-invoke |
| LSP | 幾乎沒有 | diagnostics 回應 | 同上 |

---
### 2.1 為什麼 MCP always-on 佔比最大（tool search 關閉時）？

> **前提：tool search 關閉**：每個 tool 的完整 JSON schema 都在 always-on。

- 一個 MCP server 可能有 50 個 tool，每個 tool 都要有名字讓 Claude 知道它存在。
- 單一 MCP tool definition 可能就要 200–800 tokens。
- 三個各 50 tool 的 server 疊起來，光 tool definitions 就是 60,000 tokens：
    - 每一輪都付
    - 在模型讀到任何訊息之前就付了

這正是 tool search 存在的原因：它把 schema 從 always-on 推到 on-invoke，只留下名字。

> **tool search 開啟後呢？**
> - MCP 的 always-on 只剩 tool 名稱 + server instructions，佔比就不一定最大了。
> - 成本主要轉到 on-invoke：Claude 搜尋並載入某個 tool 的 schema 時才付。

---
## 3. 查看的途徑

| 途徑 | 指令／位置 | 可見資訊 | 限制 |
| --- | --- | --- | --- |
| CLI | `claude plugin details <plugin>@<marketplace>` | 元件清單（Skills / Agents / Hooks / MCP / LSP）+ 每 session token 估算 | — |
| 互動介面 | `/plugin` → **Discover** → 選中 plugin | Context cost、Last updated、**Will install** 清單 | 本地或自建 marketplace 可能無資料 |
| 安裝後檢視 | `/plugin` → **Installed** → Enter 進詳情 | 元件 inventory、**Last used** | `strictKnownMarketplaces` 生效時隱藏 Last used |

> **資料缺失時**：**Will install** 會顯示為 `Components will be discovered at installation`。

---
## 4. Not used recently

Claude Code 會主動幫你找出「還在付 always-on 成本、但你已經不用了」的 plugin。

---
### 4.1 在哪裡看到

在 `/plugin` 的 **Installed** 分頁裡，作為一個分組標題出現在清單中。

```
/plugin
  ├─ Discover      ← 瀏覽可安裝的 plugin
  ├─ Installed     ← Not used recently 在這裡
  ├─ Marketplaces
  └─ Errors
```

---
### 4.2 觸發條件（需同時滿足）

| 條件 | 門檻 |
| --- | --- |
| 安裝來源 | 你自己從 marketplace 安裝的 |
| 時間跨度 | 至少兩週未使用 |
| session 數 | 跨越至少 10 個 session |

---
### 4.3 Claude Code 怎麼定義「使用過」

它靠 **invocation（呼叫紀錄）** 判斷。以下都會留下一筆紀錄：
- 你跑了 `/my-plugin:commit`
- Claude 載入了某個 skill
- 某個 agent 被派任務

但有些 plugin **從來不會被「呼叫」**，它們一啟用就持續生效。
- 如果照 invocation 統計，這類 plugin 永遠是零紀錄
- 兩週後必定被誤標成「你沒在用」，但其實你每一秒都在用

**例子**：官方 marketplace 的兩個 output style plugin

| Plugin | 效果 |
| --- | --- |
| `explanatory-output-style` | 讓 Claude 在寫程式時附帶說明實作選擇背後的原因 |
| `learning-output-style` | 互動式學習模式，適合邊做邊學 |

裝了 `explanatory-output-style` 之後，你**永遠不會打 `/explanatory`**。
- 它改寫的是 Claude 回答的底層風格
- 你問任何問題，得到的答案自動就帶教學性質

---
### 4.4 豁免規則

以下兩類不會被標成 `Not used recently`：

| 豁免依據 | 涵蓋範圍 | 為什麼豁免 |
| --- | --- | --- |
| **A. 使用者無權處置** | 組織管理的 plugin、`--plugin-dir` 載入的 | 前者你關不掉，提示你「沒在用」毫無意義；後者是開發中的本地 plugin，本來就在反覆測試 |
| **B. 無 invocation 可追蹤** | theme、output style、monitor、workflow | 這些是「被動生效」型——theme 改變介面配色、output style 改變 Claude 的回應風格，兩者都不需要你下任何指令 |

以下**會**列入：

| 類別 | 是否列入未使用 | 原因 |
| --- | --- | --- |
| LSP server | ✅ 會列入（v2.1.203+） | 回報 diagnostics 或回應 code navigation 即算「使用」 |
| 一般 skill / agent / command plugin | ✅ 會列入 | 依 invocation 紀錄判定 |

---
### 4.5 處置決策

| 情境 | 建議動作 | 理由 |
| --- | --- | --- |
| 偶爾會用、只是最近沒碰 | disable | 保留安裝，隨時 `enable` 回來 |
| 確定不再需要 | uninstall | 徹底移除 |
| 含 MCP server 且閒置 | 優先處理 | always-on 成本最高（tool search 關閉時，見 <u>Section 2.1</u>） |
| 只貢獻 theme / output style | 不必處理 | 成本低且持續生效 |
