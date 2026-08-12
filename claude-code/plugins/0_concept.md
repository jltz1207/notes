
## 1. 什麽是Plugins
**Plugin 是 Claude Code 的擴充打包單位** —— 把原本要一個個手動放進 `.claude/` 的元件，包成一個可安裝、可分享、可版控的整體。

它可以包含 custom slash commands、specialized agents、hooks 與 MCP servers，並且能跨專案與團隊共用，提供一致的工具鏈與 workflow。實際上目前可貢獻的元件比這更多：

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

## 為什麼需要它

沒有 plugin 之前，要讓團隊共用一組 hook + agent + MCP 配置，只能各自複製檔案、各自維護。Plugin 把這些變成**有版本、有來源、可一鍵安裝／停用**的單位：

```shell
/plugin install github@claude-plugins-official
```


---

## 2. 安裝與加載範圍

安裝 plugin 時 Claude Code 會要求選擇一個 **installation scope（安裝範圍）**，
- 決定該 plugin 的啟用狀態被寫進哪一份 `settings.json`：

| Scope | 中文 | 狀態寫入檔案 | 生效範圍 | 版控 | 優先序 | 典型用途 |
| --- | --- | --- | --- | --- | --- | --- |
| **User** | 使用者級 | `~/.claude/settings.json` | 該使用者的所有專案 | 否 | 低 | 個人偏好，不分享 |
| **Project** | 專案級 | `<repo>/.claude/settings.json` | 此 repo 的所有 collaborator | ✅ commit 進 repo | 中 | 團隊共用同一套工具鏈 |
| **Local** | 本地級 | `<repo>/.claude/settings.local.json` | 這台機器 + 這個 repo | 自動 gitignore | 高 | 個人試用、臨時覆寫團隊設定 |
| **Managed** | 受管級 | `managed-settings.json` | 組織全體 | 由管理員下發 | 最高 | 政策強制，使用者無法修改或停用，且在 marketplace 中隱藏 |

> **優先序**：`Plugin defaults → User → Project → Local → Managed`，Managed 為最終裁決。
> 注意 **Project 蓋過 User** —— 在 `~/.claude/settings.json` 設 `false` 無法停用專案啟用的 plugin，
> 需改寫入 `.claude/settings.local.json`。

**檔案實體 vs 啟用狀態**：無論選哪個 scope，plugin 的實體檔案一律放在
`~/.claude/plugins/`（marketplace 的 git clone 與 cache 皆在此），scope 只影響
啟用狀態的落點。這也是為什麼 skill 沒出現時，慣用修法是
`rm -rf ~/.claude/plugins/cache` 後重啟並重裝。

---
### 加載優先序

各層級的設定會合併，優先序由`低到高`為：

```
Plugin defaults → User → Project → Local → Managed
```

#### ⭐當四層都有內容時，最終結果是四份的聯集；只有同一把 key 在多層出現，才輪到優先序上場
```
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

---
## 4. 生效時機

安裝或啟用後不一定立即生效，需看安裝摘要的回報：

| 摘要訊息 | 意義 |
| --- | --- |
| `Plugin is now active.` | 已在當前 session 掛載，無需動作 |
| `Run /reload-plugins to activate.` | 需手動 reload；若會使 prompt cache 失效，須改用 `/reload-plugins --force` |
| 載入失敗 | 詳情見 `/plugin` 的 **Errors** 分頁 |

透過 shell 的 `claude plugin install` 安裝時不在 session 內執行，
因此一律要等下次啟動或執行 `/reload-plugins` 才會載入。
可用 `--scope` 指定範圍，未指定時預設安裝到 user scope：

```shell
claude plugin install formatter@your-org --scope project
```

---
## 5. 設定格式
### ⭐settings.json内 => key的對照

| | `extraKnownMarketplaces` | `enabledPlugins` |
| --- | --- | --- |
| Key | marketplace 名稱 | `plugin-name@marketplace-name` |
| Value | object（描述來源） | boolean |
| 回答什麼 | catalog 在哪 | 這個 plugin 開/關 |
| 依賴關係 | 被 `enabledPlugins` 依賴 | key 裡的 `@marketplace` 必須是已知 marketplace |
---
### ⭐例子

- `enabledPlugins` 的 key 中 `@` 後面那段，就是 `extraKnownMarketplaces` 的 key，兩者必須對得上。
- 官方 marketplace（`claude-plugins-official`）因為會自動加入
    - 所以不需要在 `extraKnownMarketplaces` 宣告就能直接寫在 `enabledPlugins` 裡。
- 加入 marketplace **不等於安裝 plugin**——它只是註冊 catalog，讓你能瀏覽有什麼可用。
    - 所以 `extraKnownMarketplaces` 單獨存在時什麼都不會發生。

```jsonc
{
  // 1. 先讓 Claude Code 知道有這個 catalog 存在
  "extraKnownMarketplaces": {
    "my-team-tools": {
      "source": { "source": "github", "repo": "your-org/claude-plugins" }
    }
  },

  // 2. 再從 catalog 裡指名開啟哪些 plugin
  "enabledPlugins": {
    "formatter@my-team-tools": true,
    "experimental@my-team-tools": false
  }
}
```
