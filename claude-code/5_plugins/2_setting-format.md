---
title: Claude Code — Plugin 設定格式：extraKnownMarketplaces 與 enabledPlugins
aliases: [enabledPlugins, extraKnownMarketplaces, marketplace.json, plugin marketplace]
tags: [claude-code, plugins, marketplace, settings]
created: 2026-08-13
related:
  - "[[0_concept]]"
  - "[[3_marketplace-lifecycle]]"
  - "[[4_plugin-manifest-schema]]"
---

# Claude Code — Plugin 設定格式：extraKnownMarketplaces 與 enabledPlugins

> [!summary] TL;DR
> - **Marketplace** 是一份 plugin 目錄（catalog）：列出有哪些 plugin 可以裝、每個去哪裡取。它本身不含功能。
>     - 一個 git repo（或本地目錄、URL），裡面有 `.claude-plugin/marketplace.json`。
>     - 頂層 `name` 是 marketplace 名稱；`plugins` 陣列每一項是一個 plugin entry（`name`、`source`、`description`、`displayName`）。
> - 三層：marketplace → 多個 plugin → 每個 plugin 有多個元件（`skills/`、`agents/`、`hooks/`、`.mcp.json`）。
>     - 加入 marketplace **不等於安裝 plugin**，只是讓 Claude Code 知道這份目錄存在。
> - `settings.json` 裡對應兩個 key：
>     - `extraKnownMarketplaces`：註冊 marketplace，回答「目錄在哪」。
>     - `enabledPlugins`：開關個別 plugin；key 是 `<plugin-name>@<marketplace-name>`，`@` 後段必須是已知的 marketplace。
>     - 官方 marketplace `claude-plugins-official` 會自動加入，不用宣告。
> - marketplace entry 的 `name` 是 immutable slug：只想改顯示名稱用 `displayName`；真的要改 slug 得加 `renames` map。

---
## 1. Marketplace 的三層結構

marketplace 是 catalog，底下可以掛任意多個 plugin，每個 plugin 又包含多個元件。

```mermaid
flowchart TD
    M["marketplace: my-team-tools<br>.claude-plugin/marketplace.json"]
    P1["code-formatter<br>plugin.json"]
    P2["rag-eval<br>plugin.json"]
    P3["deploy-tools<br>plugin.json"]
    M --> P1
    M --> P2
    M --> P3
    subgraph C["元件（components）"]
        S["skills/"]
        A["agents/"]
        H["hooks/"]
        X[".mcp.json"]
    end
    P2 --> C
    K["enabledPlugins key<br>rag-eval@my-team-tools"]
    P2 -.->|"@ 前段"| K
    M -.->|"@ 後段"| K
```

- 第一層 marketplace 只是 catalog，第二層才是一個個 plugin，第三層是 plugin 裡的元件。
- 虛線：`enabledPlugins` 的 key 由 plugin 名稱和 marketplace 名稱組成，所以兩層的 `name` 都要對得上。

---
## 2. 設定格式總覽

### 2.1 settings.json 內兩個 key 的對照

| | `extraKnownMarketplaces` | `enabledPlugins` |
| --- | --- | --- |
| Key | marketplace 名稱 | `plugin-name@marketplace-name` |
| Value | object（描述來源） | boolean |
| 回答什麼 | catalog 在哪 | 這個 plugin 開/關 |
| 依賴關係 | 被 `enabledPlugins` 依賴 | key 裡的 `@marketplace` 必須是已知 marketplace |

---
### 2.2 例子

- `enabledPlugins` 的 key 中 `@` 後面那段，就是 `extraKnownMarketplaces` 的 key，兩者必須對得上。
- 官方 marketplace（`claude-plugins-official`）會自動加入
    - 所以不需要在 `extraKnownMarketplaces` 宣告，就能直接寫在 `enabledPlugins` 裡。
- 加入 marketplace **不等於安裝 plugin**：它只是註冊 catalog，讓你能瀏覽有什麼可用。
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

---
## 3. `enabledPlugins`

記錄「哪些 plugin 開著」，寫在各 scope 的 `settings.json`。

```jsonc
{
  "enabledPlugins": {
    "commit-commands@claude-plugins-official": true,
    "code-formatter@my-team-tools": false
  }
}
```

| 項目 | 說明 |
| --- | --- |
| Key 格式 | `<plugin-name>@<marketplace-name>` |
| Value | boolean |
| `plugin-name` 來源 | marketplace entry 的 `name` 欄位 |
| `marketplace-name` 來源 | 該 catalog 自身 `marketplace.json` 的 `name` |
| 合併語意 | object 逐 key 合併；boolean 為 scalar，由高優先序 scope 覆寫 |

---
### 3.1 `@` 的前段和後段

`@` 前段是 plugin 的 slug。
- 來源：marketplace catalog 的 `marketplace.json` 中，該 plugin entry 的 `name` 欄位

```jsonc
// 某個 marketplace repo 的 .claude-plugin/marketplace.json
{
  "name": "my-team-tools",              // ← @ 後段從這來
  "owner": { "name": "Team Platform" },
  "plugins": [
    {
      "name": "code-formatter",          // ← @ 前段從這來
      "displayName": "Code Formatter",   // ← UI 顯示用，跟 key 無關
      "source": "./plugins/formatter",
      "description": "Auto-format on save"
    }
  ]
}
```

---
### 3.2 name 不一致時的行為

`name` 在 marketplace entry 中是 **immutable slug**，一旦發佈就不可更改。
- 使用者是以該 slug 安裝的
- 改名會讓他們的安裝出現 `plugin-not-found`

| 情境 | 結果 | 正確做法 |
| --- | --- | --- |
| 想改 UI 上的顯示名稱 | — | 設定 `displayName`，不動 `name` |
| 真的必須改 slug | 既有安裝壞掉 | 在 `marketplace.json` 頂層加 `renames` map |
| `enabledPlugins` 的 `@` 後段對不上任何已知 marketplace | 該筆設定無效 | 檢查 Marketplaces 分頁的實際名稱 |

`renames` map 由 plugin loader 讀取：
- 在使用者下次 sync 時，透明地把舊 slug 改寫為新 slug

> [VERIFY] plugin.json 的 `name` 與 marketplace entry 的 `name` 不一致時，究竟以何者為準？
> - 官方文件強調的是 marketplace entry 的 slug
> - 但兩者衝突的具體行為未見明確描述

---
## 4. `extraKnownMarketplaces`

宣告「plugin 從哪裡來」。它和 `enabledPlugins` 是不同層次：
- **前者註冊 catalog**
- **後者開關個別 plugin**
- 兩者靠 `@` 後段對上

```jsonc
{
  "extraKnownMarketplaces": {
    "my-team-tools": {
      "source": { "source": "github", "repo": "your-org/claude-plugins" },
      "autoUpdate": true
    }
  }
}
```

---
### 4.1 Source types

| type | 用途 | 關鍵欄位 |
| --- | --- | --- |
| `github` | GitHub repo | `repo: "owner/name"` |
| `url` / `git` | 任意 git URL（GitLab、自架） | `url` |
| `git-subdir` | repo 的子目錄 | `url`, `path`, `ref`, `sha` |
| `directory` / 相對路徑 | 本地目錄，開發期用 | 路徑相對 marketplace root，**不可用 `../`** |
| archive | 壓縮檔 | `sha256` pin |

> [!warning] 相對路徑只在使用者以 **git 方式**加入 marketplace 時才解析得到。
> 若使用者是用直連 `marketplace.json` 的 URL 加入，相對路徑會失效。

<br/>

> **`hostPattern` 不是 source type**：它是 `strictKnownMarketplaces` 用來比對整台 host（如 GHES）的欄位，勿混淆。

---
### 4.2 `autoUpdate`

只有 `version` 不同，才會 trigger `autoUpdate`。

| 來源 | 預設值 |
| --- | --- |
| 官方 Anthropic marketplace | 啟用 |
| 第三方 marketplace | 停用 |
| seed 目錄（`CLAUDE_CODE_PLUGIN_SEED_DIR`）| 停用（唯讀，`git pull` 會失敗）|

- 管理員可在受管的 marketplace entry 上逐項設 `"autoUpdate": true`。
- 若想「手動管 Claude Code 更新、但保留 plugin 自動更新」：

```shell
export DISABLE_AUTOUPDATER=1
export FORCE_AUTOUPDATE_PLUGINS=1
```
