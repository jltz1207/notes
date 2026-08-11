---
type: mechanism
status: draft
prerequisites: [plugins/1_plugin-anatomy]
related: [plugins/2_marketplace-lifecycle, decisions/3_skill-vs-plugin-distribution]
last_reviewed: 2026-08-10
checked_against_version: "code.claude.com/docs/en/plugins-reference (fetched 2026-08-10)"
---

# Plugin Manifest(`plugin.json`)完整 Schema 與安裝範圍

## 是什麼

`plugins/1_plugin-anatomy.md` 對 `plugin.json` 的記載整段都標了 [VERIFY],連 project-level 安裝路徑都只是類比推論。本篇對照官方文件(`code.claude.com/docs/en/plugins-reference`,2026-08-10 查證)補上確切結構,解決 gap-analysis 8.2。

**位置**:`.claude-plugin/plugin.json`,固定在 plugin 根目錄下的 `.claude-plugin/` 資料夾裡——其他組件目錄(`skills/`/`agents/`/`hooks/`……)一律放在 plugin 根目錄,**不可**放進 `.claude-plugin/` 裡面,官方文件把這個列為「常見錯誤」。

**Manifest 本身是選填的**:省略時 Claude Code 會用預設位置自動探測組件、用資料夾名稱當 plugin 名稱;只有需要提供 metadata 或自訂組件路徑時才需要寫這個檔案。

**必要欄位只有一個**:`name`(字串,kebab-case,唯一識別碼,同時是 skill 的 namespace 前綴,例如 plugin `plugin-dev` 底下的 agent `agent-creator` 會顯示成 `plugin-dev:agent-creator`)。

**Metadata 欄位**(皆選填):

| 欄位 | 型別 | 說明 |
|---|---|---|
| `displayName` | string | UI 顯示用名稱,可有空格,不參與 namespace |
| `version` | string | Semantic version;設了就把使用者更新頻率鎖在你手動 bump 這個欄位的時候(見 `plugins/2_marketplace-lifecycle.md` 的版本 pin 缺口) |
| `description` | string | 一句話用途說明 |
| `author` | object | 例如 `{"name": "...", "email": "...", "url": "..."}` |
| `homepage` | string | 文件連結 |
| `repository` | string | 原始碼連結 |
| `license` | string | 授權識別碼,例如 `"MIT"` |
| `keywords` | array | 探索用標籤 |
| `metadata` | object | 自訂欄位,Claude Code 不讀取、不影響行為 |
| `defaultEnabled` | boolean | 預設 `true`;設 `false` 讓 plugin 裝上後預設停用,需使用者手動 `claude plugin enable` |

**未知欄位不會讓 plugin 載入失敗**——Claude Code 會忽略不認得的頂層欄位,這讓同一份 `plugin.json` 可以兼職當 npm `package.json` 或其他生態系的 manifest;但已知欄位型別錯了(例如 `keywords` 給字串而非陣列)大多數情況會直接讓 plugin 載入失敗。`claude plugin validate --strict` 可以把這類警告當成 CI 錯誤處理。

**組件路徑欄位**(用來覆蓋預設探測路徑,皆選填):`skills`/`commands`/`agents`/`workflows`/`hooks`/`mcpServers`/`outputStyles`/`lspServers`,型別多半是 `string|array`,`hooks`/`mcpServers`/`lspServers` 額外支援直接內嵌 object 設定,不一定要指向外部檔案。

## 安裝範圍(解決 `plugins/1_plugin-anatomy.md` 的 [VERIFY])

`plugins/1_plugin-anatomy.md:27` 原本推測 project-level plugin 路徑可能是 `.claude/plugins/`——**這個推測是錯的**。實際機制是「安裝範圍(scope)決定的是哪個 settings 檔案的 `enabledPlugins` 記著這個 plugin」,而不是另外開一個 `plugins/` 資料夾:

| Scope | Settings 檔案 | 用途 |
|---|---|---|
| `user`(預設) | `~/.claude/settings.json` | 個人跨專案 |
| `project` | `.claude/settings.json` | 團隊共用,進版控 |
| `local` | `.claude/settings.local.json` | 專案內個人設定,存檔時自動加進 gitignore |
| `managed` | Managed settings | 唯讀,只能更新不能移除 |

實際的 plugin **程式碼**則另外存放:從 marketplace 安裝的 plugin 會被複製到本機的 plugin cache(`~/.claude/plugins/cache`),更新或移除後舊版本目錄會標記為 orphaned、14 天後自動清除,讓同時開著的其他 session 不會因為檔案被刪而出錯。

還有第三種完全不同的載入方式——**skills-directory plugin**:只要 `~/.claude/skills/<name>/`(personal)或 `<cwd>/.claude/skills/<name>/`(project,需先通過 workspace trust)底下的資料夾含有 `.claude-plugin/plugin.json`,下次 session 就會被當成 `<name>@skills-dir` 載入,不經過 marketplace、也沒有「安裝」這個步驟,原地讀取而非複製進 cache。Project-scope 的這種 plugin 額外受限:MCP server 需要逐一核准、LSP server 要等 workspace trust、background monitor 完全不載入。

## 選用判準

這篇談的是「manifest 長什麼樣、程式碼放哪裡」,不是「該不該包成 plugin」(`decisions/3_skill-vs-plugin-distribution.md` 的範圍)。本篇內部的判準只有:需要自訂組件路徑或提供 metadata → 寫 `plugin.json`;只是想在自己機器上快速把一個 skill 資料夾變成可停用的單位 → 用 skills-directory plugin(`claude plugin init` 可以直接 scaffold),不必先設計完整的 marketplace 發布流程。

## Context 成本

延續 `plugins/1_plugin-anatomy.md` 已經記載的結論:plugin 打包的組件各自的 progressive disclosure 邏輯不因為「被打包」而改變。這裡補一個新資訊:project-scope 的 skills-directory plugin 只從你**啟動 Claude Code 的那個目錄**的 `.claude/skills/` 載入,不會像一般 skill 那樣往上走到 repo root——如果從子目錄啟動,可能誤以為某個放在 repo root 的 plugin skill 沒生效,其實只是沒被掃到,不是 context 沒載入。

## 失效模式

**症狀**:在 repo 子目錄啟動 Claude Code,一個放在 repo root 的 project-scope skills-directory plugin 完全沒出現在 `/plugin` 清單裡。

**根本原因**:如上,project-scope `@skills-dir` plugin 不會向上尋找 repo root,只認啟動當下的 cwd。

**Debug 路徑**:回到 repo root 重啟,或執行 `/reload-plugins`(注意:換目錄本身不會自動觸發重新掃描,需要手動 reload 或重啟)。

## 我什麼時候會用它,什麼時候不會
> TODO: 填寫後才可將 status 改為 solid

## 我實際跑出來的觀察
> TODO: 填寫後才可將 status 改為 solid

## 未解問題
> TODO: 填寫後才可將 status 改為 solid

## References
- 官方文件:`code.claude.com/docs/en/plugins-reference`(fetched 2026-08-10,manifest schema 與安裝 scope 章節出處)
- `plugins/1_plugin-anatomy.md`(P1 既有筆記,[VERIFY] 已被本篇的官方文件查證結果解決,但 P1 檔案本身未回頭修改)
- `plugins/2_marketplace-lifecycle.md`
