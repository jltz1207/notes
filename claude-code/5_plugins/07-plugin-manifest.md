---
title: Claude Code — Plugin Manifest（plugin.json）欄位、版本策略與驗證
aliases: [plugin.json, plugin manifest, defaultEnabled, plugin version, claude plugin validate]
concept: plugins
topic: plugin-manifest
tags: [claude-code, plugins, manifest, schema]
created: 2026-12-24
related:
  - "[[01-plugin-essentials]]"
  - "[[03-auto-update]]"
  - "[[06-marketplace-and-lifecycle]]"
---

# Claude Code — Plugin Manifest（`plugin.json`）欄位、版本策略與驗證

> [!summary] TL;DR
> - `plugin.json` **選填**：省略時自動探測元件，用資料夾名稱當 plugin 名稱（實測）。
> - 寫了就只有 `name` 必填，它是所有元件的 namespace 前綴，例如 `/sync:sync-wsl`。
> - 版本策略三選一：手動 bump、省略 `version` 用 commit SHA、marketplace 用 `sha` pin。寫了 `version` 卻不 bump，使用者就收不到更新。
> - `defaultEnabled: false` 讓 plugin 裝上但預設關閉；使用者自己的設定永遠優先。
> - **省略 `version` 和 CI 的 `--strict` 互相衝突**：2.1.332 會因為缺 `version` 的 warning 而失敗（實測）。
> - Plugin 可以用 `dependencies` 宣告依賴其他 plugin。

<br/>

> [!note] 查證
> - 查證日期：2026-12-24，Claude Code 2.1.332，Windows 11
> - 內容還原自 2026-08-13 的舊筆記，再對照官方文件 [manifest-reference](https://code.claude.com/docs/en/plugins/manifest-reference)、[loading](https://code.claude.com/docs/en/plugins/loading)、[dependencies](https://code.claude.com/docs/en/plugins/dependencies)。
> - 標「實測」的，在暫存目錄用測試 plugin 跑過；標「舊筆記」的，這次沒有在官方文件找到對應說法。其餘引自官方文件，未實測。

---
## 1. 一定要寫 `plugin.json` 嗎？

### 1.1 不寫也能用

實測：資料夾 `nomani/` 只有 `skills/run-eval/SKILL.md`，沒有 `plugin.json`，用 `--plugin-dir` 載入：

```text
nomani
  Source: nomani@inline
Component inventory
  Skills (1)  run-eval
```

- 名稱取自資料夾名稱 `nomani`，`skills/` 自動探測到。

| 項目 | 內容 |
| --- | --- |
| 路徑 | `<plugin-root>/.claude-plugin/plugin.json` |
| 是否必要 | 選填 |
| 省略時 | 自動探測預設位置的元件；以資料夾名稱當 plugin 名稱 |
| 什麼時候才要寫 | 要提供 metadata，或元件不放在預設路徑 |
| 唯一必填欄位 | `name` |

---
### 1.2 什麼放在哪裡

| 放什麼 | 位置 |
| --- | --- |
| `plugin.json` | `.claude-plugin/` 內，**只有這一個檔案** |
| `skills/`、`agents/`、`hooks/`、`commands/`、`.mcp.json` | plugin **根目錄** |

> [!warning] 元件放進 `.claude-plugin/` 會失效，而且沒有錯誤
> 實測：把 `skills/` 放進 `.claude-plugin/`，`validate` 照樣通過，只是輸出裡少了 `Provides: skills` 那一段。

---
## 2. `name`：唯一必填的欄位

- 型別是 string，慣例用 kebab-case。不能有空格、`@`、`:`。
- 作用一：plugin 的識別碼。
- 作用二：**所有元件的 namespace 前綴**。Plugin `plugin-dev` 的 agent `agent-creator`，顯示為 `plugin-dev:agent-creator`。
- 不要用 `claude-`、`anthropic-` 開頭：`validate` 會報 error，因為看起來像 Anthropic 官方的 plugin。

> **和 marketplace entry 的 `name` 是兩個欄位**：這裡的決定 namespace，entry 的決定 `enabledPlugins` 的 key。兩者不同時會怎樣，見 [06-marketplace-and-lifecycle.md](06-marketplace-and-lifecycle.md) <u>Section 3</u>。

---
## 3. 其他欄位（都是選填）

### 3.1 欄位一覽

| 欄位 | 型別 | 說明 |
| --- | --- | --- |
| `displayName` | string | UI 顯示名稱，可含空格，**不影響 namespace** |
| `version` | string | 版本字串，見 <u>Section 3.3</u> |
| `description` | string | 一句話說明用途 |
| `author` | object | `{ name, email, url }`，其中 `name` 必填 |
| `homepage` | string | 文件連結 |
| `repository` | string | 原始碼連結 |
| `license` | string | 授權識別碼，例如 `"MIT"` |
| `keywords` | array | 搜尋用標籤 |
| `metadata` | object | 自訂欄位，Claude Code **不讀取，也不影響行為** |
| `defaultEnabled` | boolean | 預設 `true`，見 <u>Section 4</u> |
| `dependencies` | array | 依賴的其他 plugin，見 <u>Section 6</u> |
| `experimental` | object | 裝還沒穩定的元件，見 <u>Section 3.4</u> |

- 官方文件還有 `engines`、`userConfig`、`network`、`icon` 等欄位，這裡沒有整理。

---
### 3.2 範例

```jsonc
// 最小：只有 name
{ "name": "rag-eval" }

// 較完整（示意）
{
  "name": "rag-eval",
  "displayName": "RAG Evaluation Toolkit",
  "description": "Faithfulness scoring and retrieval metrics",
  "author": { "name": "Jason", "url": "https://github.com/..." },
  "license": "MIT",
  "keywords": ["rag", "evaluation", "testing"],
  "defaultEnabled": false
}
```

> **為什麼沒有 `version`**：刻意省略，開發期用 commit SHA 當版本，每次 push 使用者都拿得到新版。穩定後再改成手動 bump。

---
### 3.3 版本策略三選一

| 策略 | 做法 | 適合 |
| --- | --- | --- |
| 手動 bump | 寫 `"version": "1.2.0"`，改動時遞增 | 使用者多，要控制發佈時機 |
| Commit SHA | **省略 `version`** | 內部使用或積極開發中：每個 commit 就是新版本 |
| Marketplace pin | entry 的 `source` 寫 `sha`，固定在某個 commit | 要先過 code review，也方便快速 rollback |

- 版本的判斷順序：`plugin.json` 的 `version` → marketplace entry 的 `version` → commit SHA。

> [!warning] 寫了 `version` 卻不 bump，等於凍結使用者的版本
> `claude plugin update` 和 auto-update 都會因為版本相同而略過，實測見 [03-auto-update.md](03-auto-update.md) <u>Section 3</u>。

<br/>

> 推論：用 `sha` pin 時，`plugin.json` 最好也省略 `version`。否則換了 `sha`，算出來的版本仍然相同，使用者一樣收不到。

---
### 3.4 `experimental`

- 涵蓋 themes、monitors，以及 evals 的目錄設定。
- 為什麼獨立出來：這些元件的 manifest schema 還可能變動。
- 寫在頂層目前仍可運作，但 `validate` 會警告（實測）：

```text
themes: 'themes' is an experimental component; declare it under 'experimental.themes' instead of at the top level. Top-level still loads for now but will be removed in a future release.
```

---
## 4. `defaultEnabled`：裝上，但先不要開

### 4.1 什麼時候用

適合會產生額外成本或擴大權限範圍的 plugin，例如會連外部服務的。

實測，安裝一個 `"defaultEnabled": false` 的 plugin：

```text
✔ Successfully installed plugin: off-entry@lab-mkt (scope: user). This plugin is disabled by default — enable it with: claude plugin enable off-entry@lab-mkt
```

- 安裝時就在 user settings 寫入 `"off-entry@lab-mkt": false`。
- 開啟方式：`claude plugin enable <plugin>@<marketplace>`，或在 `/plugin` 面板開。
- 舊筆記：需要 v2.1.154+，更早的版本忽略這個欄位，安裝時直接啟用。

---
### 4.2 哪個設定勝出

由高到低：

1. **使用者的 `enabledPlugins`**：任何 scope 都算。一旦寫入，更新後仍然有效（舊筆記：重裝後也有效）。
2. **依賴需求**：另一個啟用的 plugin 依賴它時，即使它寫 `false`，也會跟著啟用。
3. **Marketplace entry 的 `defaultEnabled`**：蓋過 `plugin.json` 的值。
4. **`plugin.json` 的 `defaultEnabled`**：作者的預設意圖。

> 原則：使用者的明確選擇，永遠優先於作者的預設值。

- 所以之後的版本改了 `defaultEnabled`，不會影響既有使用者：安裝時已經替他們寫入一筆設定了。

---
## 5. 驗證：`claude plugin validate`

### 5.1 寫錯時會怎樣

實測（2.1.332）：

| 寫錯的地方 | `validate` | 執行時 |
| --- | --- | --- |
| `"keywords": "rag"`（應為 array） | ✘ error，exit 1 | 仍可載入，忽略該欄位，`plugin list` 顯示 `malformed and ignored` |
| `"experimental": "x"`、`"metadata": "y"`（應為 object） | ⚠ warning：`It will be ignored at load time` | 仍可載入 |
| 拼錯欄位名：`licence` | ⚠ warning：`did you mean 'license'?` | 未測；訊息說會忽略 |

> [!note] 和舊筆記的差異
> 舊筆記寫「多數欄位型別錯誤會讓 plugin **無法載入**」。`keywords` 現在不會了，`plugin list` 的訊息也說明是舊版才拒絕：`Earlier versions of Claude Code refused this plugin`。
> 只測了 `keywords`，其他欄位未測。

---
### 5.2 CI 要不要加 `--strict`？

`--strict` 把 warning 也當成 error，可以在發佈前抓出：
- 拼錯的欄位名
- 從其他工具的 manifest 殘留下來的欄位

這些在執行時不會導致載入失敗，所以不加 `--strict` 就不會發現。

> [!warning] 省略 `version` 的 plugin 過不了 `--strict`
> 實測 `jason-plugins` 的 `sync`，它刻意省略 `version`：
> ```text
> ⚠ Found 1 warning:
>   ❯ version: No version specified. Consider adding a version following semver (e.g., "1.0.0")
> ✘ Validation failed (--strict treats warnings as errors)
> ```

```mermaid
flowchart TD
    A{"plugin.json 有寫 version 嗎"} -->|"有，每次發佈都 bump"| B["CI 用 validate --strict"]
    A -->|"沒有，例如 sync 用 commit SHA"| C["CI 用 validate，不加 --strict<br>自己看 warning 清單"]
```

- 不要為了通過 `--strict` 隨手補一個 `version`：之後忘記 bump，使用者就停在舊版。

---
## 6. 依賴其他 plugin：`dependencies`

```json
{
  "name": "deploy-kit",
  "version": "3.1.0",
  "dependencies": [
    "audit-logger",
    { "name": "secrets-vault", "version": "~2.1.0" }
  ]
}
```

- 每一項可以是 `"name"`、`"name@marketplace"`，或 `{ name, marketplace, version }`。
- 只寫名稱時，在同一個 marketplace 裡找。
- 安裝時會一併安裝並啟用依賴的 plugin，成功訊息會列出來。
- 解除安裝時，自動裝上的依賴會留著，要跑 `claude plugin prune` 清掉。
- 預設不會從**別的** marketplace 安裝依賴，要在 `marketplace.json` 設 `allowCrossMarketplaceDependenciesOn`。

> [!note] 舊筆記的 `[VERIFY]` 已解決
> - 舊筆記寫「依賴宣告官方文件未記載」，欄位名稱待查。現在官方有專頁，欄位就是 `dependencies`。
> - 舊筆記另外記了兩點，這次未重新查證：
>     - v2.1.110 修復「marketplace entry 省略依賴時，仍以 `plugin.json` 為準」的行為。
>     - 相關討論在 `anthropics/claude-code` 的 issue 48864。
