### Question: List up the sub topics I have to learn under the plugins

---
## Claude Code Plugins — 學習地圖

### Layer 1｜概念與定位
| 子題 | 要能回答的問題 | 你的狀態 |
| --- | --- | --- |
| Plugin 的本質 | 它是 packaging format，不是新能力；與直接寫 `.claude/` 有何取捨 | ✅ |
| 元件清單 | skills / agents / hooks / MCP servers / LSP servers / monitors / output styles / themes | ✅ |
| Marketplace 模型 | catalog 註冊 vs 實際安裝的兩步驟；official / community / demo / 自建 | ✅ |
| Context cost | always-on vs on-invoke token 成本；`Not used recently` 的判定 | ✅ |

### Layer 2｜安裝、設定與加載
| 子題 | 要能回答的問題 |
| --- | --- |
| Installation scope | User / Project / Local / Managed 各寫入哪份檔案 ✅ |
| Settings 合併語意 | 逐 key 合併、scalar 覆寫、array 串接；`permissions.*` 的合併例外 ✅ |
| `enabledPlugins` | key 格式 `plugin@marketplace`；與 plugin.json 內 name 不一致時的行為 ✅|
| `extraKnownMarketplaces` | 四種 source type：`github` / `git` / `directory` / `hostPattern`；`autoUpdate` ✅|
| Marketplace 名稱來源 | 名稱來自 catalog 自身的 `marketplace.json`，**不等於** repo 路徑 ✅|
| 生效時機 | `Plugin is now active.` vs `Run /reload-plugins`；`--force` 與 prompt cache 失效 ✅|
| Cache 機制 | Claude Code 會把 plugin **複製**到 cache 而非原地使用 → 引用外部檔案時的雷 |
| 管理指令 | `/plugin` 四個分頁、`claude plugin list / details / disable / uninstall --scope`✅ |

### Layer 3｜自己寫一個 plugin
| 子題 | 要能回答的問題 |
| --- | --- |
| 目錄結構 | `.claude-plugin/` **只放 plugin.json**；`commands/`、`skills/`、`agents/`、`hooks/` 一律在 root |
| `plugin.json` schema | 必填 metadata；`name` 決定所有元件的 namespace |
| 自訂路徑 | 指定 `skills` / `commands` / `agents` 陣列後，預設目錄**不再掃描**；要保留須顯式加回 |
| Namespacing | `/plugin-name:skill-name`；agent 顯示為 `plugin-dev:agent-creator` |
| `userConfig` | 取代要求使用者手改 settings.json；`${user_config.KEY}` 替換範圍、`sensitive` 的限制、`CLAUDE_PLUGIN_OPTION_<KEY>` |
| Hooks 打包 | 從 `settings.json` 的 hooks object 搬到 `hooks/hooks.json` |
| MCP / LSP 打包 | `.mcp.json`；LSP **不含** binary，需另裝並在 `$PATH` |
| Live change detection | 哪些改動即時生效、哪些必須 reload |
| 開發與驗證 | `--plugin-dir` 本地掛載；`claude plugin validate`，CI 加 `--strict` |

### Layer 4｜分發與治理
| 子題 | 要能回答的問題 |
| --- | --- |
| `marketplace.json` schema | plugin entries；`strict: false` + 顯式 skills 陣列的用法 |
| 版本與改名 | name 是 immutable slug；`renames` map 讓既有安裝自動遷移 |
| 團隊部署 | 專案 settings 宣告後，成員仍需 `claude plugin install` 才會載入 |
| 組織治理 | `strictKnownMarketplaces`、managed scope 隱藏 plugin、`pluginSuggestionMarketplaces` |
| 安全模型 | plugin 以使用者權限執行任意程式碼；pin commit SHA；安裝前讀 **Will install** |
| 自動更新 | marketplace auto-update 預設值差異；`DISABLE_AUTOUPDATER` + `FORCE_AUTOUPDATE_PLUGINS` |