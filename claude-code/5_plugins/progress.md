# Plugins — 學習地圖與進度

> 還原自 2026-08 的 `plugin-progress.md`，狀態更新到 2026-12-24。

- ✅ 已寫進筆記
- 🟡 只寫了一部分
- ⬜ 還沒寫

---
## Layer 1：概念與定位

| 子題 | 要能回答的問題 | 狀態 |
| --- | --- | --- |
| Plugin 的本質 | 它是 packaging format，不是新能力；和直接寫 `.claude/` 有何取捨 | ✅ [00-concept.md](00-concept.md)、[decisions/03-skill-vs-plugin-distribution.md](../decisions/03-skill-vs-plugin-distribution.md) |
| 元件清單 | skills / agents / hooks / MCP servers / LSP servers / monitors / output styles / themes | ✅ [00-concept.md](00-concept.md) |
| Marketplace 模型 | 註冊目錄和實際安裝是兩步；official / community / demo / 自建 | ✅ [06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md) |
| Context cost | always-on 和 on-invoke 的 token 成本；`Not used recently` 的判定 | ✅ [05-context-cost.md](05-context-cost.md) |

---
## Layer 2：安裝、設定與載入

| 子題 | 要能回答的問題 | 狀態 |
| --- | --- | --- |
| Installation scope | User / Project / Local / Managed 各寫入哪份檔案 | ✅ [00-concept.md](00-concept.md) |
| Settings 合併語意 | 逐 key 合併、scalar 覆寫、array 串接；`permissions.*` 的合併例外 | 🟡 plugin 的部分在 [04-settings-keys.md](04-settings-keys.md)；array 和 `permissions.*` 不在這個資料夾 |
| `enabledPlugins` | key 格式 `plugin@marketplace`；和 `plugin.json` 的 `name` 不一致時的行為 | ✅ [04-settings-keys.md](04-settings-keys.md)、[06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md) |
| `extraKnownMarketplaces` | source type；`autoUpdate` | ✅ [04-settings-keys.md](04-settings-keys.md) |
| Marketplace 名稱來源 | 來自 `marketplace.json`，**不等於** repo 路徑 | ✅ [06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md) |
| 生效時機 | `Plugin is now active.` 和 `/reload-plugins`；`--force` 與 prompt cache 失效 | ✅ [06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md) |
| Cache 機制 | Claude Code 會把 plugin **複製**到 cache，不是原地使用 → 引用 plugin 外部檔案時的雷 | ⬜ |
| 管理指令 | `/plugin` 的分頁；`claude plugin list / details / disable / uninstall --scope` | ✅ [06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md) |

---
## Layer 3：自己寫一個 plugin

| 子題 | 要能回答的問題 | 狀態 |
| --- | --- | --- |
| 目錄結構 | `.claude-plugin/` **只放 `plugin.json`**；`commands/`、`skills/`、`agents/`、`hooks/` 一律在 root | ✅ [07-plugin-manifest.md](07-plugin-manifest.md) |
| `plugin.json` schema | 必填 metadata；`name` 決定所有元件的 namespace | ✅ [07-plugin-manifest.md](07-plugin-manifest.md) |
| 自訂路徑 | 指定 `commands` / `agents` 後，預設目錄**不再掃描**，要保留須顯式加回；`skills` 則是**加上**預設目錄（官方文件，2026-12-24） | ⬜ |
| Namespacing | `/plugin-name:skill-name`；agent 顯示為 `plugin-dev:agent-creator` | ✅ [07-plugin-manifest.md](07-plugin-manifest.md) |
| `userConfig` | 取代要求使用者手改 `settings.json`；`${user_config.KEY}` 的替換範圍、`sensitive` 的限制、`CLAUDE_PLUGIN_OPTION_<KEY>` | ⬜ |
| Hooks 打包 | 從 `settings.json` 的 hooks object 搬到 `hooks/hooks.json` | ⬜ |
| MCP / LSP 打包 | `.mcp.json`；LSP **不含** binary，要另外安裝並在 `$PATH` | ⬜ |
| Live change detection | 哪些改動即時生效、哪些必須 reload | 🟡 安裝與更新的部分在 [06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md) |
| 開發與驗證 | `--plugin-dir` 本地掛載；`claude plugin validate`；CI 的 `--strict` | 🟡 `validate` 在 [07-plugin-manifest.md](07-plugin-manifest.md)；`--plugin-dir` 的開發流程未寫 |

---
## Layer 4：分發與治理

| 子題 | 要能回答的問題 | 狀態 |
| --- | --- | --- |
| `marketplace.json` schema | plugin entries；`strict: false` + 顯式 skills 陣列的用法 | 🟡 entries 在 [06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md)；`strict` 未寫 |
| 版本與改名 | `name` 是 immutable slug；`renames` 讓既有安裝自動遷移 | ✅ [06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md)、[07-plugin-manifest.md](07-plugin-manifest.md) |
| 團隊部署 | 專案 settings 宣告後，成員仍需 `claude plugin install` 才會載入 | ✅ [04-settings-keys.md](04-settings-keys.md) |
| 組織治理 | `strictKnownMarketplaces`、managed scope 隱藏 plugin、`pluginSuggestionMarketplaces` | 🟡 [04-settings-keys.md](04-settings-keys.md) 只列出各 key 的作用 |
| 安全模型 | plugin 以使用者權限執行任意程式碼；pin commit SHA；安裝前讀 **Will install** | ⬜ |
| 自動更新 | marketplace auto-update 的預設值；`DISABLE_AUTOUPDATER` + `FORCE_AUTOUPDATE_PLUGINS` | ✅ [03-auto-update.md](03-auto-update.md) |
