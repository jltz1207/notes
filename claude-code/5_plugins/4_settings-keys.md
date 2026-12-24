---
title: Claude Code — settings.json 的 Plugin 設定：extraKnownMarketplaces 與 enabledPlugins
aliases: [extraKnownMarketplaces, enabledPlugins, plugin settings, strictKnownMarketplaces, pluginConfigs]
concept: plugins
topic: settings-keys
tags: [claude-code, plugins, marketplace, settings]
created: 2026-12-18
related:
  - "[[0_concept]]"
  - "[[1_plugin-essentials]]"
  - "[[3_auto-update]]"
  - "[[6_marketplace-and-lifecycle]]"
---

# Claude Code — settings.json 的 Plugin 設定

> [!summary] TL;DR
> - `extraKnownMarketplaces` 說明**去哪裡找** plugin：它只會 clone marketplace，不會安裝任何 plugin。
> - `enabledPlugins` 說明**要開哪些** plugin：key 寫成 `<plugin>@<marketplace>`，值是 `true` 或 `false`。
> - 寫在 **user** settings 的 `true`：plugin 還沒裝時，Claude Code 啟動後會自動下載。寫在 **project** `.claude/settings.json` 的 `true`：不會自動裝。
> - `autoUpdate` 只更新**已安裝**的 plugin。marketplace 新增的 plugin，要另外加進 `enabledPlugins`。
> - 其他 plugin 相關的 key 大多只能寫在 managed settings（企業管理用）。個人常用的只有 `pluginConfigs`、`syncClaudeAiPlugins`、`skillOverrides`。

> [!note] 查證
> - 查證日期：2026-12-18，Claude Code 2.1.332，Windows 11
> - 來源：code.claude.com 的 `settings`、`settings-reference`、`plugins/loading`、`plugin-marketplaces`、`discover-plugins`。
> - 「實測」指這台電腦 `~/.claude/settings.json` 的實際內容。
> - <u>Section 3</u>、<u>Section 5</u> 有部分內容只讀到官方文件的摘要，沒有讀到原文，已標「未逐字查證」。

---
## 1. 一份實際的設定

以下是這台電腦 `~/.claude/settings.json` 和 plugin 相關的部分（實測，2026-12-18）。它是由 `~/dotfiles/claude/settings.shared.json` 合併進來的：

```json
{
  "enabledPlugins": {
    "sync@jason-plugins": true,
    "markdown-tools@jason-plugins": true,
    "repo-learning@jason-plugins": true,
    "skh@jason-plugins": true,
    "dev-tools@jason-plugins": true,
    "session-tools@jason-plugins": true
  },
  "extraKnownMarketplaces": {
    "jason-plugins": {
      "source": { "source": "github", "repo": "jltz1207/jason-plugins" },
      "autoUpdate": true
    }
  }
}
```

```mermaid
flowchart LR
    A["extraKnownMarketplaces: jason-plugins"] -->|"clone jltz1207/jason-plugins"| B["~/.claude/plugins/marketplaces/jason-plugins"]
    C["enabledPlugins: skh@jason-plugins = true"] -->|"在 marketplace.json 找 skh"| B
    B -->|"下載到 cache"| D["~/.claude/plugins/cache/jason-plugins/skh/commit-hash/（示意）"]
    D --> E["/skh:init-log 可用"]
```

- `@jason-plugins` 這個後綴，要和 `extraKnownMarketplaces` 的 key `jason-plugins` 一致。
- 兩個 key 分工：一個說明 plugin 從哪裡來，一個說明要開哪些。只寫其中一個不會安裝任何東西。

---
## 2. `extraKnownMarketplaces`

格式是一個 object，key 是 marketplace 名稱，值包含 `source` 和可選的 `autoUpdate`。

---
### 2.1 `source` 的種類

| `source` | 必填 | 選填 | 用途 |
|---|---|---|---|
| `github` | `repo` | `ref`、`path`、`sparsePaths` | GitHub repo，例如 `jltz1207/jason-plugins` |
| `git` | `url` | `ref`、`path`、`sparsePaths` | 其他 git host |
| `url` | `url` | `headers`、`headersHelper` | 直接指向 `marketplace.json`；relative path 的 plugin 無法解析 |
| `directory` | `path` | — | 本機資料夾（內有 `.claude-plugin/marketplace.json`），適合開發時測試 |
| `file` | `path` | — | 本機的 `marketplace.json` 檔 |
| `settings` | `name`、`plugins` | — | 直接在 settings 裡寫 plugin 目錄 |

- `npm` 目前不能用，載入時會報錯 "not yet implemented"。
- `hostPattern`、`pathPattern`、`skills-dir` 只能用在 managed 的 allowlist/blocklist（見 <u>Section 5</u>），寫在這裡會載入失敗。
- 以上整理自官方文件的摘要，未逐字查證。

本機開發時，用 `directory` 指向 local clone，改完不必 push 就能測（未實測）：

```json
"extraKnownMarketplaces": {
  "jason-plugins": {
    "source": { "source": "directory", "path": "C:\\Users\\jthlee\\Documents\\Jason-codespace\\dev\\jason-plugins" }
  }
}
```

---
### 2.2 `autoUpdate`

是否自動更新，依序看三個地方，先找到的為準：
1. settings 裡 `extraKnownMarketplaces` 該 marketplace 的 `autoUpdate`。
2. `~/.claude/plugins/known_marketplaces.json` 裡的 `autoUpdate`（`/plugin` → Marketplaces 切換時寫入的就是這裡）。
3. 預設值：官方 marketplace 和從 claude.ai 加入的預設開啟，其他預設關閉。

所以 `jason-plugins` 一定要寫 `"autoUpdate": true`，不然不會自動更新。詳細流程見 [3_auto-update.md](3_auto-update.md)。

---
### 2.3 寫在 project 檔的情況

寫在 repo 的 `.claude/settings.json` 時，要使用者接受 folder trust 之後才生效。cloud session 不會加入這些 marketplace。

---
## 3. `enabledPlugins`

```json
"enabledPlugins": {
  "skh@jason-plugins": true,
  "journal@jason-plugins": false
}
```

- `true`：啟用。`false`：停用，但保留安裝。
- 不在 marketplace 裡的 plugin，後綴有其他值：`@inline`（`--plugin-dir` 載入）、`@skills-dir`、`@synced`（從 claude.ai 同步）。
- `/plugin install` 做的事，就是在 user settings 寫入 `true` 再下載。

---
### 3.1 多層設定怎麼決定

每個 plugin 分開判斷，以提到它的最高優先層為準。優先序由低到高：

`--add-dir` → user → project → local → `--settings` flag → managed

- managed 寫 `true` 是強制開啟，寫 `false` 是禁止安裝，其他層都蓋不過。
- 合併方式：`enabledPlugins` 逐 key 合併，同一個 key 的 boolean 由高優先層覆寫。
- project 蓋過 user：要在自己電腦停用 project 開啟的 plugin，寫進 `.claude/settings.local.json`。

---
### 3.2 還沒安裝時：自動裝還是不裝

```mermaid
flowchart TD
    A["skh@jason-plugins: true"] --> B{"寫在哪一層"}
    B -->|"~/.claude/settings.json"| C["啟動後背景下載，不詢問，下載完 reload"]
    B -->|"未被 git 追蹤的 .claude/settings.local.json"| C
    B -->|"--settings flag 或 managed"| C
    B -->|"repo 的 .claude/settings.json"| D["不下載；/plugin Errors 顯示 isn't installed here"]
    D --> E["每人自己跑 claude plugin install skh@jason-plugins --scope project"]
```

- 只有這四種來源寫 `true` 時，Claude Code 才會從外部下載 plugin。這一句官方原文是："fetches a plugin with an external source only when one of these sources sets the plugin to `true`"。
- project 檔不會自動下載，因為檔案來自 repo，可能是別人 commit 的。plugin 可以帶 hook 和 script，clone 下來就自動裝太危險（這是推論，文件沒有寫理由）。
- user settings 自動下載的那一段，我只讀到摘要，未逐字查證，也未實測。

---
### 3.3 新 plugin 不會跟著 autoUpdate 出現

```mermaid
flowchart LR
    A["push：jason-plugins 新增 session-tools"] --> B{"enabledPlugins 有 session-tools@jason-plugins 嗎"}
    B -->|"有"| C["下次啟動自動安裝"]
    B -->|"沒有"| D["autoUpdate 只更新已安裝的，session-tools 不會出現"]
```

- 解法：新增或刪除 plugin 時，同步更新 dotfiles 的 `settings.shared.json`（已寫進 CLAUDE.md 規則）。
- 刪除 plugin 時只拿掉 `enabledPlugins` 那一行，`installed_plugins.json` 可能還有紀錄，要 `/plugin uninstall`（未實測）。

---
## 4. 個人用得到的其他 key

| Key | 可寫的層 | 作用 | 例子 |
|---|---|---|---|
| `pluginConfigs` | user、managed | 存 plugin `userConfig` 對話框裡非敏感的答案，key 是 plugin ID；project/local 會被忽略 | `{"deployer@acme-tools": {"options": {"api_endpoint": "https://api.example.com"}}}` |
| `syncClaudeAiPlugins` | user、local、managed、`--settings` | `false` 時不同步 claude.ai 上的 plugin | `false` |
| `syncClaudeAiSkills` | user、local、managed、`--settings` | `false` 時不同步 claude.ai 上的 skill | `false` |
| `skillOverrides` | 任何檔 | 個別 skill 的可見度：`on`、`name-only`、`user-invocable-only`、`off`；**對 marketplace 安裝的 plugin 無效** | `{"deploy": "off"}` |
| `prependPlugins` / `appendPlugins` | user、managed | 指定一些 plugin 的 mod，在所有使用者 mod 之前或之後執行 | `["acme-guard@acme-tools"]` |
| `disableAllHooks` | 任何檔 | 關掉所有 hook，包括 plugin 帶的 hook | `true` |

- 別名（v2.1.232+）：`additionalMarketplaces` 等於 `extraKnownMarketplaces`。兩個都寫時，以正式名稱為準。
- 以上整理自官方文件摘要，未逐字查證。

---
## 5. 只能寫在 managed settings 的 key

這些是企業或 IT 用來管控 plugin 的，個人設定檔寫了也不會生效：

| Key | 作用 |
|---|---|
| `strictKnownMarketplaces` | marketplace allowlist；空陣列會連官方 marketplace 都封鎖。別名 `allowedMarketplaces` |
| `blockedMarketplaces` | marketplace blocklist |
| `pluginSuggestionMarketplaces` | 哪些 marketplace 的 plugin 可以出現在安裝建議 |
| `pluginTrustMessage` | 在 plugin 信任警告裡加一段說明文字 |
| `disableCommandPluginSources` | 封鎖 command 類型的 plugin source 和 `headersHelper` |
| `strictPluginOnlyCustomization` | 只允許從 plugin 載入 skills/agents/hooks/mcp，封鎖 user 和 project 的同類設定 |
| `allowManagedHooksOnly` | 只執行 managed、SDK 和強制開啟的 plugin 的 hook |
| `allowManagedPermissionRulesOnly` | 只用 managed 的權限規則；marketplace plugin 的 skill `allowed-tools` 也會被忽略 |
| `channelsEnabled` / `allowedChannelPlugins` | 開放 channels，以及允許哪些 channel plugin |

- 整理自官方文件摘要，未逐字查證，也未實測（這台電腦沒有 managed settings）。
- 相關環境變數：`CLAUDE_CODE_SYNC_PLUGINS`、`CLAUDE_CODE_PLUGIN_CACHE_DIR`、`CLAUDE_CODE_PLUGIN_SEED_DIR`。寫在 project 或 local 的 `env` 裡會被忽略。

---
## Self-Test

1. 只在 `~/.claude/settings.json` 寫了 `extraKnownMarketplaces.jason-plugins`，沒有寫 `enabledPlugins`，會裝哪些 plugin？
<details><summary>答案</summary>

一個都不會裝，只會 clone marketplace。要裝 plugin，得在 `enabledPlugins` 寫 `"<plugin>@jason-plugins": true`。
</details>

2. 在 repo 的 `.claude/settings.json` 寫了 `"skh@jason-plugins": true`，同事 clone 下來後會自動安裝嗎？
<details><summary>答案</summary>

不會。project 檔的 `true` 不會觸發下載，`/plugin` 的 Errors 分頁會顯示 "isn't installed here"。同事要先接受 folder trust，再自己跑 `claude plugin install skh@jason-plugins --scope project`。
</details>

3. `jason-plugins` 已設 `"autoUpdate": true`，push 了一個新 plugin `foo`，其他裝置會自動出現 `foo` 嗎？
<details><summary>答案</summary>

不會。`autoUpdate` 只更新已安裝的 plugin。要在 `enabledPlugins`（例如 dotfiles 的 `settings.shared.json`）加上 `"foo@jason-plugins": true`。
</details>

4. project 開啟了某個 plugin，你只想在自己電腦停用它，要寫在哪裡？
<details><summary>答案</summary>

寫在 `.claude/settings.local.json`，設成 `false`。local 的優先序高於 project；寫在 user settings 會被 project 蓋過。
</details>

5. 想用 `skillOverrides` 隱藏 `skh` 裡的某個 skill，有效嗎？
<details><summary>答案</summary>

無效。文件說 `skillOverrides` 對 marketplace 安裝的 plugin 不適用。要隱藏的話，只能停用整個 plugin，或修改 plugin 本身。
</details>
