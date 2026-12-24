---
title: Claude Code — Plugin 重點：設定、指令、manifest、context cost
aliases: [plugin essentials, marketplace, enabledPlugins, extraKnownMarketplaces, plugin.json, context cost, always-on, on-invoke]
concept: plugins
topic: plugin-essentials
tags: [claude-code, plugins, marketplace, settings, manifest, context]
created: 2026-12-17
related: ["[[claude-code/5_plugins/00-concept]]", "[[02-install-step-by-step]]", "[[03-auto-update]]", "[[04-settings-keys]]", "[[05-context-cost]]", "[[06-marketplace-and-lifecycle]]", "[[07-plugin-manifest]]"]
---

# Claude Code — Plugin 重點：設定、指令、manifest、context cost

> [!summary] TL;DR
> - **Marketplace 是目錄，plugin 才是安裝單位**；加入 marketplace 不等於安裝 plugin。
> - `settings.json` 用兩個 key 記錄：`extraKnownMarketplaces`（目錄在哪）和 `enabledPlugins`（哪些開著）。
> - `plugin.json` 只有 `name` 必填，它決定呼叫時的前綴，例如 `/sync:sync-wsl`。
> - 裝了就付 **always-on** 成本（每個 session），用到才付 **on-invoke** 成本。

> [!note] 查證
> - 查證日期：2026-12-17，Claude Code 2.1.332，Windows 11
> - 標「實測」的在這個版本跑過；其餘整理自舊筆記（2026-08，依官方文件），這次未重新查證。
> - 2026-12-24 補充：<u>Section 1</u>、<u>Section 4</u>、<u>Section 5</u> 的細節拆到獨立筆記，並更正 `--strict` 的建議。

---
## 1. 三層結構：marketplace → plugin → 元件

```mermaid
flowchart TD
    M["marketplace：jason-plugins<br>.claude-plugin/marketplace.json"]
    M --> P1["plugin：sync<br>.claude-plugin/plugin.json"]
    M --> P2["plugin：sql-tools"]
    P1 --> S1["skill：sync-wsl"]
    P1 --> S2["skill：sync-all-desk-session"]
    P2 --> S3["skill：explain-sql"]
```

名稱會出現在兩個地方：

| 用在哪裡 | 例子 | 名稱來源 |
| --- | --- | --- |
| 安裝、`enabledPlugins` | `sync@jason-plugins` | 兩段都來自 `marketplace.json`：plugin entry 的 `name` @ 頂層的 `name` |
| 呼叫 skill | `/sync:sync-wsl` | `plugin.json` 的 `name` |

- `@` 後面是 marketplace 自報的名稱，**不是 repo 路徑**。
- 發佈後不要改 entry 的 `name`，否則既有安裝會失效。只想改顯示名稱就用 `displayName`，一定要改就加 `renames`。
- 兩個 `name` 不同時會怎樣、entry 的 `source` 怎麼寫，見 [06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md) <u>Section 2</u>、<u>Section 3</u>。

---
## 2. `settings.json` 的兩個 key

```json
{
  "extraKnownMarketplaces": {
    "jason-plugins": {
      "source": { "source": "github", "repo": "jltz1207/jason-plugins" }
    }
  },
  "enabledPlugins": {
    "sync@jason-plugins": true,
    "sql-tools@jason-plugins": false
  }
}
```

- `true` 是啟用，`false` 是停用但保留安裝。
- 官方的 `claude-plugins-official` 會自動註冊，不用宣告。
- 寫在哪一份 `settings.json`，見 [00-concept.md](00-concept.md) <u>Section 2.3</u>。兩個 key 的完整說明見 [04-settings-keys.md](04-settings-keys.md)。

---
## 3. 常用指令

在 shell 用 `claude plugin ...`，在 session 內用 `/plugin ...`：

| 想做什麼 | 指令 |
| --- | --- |
| 加入 marketplace | `claude plugin marketplace add jltz1207/jason-plugins` |
| 安裝 | `claude plugin install sync@jason-plugins` |
| 暫時停用 / 重新啟用 | `claude plugin disable sync@jason-plugins`<br>`claude plugin enable sync@jason-plugins` |
| 移除 | `claude plugin uninstall sync@jason-plugins` |
| 看裝了什麼 | `claude plugin list` |
| 看元件和 token 成本 | `claude plugin details sync@jason-plugins` |
| 檢查自己寫的 plugin | `claude plugin validate ./plugins/sync` |

- 安裝的完整步驟見 [02-install-step-by-step.md](02-install-step-by-step.md)，更新見 [03-auto-update.md](03-auto-update.md)，`/plugin` 面板和 reload 時機見 [06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md) <u>Section 6</u>、<u>Section 8</u>。
- `/plugin` 不帶參數會開互動面板；plugin 沒出現時，先看 **Errors** 分頁。

> [!warning] 移除 marketplace 會連帶解除安裝它的所有 plugin
> 實測：`marketplace remove` 後，從它安裝的 2 個 plugin 一起被移除，plugin 存的選項和資料也會刪掉。

---
## 4. 自己寫 plugin：目錄與 `plugin.json`

```text
sync/
├── .claude-plugin/
│   └── plugin.json      ← 這裡只放 plugin.json
└── skills/              ← 元件放在根目錄
    ├── sync-wsl/SKILL.md
    └── sync-all-desk-session/SKILL.md
```

```json
{
  "name": "sync",
  "displayName": "Session Sync",
  "description": "Sync Claude Code sessions between WSL and Windows"
}
```

- `skills/`、`agents/`、`hooks/`、`.mcp.json` 放進 `.claude-plugin/` 會失效。
- 沒寫 `version` 是刻意的：每個 commit 都算新版本。原因見 [03-auto-update.md](03-auto-update.md) <u>Section 3</u>。
- `"defaultEnabled": false`：裝上但預設關閉，適合會連外部服務的 plugin。使用者自己的設定優先。
- CI 的 `validate` 加 `--strict`，會把 warning 也當成 error，可以抓出拼錯的欄位名。但省略 `version` 的 plugin（例如 `sync`）會因此失敗（實測）。
- 完整欄位、版本策略、`dependencies`，見 [07-plugin-manifest.md](07-plugin-manifest.md)。

---
## 5. Context cost：裝越多，每個 session 越貴

`claude plugin details sync@jason-plugins` 的實測輸出（節錄，數字是估計值）：

```text
Always-on:   ~195 tok   added to every session

component              always-on  on-invoke
sync-all-desk-session       ~100       ~630
sync-wsl                     ~90       ~530
```

| | Always-on | On-invoke |
| --- | --- | --- |
| 何時付 | 每個 session，用不用都付 | 觸發時才付 |
| 內容 | skill / agent 的 `description`、MCP tool 名稱 | `SKILL.md` 內文、agent prompt、hook 輸出 |
| 怎麼減少 | 縮短 `description`、停用閒置的 plugin | 把細節拆到 `reference/`，需要時才讀 |

- **MCP server 通常最貴**：tool search 關閉時，每個 tool 的完整 schema 都算 always-on。
- **找出閒置的 plugin**：`/plugin` → **Installed** 的 **Not used recently**，列出至少兩週、跨 10 個 session 沒用過的。
    - 偶爾會用就 `disable`，確定不要才 `uninstall`。
    - Theme、output style 沒有「呼叫」紀錄，所以不會列入。
- 逐元件的成本、MCP 的估算、哪些 plugin 不會被列入，見 [05-context-cost.md](05-context-cost.md)。
