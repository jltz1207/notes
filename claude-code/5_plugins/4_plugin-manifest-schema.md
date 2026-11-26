---
title: Claude Code — Plugin Manifest（plugin.json）完整 Schema
aliases: [plugin.json, plugin manifest, defaultEnabled]
tags: [claude-code, plugins, manifest, schema]
created: 2026-08-13
related:
  - "[[0_concept]]"
  - "[[2_setting-format]]"
  - "[[3_marketplace-lifecycle]]"
---

# Claude Code — Plugin Manifest（`plugin.json`）完整 Schema

> [!summary] TL;DR
> - `plugin.json` 放在 `<plugin-root>/.claude-plugin/`，**選填**；省略時自動探測元件、用資料夾名當 plugin 名。
>     - `.claude-plugin/` 裡只放 `plugin.json`；`skills/`、`agents/` 等元件目錄放 plugin 根目錄，放錯會失效。
> - 唯一必填欄位是 `name`：它是所有元件的 namespace 前綴（如 `plugin-dev:agent-creator`），和 marketplace entry 的 `name`（`enabledPlugins` 的 slug）是兩個欄位。
> - 版本策略三選一：手動 bump `version`、省略 `version` 走 commit-SHA、marketplace 用 `source.sha` pin。宣告了 `version` 卻不 bump，使用者就收不到更新。
> - `defaultEnabled: false`（v2.1.154+）讓 plugin 裝上但預設關閉；使用者在 `enabledPlugins` 的明確設定永遠優先。
> - `claude plugin validate --strict` 把 warning 視為 error，CI 一律加上。

---
## 1. 定位與位置

| 項目 | 內容 |
| --- | --- |
| 路徑 | `<plugin-root>/.claude-plugin/plugin.json` |
| 是否必要 | **選填** |
| 省略時的行為 | 自動探測預設位置的組件；以資料夾名稱作為 plugin 名稱 |
| 何時才需要寫 | 需提供 metadata、或需自訂組件路徑時 |
| 唯一必填欄位 | `name` |

---
### 1.1 目錄擺放規則

| 放什麼 | 位置 | 說明 |
| --- | --- | --- |
| `plugin.json` | `.claude-plugin/` 內 | **只有這一個檔案**放這裡 |
| `skills/` `agents/` `hooks/` `commands/` `.mcp.json` | plugin **根目錄** | 放進 `.claude-plugin/` 會失效 |

> **常見錯誤**：官方文件將「把組件目錄放進 `.claude-plugin/`」列為常見錯誤。
> 記憶法：`.claude-plugin/` 是**身分證**，不是**行李箱**。

---
## 2. `name` — 唯一必填欄位

| 屬性 | 內容 |
| --- | --- |
| 型別 | string |
| 慣例 | kebab-case |
| 作用一 | plugin 的唯一識別碼 |
| 作用二 | **所有組件的 namespace 前綴** |
| 範例 | plugin `plugin-dev` 的 agent `agent-creator` → 顯示為 `plugin-dev:agent-creator` |

> ⚠️ **和 marketplace entry 的 `name` 是兩個不同欄位**：
> - `plugin.json` 的 `name` → 決定 namespace
> - marketplace entry 的 `name` → 決定 `enabledPlugins` 的 key（immutable slug）
>
> 兩者可以不一致。
> - 自 v2.1.195 起，`/plugin enable` 與 `/plugin disable` 兩個名稱都接受
> - 更早版本會回報 `already disabled`，實際上卻沒停用

---
## 3. Metadata 欄位（皆選填）

| 欄位 | 型別 | 說明 |
| --- | --- | --- |
| `displayName` | string | UI 顯示名稱，可含空格，**不參與 namespace** |
| `version` | string | Semantic version；見 <u>Section 3.1</u> |
| `description` | string | 一句話用途說明 |
| `author` | object | `{ name, email, url }` |
| `homepage` | string | 文件連結 |
| `repository` | string | 原始碼連結 |
| `license` | string | 授權識別碼，如 `"MIT"` |
| `keywords` | array | 探索用標籤 |
| `metadata` | object | 自訂欄位，Claude Code **不讀取、不影響行為** |
| `defaultEnabled` | boolean | 預設 `true`；見 <u>Section 4</u> |

---
### 3.1 版本策略三選一

| 策略 | 做法 | 適用 |
| --- | --- | --- |
| 手動 bump | 設 `"version": "1.2.0"`，改動時遞增 | 使用者數量多、需要可控釋出 |
| Commit-SHA | **省略 `version`** | 內部或積極開發中；每個 commit 即新版本 |
| Marketplace pin | catalog 用 `source.sha` 覆寫 manifest | 需要 code review 把關與快速 rollback |

> [!warning] 宣告了 `version` 卻不 bump，等於凍結使用者的版本：
> `/plugin update` 與 auto-update 都會因版本相同而略過。

---
## 4. `defaultEnabled` 的設計理念

讓 plugin「裝上但預設關閉」，由使用者主動開啟。

| 項目 | 內容 |
| --- | --- |
| 預設值 | `true` |
| 設 `false` 的效果 | 安裝後處於停用狀態 |
| 使用者如何開啟 | `claude plugin enable <plugin>` 或 `/plugin` 介面 |
| 適用情境 | 會產生額外成本或權限範圍的 plugin，例如連接外部服務者 |
| 版本需求 | **v2.1.154+**；更早版本忽略此欄位並在安裝時直接啟用 |

---
### 4.1 優先序 — 哪個設定勝出

| 優先序 | 來源 | 說明 |
| --- | --- | --- |
| 1（最高） | 使用者的 `enabledPlugins` 設定 | 任何 scope 皆可；**一旦寫入就跨更新與重裝持續有效** |
| 2 | 依賴需求 | 被另一個 active plugin 依賴時，Claude Code 於安裝/啟用時寫入 `true` |
| 3 | marketplace entry 的 `defaultEnabled` | 覆寫 `plugin.json` 的值 |
| 4（最低） | `plugin.json` 的 `defaultEnabled` | 作者的預設意圖 |

> 理念：**使用者的明確選擇永遠優先於作者的預設值。**
> - 所以在後續版本改動 `defaultEnabled`，不會翻轉既有使用者的狀態
> - 因為他們已經有一筆顯式設定了

---
## 5. 驗證行為（`claude plugin validate`）

| 錯誤類型 | 執行期行為 | validate 回報 |
| --- | --- | --- |
| 多數欄位型別錯誤 | **plugin 無法載入** | error（例：`keywords` 給了 string 而非 array）|
| `experimental` / `metadata` 非 object | 忽略該值，plugin 仍可載入 | warning |

```shell
claude plugin validate ./my-plugin --strict
```

`--strict` 把 warning 視為 error。**CI 一律加這個旗標**：
- 在發佈前抓出拼錯的欄位名
- 或從其他工具 manifest 殘留下來的欄位
- 即使它們在執行期不會導致載入失敗

---
## 6. `experimental` 鍵

| 項目 | 內容 |
| --- | --- |
| 涵蓋組件 | themes、monitors |
| 為何獨立 | 這些組件的 manifest schema 在穩定前可能隨版本變動 |
| 遷移狀態 | 宣告在頂層仍可運作，但 `validate` 會警告，未來版本將調整 |

---
## 7. 最小可用範例

```jsonc
// 最小：只有 name
{ "name": "rag-eval" }

// 完整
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

> **為什麼上例沒有 `version`**：刻意省略，開發期用 commit-SHA 策略（<u>Section 3.1</u>）。
> - 每次 push，使用者都能拿到新版
> - 穩定後再改為手動 bump

---
## 8. 未收錄事項

`plugin.json` 的 **plugin 間依賴宣告**目前官方文件未記載。不過：
- v2.1.110 已修復「marketplace entry 省略依賴時仍依 plugin.json 為準」的行為
- `/plugin install` 會列出自動安裝的依賴 plugin

> [VERIFY] 依賴欄位的確切名稱與 schema。
> 相關討論：anthropics/claude-code issue #48864。
