---
title: Claude Code — Plugin 概念、安裝範圍與生效時機
aliases: [plugin, plugins, installation scope]
tags: [claude-code, plugins, settings]
created: 2026-08-04
related:
  - "[[01-plugin-essentials]]"
  - "[[02-install-step-by-step]]"
  - "[[03-auto-update]]"
  - "[[06-marketplace-and-lifecycle]]"
---

# Claude Code — Plugin 概念、安裝範圍與生效時機

> [!summary] TL;DR
> - **Plugin 是 Claude Code 的擴充打包單位**：把 commands、skills、agents、hooks、MCP servers、LSP、output styles 等元件包成可安裝、可分享、可版控的整體。
> - plugin 的實體檔案一律在 `~/.claude/plugins/`；installation scope（User / Project / Local / Managed）只決定啟用狀態寫進哪份 `settings.json`。
> - 各 scope 的設定取聯集；同一把 key 衝突時，優先序由低到高是 `Plugin defaults → User → Project → Local → Managed`。
>     - 注意 Project 蓋過 User：要在個人端停用專案啟用的 plugin，得寫進 `.claude/settings.local.json`。
> - 安裝後不一定立即生效：看安裝摘要，必要時跑 `/reload-plugins`；用 shell 的 `claude plugin install` 安裝的一律要 reload 或重啟。

---
## 1. 什麼是 Plugin

**Plugin 是 Claude Code 的擴充打包單位**：把原本要一個個手動放進 `.claude/` 的元件，包成一個整體。
- 可安裝
- 可分享：跨專案、跨團隊共用，提供一致的工具鏈與 workflow
- 可版控

常見的說法是它包含 custom slash commands、specialized agents、hooks 與 MCP servers。
實際上目前可貢獻的元件比這更多：

| 元件 | 作用 |
| --- | --- |
| `commands/` | slash commands，加上 namespace 後如 `/commit-commands:commit` |
| `skills/` | SKILL.md，由 Claude 自行判斷何時載入 |
| `agents/` | subagent 定義 |
| `hooks` | 綁定 lifecycle events |
| `.mcp.json` | 預先配置好的 MCP servers |
| LSP servers | 啟用內建 LSP tool（跳定義、找 reference、edit 後即時看到 type error） |
| output styles / themes | 改變 Claude 的回應風格或介面 |

---
### 1.1 為什麼需要它

沒有 plugin 之前，要讓團隊共用一組 hook + agent + MCP 配置：
- 只能各自複製檔案
- 各自維護

Plugin 把這些變成**有版本、有來源、可一鍵安裝／停用**的單位：

```shell
/plugin install github@claude-plugins-official
```

---
## 2. 安裝與加載範圍

### 2.1 Plugin 檔案

無論怎麼設定，plugin 檔案都在各人的 `~/.claude/plugins/cache/`。
- 這點沒有選項可以改，也不該想改
- 能改的話，等於把外部程式碼 commit 進你的 repo

---
### 2.2 三種分享方式

| 方式 | 對方要做什麼 | 適合 |
| --- | --- | --- |
| **A. 只給 repo 名** | `add` + `install` 兩步 | 個人分享、公開發佈 |
| **B. 專案宣告** | `install` 一步（marketplace 自動註冊） | 團隊固定 repo |
| **C. Managed settings** | 什麼都不用做 | 組織部署 |

---
### 2.3 Installation scope 與 settings.json

安裝 plugin 時，Claude Code 會要求選擇一個 **installation scope（安裝範圍）**。
- 它決定該 plugin 的啟用狀態寫進哪一份 `settings.json`

| Scope | 中文 | 狀態寫入檔案 | 生效範圍 | 版控 | 優先序 | 典型用途 |
| --- | --- | --- | --- | --- | --- | --- |
| **User** | 使用者級 | `~/.claude/settings.json` | 該使用者的所有專案 | 否 | 低 | 個人偏好，不分享 |
| **Project** | 專案級 | `<repo>/.claude/settings.json` | 此 repo 的所有 collaborator | ✅ commit 進 repo | 中 | 團隊共用同一套工具鏈 |
| **Local** | 本地級 | `<repo>/.claude/settings.local.json` | 這台機器 + 這個 repo | 自動 gitignore | 高 | 個人試用、臨時覆寫團隊設定 |
| **Managed** | 受管級 | `managed-settings.json` | 組織全體 | 由管理員下發 | 最高 | 政策強制，使用者無法修改或停用，且在 marketplace 中隱藏 |

<br/>

> **優先序**：`Plugin defaults → User → Project → Local → Managed`，Managed 為最終裁決。
>
> 注意 **Project 蓋過 User**：
> - 在 `~/.claude/settings.json` 設 `false`，無法停用專案啟用的 plugin
> - 要停用，得改寫入 `.claude/settings.local.json`

**檔案實體 vs 啟用狀態**：
- 無論選哪個 scope，plugin 的實體檔案一律放在 `~/.claude/plugins/`
    - marketplace 的 git clone 與 cache 都在這裡
- scope 只影響啟用狀態寫在哪裡

> 所以 skill 沒出現時，慣用修法是 `rm -rf ~/.claude/plugins/cache` 後重啟並重裝。

---
### 2.4 加載優先序

各層級的設定會合併，優先序由**低到高**為：

```text
Plugin defaults → User → Project → Local → Managed
```

**當四層都有內容時**：
- 最終結果是四份的聯集
- 只有同一把 key 在多層出現，才輪到優先序上場

```jsonc
// ~/.claude/settings.json (User)
{ "enabledPlugins": {
    "pyright-lsp@claude-plugins-official": true,
    "commit-commands@claude-plugins-official": false
}}

// .claude/settings.json (Project)
{ "enabledPlugins": {
    "commit-commands@claude-plugins-official": true,
    "security-guidance@claude-plugins-official": true
}}
```

合併結果（**推論**，依上面的聯集 + 優先序規則，未實測）：
- `pyright-lsp`：`true`，只有 User 有
- `commit-commands`：`true`，兩層都有，Project 蓋過 User 的 `false`
- `security-guidance`：`true`，只有 Project 有

---
## 3. 生效時機

安裝或啟用後不一定立即生效，要看安裝摘要的回報：

| 摘要訊息 | 意義 |
| --- | --- |
| `Plugin is now active.` | 已在當前 session 掛載，無需動作 |
| `Run /reload-plugins to activate.` | 需手動 reload；若會使 prompt cache 失效，須改用 `/reload-plugins --force` |
| 載入失敗 | 詳情見 `/plugin` 的 **Errors** 分頁 |

透過 shell 的 `claude plugin install` 安裝時：
- 它不在 session 內執行，所以一律要等下次啟動或執行 `/reload-plugins` 才會載入
- 可用 `--scope` 指定範圍；未指定時預設安裝到 user scope

```shell
claude plugin install formatter@your-org --scope project
```
