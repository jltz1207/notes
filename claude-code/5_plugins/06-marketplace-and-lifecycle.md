---
title: Claude Code — Marketplace 格式、改名與 /plugin 生命週期
aliases: [marketplace.json, plugin source, renames, reload-plugins, known_marketplaces.json, /plugin]
concept: plugins
topic: marketplace-and-lifecycle
tags: [claude-code, plugins, marketplace, slash-command]
created: 2026-12-24
related:
  - "[[01-plugin-essentials]]"
  - "[[02-install-step-by-step]]"
  - "[[03-auto-update]]"
  - "[[04-settings-keys]]"
  - "[[07-plugin-manifest]]"
---

# Claude Code — Marketplace 格式、改名與 `/plugin` 生命週期

> [!summary] TL;DR
> - `install` 的 `@marketplace` 是**查表用的 key**：除了官方的 `claude-plugins-official`，都要先 `marketplace add`。
> - `@` 後面是 `marketplace.json` 自報的 `name`，不是 repo 路徑：`anthropics/claude-code` 的名稱是 `claude-code-plugins`（實測）。
> - Entry 的 `name` 發佈後不要改。只想改顯示名稱用 `displayName`；一定要改就加 `renames`，使用者的設定會自動換成新名稱（實測）。
> - Entry 的 `name` 和 `plugin.json` 的 `name` 不同時：安裝和開關用前者，呼叫 skill 用後者。
> - 查問題用兩個指令：`plugin details` 看**實際載入了什麼**，`plugin validate` 看**寫得對不對**。
> - 更新順序：`marketplace update` → `plugin update` → `/reload-plugins`。

<br/>

> [!note] 查證
> - 查證日期：2026-12-24，Claude Code 2.1.332，Windows 11
> - 內容還原自 2026-08-13 的舊筆記，再對照官方文件 [marketplace-reference](https://code.claude.com/docs/en/plugins/marketplace-reference)、[host-marketplace](https://code.claude.com/docs/en/plugins/host-marketplace)、[cli-reference](https://code.claude.com/docs/en/plugins/cli-reference)、[discover-plugins](https://code.claude.com/docs/en/discover-plugins)。
> - 標「實測」的，用獨立的 `CLAUDE_CONFIG_DIR` 和本機測試 marketplace `lab-mkt` 跑過；其餘引自官方文件，未實測。

---
## 1. 安裝前要先 add marketplace 嗎？

### 1.1 看是哪一個 marketplace

| Marketplace | 要先 add？ | 原因 |
| --- | --- | --- |
| `claude-plugins-official` | ❌ 不用 | 第一次以互動模式啟動 Claude Code 時自動註冊 |
| `claude-community`（社群） | ✅ 要 | 要手動 `add` |
| 自建 / 團隊的，例如 `jason-plugins` | ✅ 要 | 同上 |

```text
# 官方：一行
/plugin install code-review@claude-plugins-official

# 其他：兩步
/plugin marketplace add anthropics/claude-plugins-community
/plugin install some-plugin@claude-community
```

- repo 是 `claude-plugins-community`，但 `@` 後面寫 `claude-community`（實測：`marketplace.json` 的 `name`）。

---
### 1.2 為什麼一定要兩步？

因為 `install` 裡的 `@marketplace` 是查表用的 key：
- Claude Code 要先有這張表：marketplace 已經 clone、`marketplace.json` 已經讀過。
- 才知道 `some-plugin` 對應的 source 在哪、要去哪裡抓檔案。
- 沒 add 就 install，等於查一張不存在的表。

實測，安裝一個沒有 add 過的 marketplace：

```text
✘ Failed to install plugin "a@no-such-mkt": Plugin "a" not found in marketplace "no-such-mkt". Your local copy may be out of date — try `claude plugin marketplace update no-such-mkt`.
```

- 訊息說「本機副本可能過期」，但真正的原因是**從來沒有 add 過**，照它的建議跑 `update` 沒有用。

註冊過的 marketplace 記在 `~/.claude/plugins/known_marketplaces.json`：
- **per user，不是 per project**：add 一次，所有專案都能用。

---
### 1.3 `marketplace add` 接受哪些來源？

| 來源 | 例子 |
| --- | --- |
| GitHub `owner/repo` | `jltz1207/jason-plugins`；加 `#ref` 固定 branch 或 tag |
| 完整 git URL | `https://gitlab.example.com/group/repo.git` |
| 本地目錄或檔案 | `./my-marketplace`；相對路徑要以 `./` 或 `../` 開頭，否則會被當成 `owner/repo` |
| hosted `marketplace.json` | `https://example.com/marketplace.json` |

- URL 一定要有 `https://`，否則會被當成 GitHub 的 `owner/repo` 而被拒絕。

---
### 1.4 完整例子

```text
/plugin marketplace add anthropics/claude-code
/plugin install commit-commands@claude-code-plugins
/commit-commands:commit
```

> [!note] 更正舊筆記
> 舊筆記第二行寫 `commit-commands@anthropics-claude-code`，是錯的。
> 實測：`anthropics/claude-code` 的 `marketplace.json` 頂層 `name` 是 `claude-code-plugins`。

---
## 2. `marketplace.json` 長什麼樣？

### 2.1 `@` 的前段和後段從哪裡來

```jsonc
// marketplace repo 的 .claude-plugin/marketplace.json（示意）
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

所以 `enabledPlugins` 的 key 是 `code-formatter@my-team-tools`。

- 頂層必填：`name`、`owner`、`plugins`。Entry 必填：`name`、`source`。
- `@` 後段對不上任何已知的 marketplace 時，那一筆 `enabledPlugins` 無效。到 `/plugin` → **Marketplaces** 確認實際名稱。

---
### 2.2 Entry 的 `source`：這個 plugin 去哪裡抓

這是 **plugin source**，和 `extraKnownMarketplaces` 的 **marketplace source**（見 [04-settings-keys.md](04-settings-keys.md) <u>Section 2.1</u>）是兩回事：前者說「單一 plugin 在哪」，後者說「目錄在哪」。

| 類型 | 用途 | 關鍵欄位 |
| --- | --- | --- |
| 相對路徑 | plugin 就在 marketplace repo 裡 | 以 `./` 開頭，相對於 marketplace root，**不可用 `../`** |
| `github` | GitHub repo | `repo: "owner/name"`、`ref`、`sha` |
| `url` | 任意 git URL（GitLab、自架） | `url`、`ref`、`sha` |
| `git-subdir` | 另一個 repo 的子目錄，例如 monorepo | `url`、`path`、`ref`、`sha` |
| `npm` | npm package | `package`、`version`、`registry` |
| `archive` | HTTPS 上的 zip | `url`、`sha256`（pin 住內容） |
| `command` | 執行一個指令，由它印出目錄 | `command`、`timeout`、`mode` |

- `sha` 是完整 40 字元的 commit SHA。`ref` 和 `sha` 都寫時，用 `sha`。
- `git` 和 `directory` 只能用在 marketplace source，不能寫在 entry 裡。舊筆記把兩者混在同一張表。
- `url` 這個名稱兩邊都有，意思不同：entry 裡是 git repo，marketplace source 裡是直連 `marketplace.json`。

> [!warning] 相對路徑要有 marketplace 的檔案才解析得到
> 使用者以 git、GitHub 或本地目錄加入時沒問題。
> 用直連 `marketplace.json` 的 URL 加入時，只會抓到那一個檔，相對路徑全部失效，要改用 `github` 或 `git-subdir`。

<br/>

> **`hostPattern` 不是 source type**：它是 `strictKnownMarketplaces` 用來比對整台 host（例如 GitHub Enterprise Server）的，見 [04-settings-keys.md](04-settings-keys.md) <u>Section 2.1</u>。

---
## 3. 兩個 `name` 不一樣時，哪個算數？

### 3.1 各管各的

Plugin 有兩個 `name`：marketplace entry 裡一個，`plugin.json` 裡一個。測試用的 `lab-mkt`，entry 叫 `off-entry`，`plugin.json` 叫 `rag-eval`：

```mermaid
flowchart LR
    E["marketplace.json 的 entry<br>name: off-entry"] --> E1["安裝：off-entry@lab-mkt"]
    E --> E2["enabledPlugins 的 key"]
    E --> E3["plugin list 顯示的名稱"]
    M["plugin.json<br>name: rag-eval"] --> M1["呼叫：/rag-eval:run-eval"]
```

- 左邊兩個檔案各自決定不同的東西，沒有誰蓋過誰。這解答了舊筆記留下的 `[VERIFY]`。
- 最省事的做法是兩個寫成一樣。

---
### 3.2 實測：用錯名稱會怎樣

`off-entry` 已啟用，改用 `plugin.json` 的名稱去停用：

```text
$ claude plugin disable rag-eval@lab-mkt
✘ Failed to disable plugin "rag-eval@lab-mkt": Plugin "rag-eval@lab-mkt" is already disabled
```

> [!warning] 訊息說「已停用」，其實還開著
> 執行後 `settings.json` 仍是 `"off-entry@lab-mkt": true`，`plugin list` 也顯示 enabled。要用 entry 的名稱才停得掉。

- 用 `rag-eval@lab-mkt` 安裝也會失敗，回報 `not found in marketplace`（實測）。

> [!note] 和舊筆記的差異
> 舊筆記寫「自 v2.1.195 起，`/plugin enable` 和 `/plugin disable` 兩個名稱都接受」。
> 實測 2.1.332 的 shell 指令 `claude plugin disable` 仍只認 entry 名稱。Session 內的 `/plugin disable` 未測。

---
## 4. 要改 plugin 的名稱怎麼辦？

### 4.1 先分清楚要改哪一個

| 想做什麼 | 做法 |
| --- | --- |
| 改 UI 上的顯示名稱 | 設 `displayName`，不動 `name` |
| 真的要改 `name` | 在 `marketplace.json` 頂層加 `renames` |

Entry 的 `name` 是 immutable slug（發佈後不應更改的識別碼）：使用者是用它安裝的，改了就找不到。

---
### 4.2 實測：有沒有 `renames` 的差別

使用者已安裝並啟用 `off-entry@lab-mkt`，作者把 entry 改名為 `new-entry`，然後使用者更新 marketplace：

```mermaid
flowchart TD
    A["作者改名：off-entry → new-entry"] --> B{"marketplace.json 有 renames 嗎"}
    B -->|"沒有"| C["failed to load<br>Plugin off-entry not found in marketplace lab-mkt"]
    B -->|"有：off-entry → new-entry"| D["enabledPlugins 自動改寫成<br>new-entry@lab-mkt: true"]
```

- 沒有 `renames` 時，使用者什麼都沒做，plugin 就壞了。
- 有 `renames` 時，使用者的 `settings.json` 會自動改寫，不用重裝。

```json
{
  "name": "lab-mkt",
  "owner": { "name": "J" },
  "renames": { "off-entry": "new-entry" },
  "plugins": [
    { "name": "new-entry", "source": "./plugins/off", "description": "d" }
  ]
}
```

---
### 4.3 `renames` 的規則

- 移除 plugin 時，把舊名稱對到 `null`，使用者的舊 key 會被清掉。
- **只加不刪**：再改名時加第二筆，不要改第一筆，Claude Code 會從最舊的名稱一路追下來。
- 改寫範圍是 user、project、local 的 `enabledPlugins` 和 `pluginConfigs`。Managed settings 改不到，要管理員自己改。
- 改完跑 `claude plugin validate .`，會抓出循環或指向不存在名稱的項目。

> `jason-plugins` 的 `wsl-sync` 改成 `sync` 時沒有用 `renames`，所以要手動換，見 [02-install-step-by-step.md](02-install-step-by-step.md) <u>Section 5</u>。

---
## 5. 查問題：`details` 還是 `validate`？

### 5.1 兩個指令回答不同的問題

| | `claude plugin details` | `claude plugin validate` |
| --- | --- | --- |
| 參數 | `<plugin>@<marketplace>` | 檔案路徑，例如 `./plugins/sync` |
| 對象 | 已安裝的 plugin（或用 `--plugin-dir` 載入的） | 磁碟上任意目錄，不必安裝 |
| 回答的問題 | Claude Code **實際載入**了什麼？ | 這份 manifest **寫得對不對**？ |
| 輸出 | 元件清單 + token 估算 | error / warning 清單 |
| 檢查 schema | ❌ | ✅ |
| 顯示 context 成本 | ✅ | ❌ |
| 何時用 | 安裝後確認、排查「東西沒出現」 | 開發中、push 前、CI |
| `--strict` | 沒有 | 把 warning 當成 error |

---
### 5.2 指令

```powershell
claude plugin details sync@jason-plugins
```

```powershell
claude plugin validate ./plugins/sync
```

也可以驗 cache 裡實際安裝的那一份，路徑**要包含版本目錄**：

```powershell
claude plugin validate "$HOME\.claude\plugins\cache\jason-plugins\sync\5b5afc5bbbd3"
```

> [!note] 更正舊筆記
> 舊筆記的路徑停在 plugin 名稱那一層。實測會失敗：`No manifest found in directory`，因為下一層是各個版本的目錄。

- `--strict` 會讓省略 `version` 的 plugin 驗證失敗，見 [07-plugin-manifest.md](07-plugin-manifest.md) <u>Section 5.2</u>。

---
## 6. `/plugin` 互動面板

不帶參數執行 `/plugin` 開啟面板，按 `Tab` 切換分頁：

| 分頁 | 內容 | 可以做什麼 |
| --- | --- | --- |
| **Discover** | 所有已註冊 marketplace 的可用 plugin | 瀏覽、安裝；看 **Will install** 清單 |
| **Installed** | 已安裝的 plugin，依 scope 分組（舊筆記） | enable / disable / update / uninstall；看 **Last used** 和 **Not used recently** |
| **Marketplaces** | 已註冊的來源 | 看實際的 marketplace 名稱、切換 auto-update、移除 |
| **Errors** | 載入失敗的詳情 | 診斷，例如 `Executable not found in $PATH` |

- 官方文件另外提到 **Built-in** 和 **Stats** 分頁；**Stats** 要該 session 有 `/skill-doctor` 才會出現。

> **`@` 後段要寫什麼，看 Marketplaces 分頁**：名稱由 `marketplace.json` 自報，不等於 repo 路徑。

---
## 7. 生命週期指令

### 7.1 Marketplace

```text
/plugin marketplace add anthropics/claude-plugins-community
/plugin marketplace list
/plugin marketplace update <marketplace-name>    # 更新本機的目錄
/plugin marketplace remove <marketplace-name>
```

> [!warning] `remove` 會連帶解除安裝從它安裝的所有 plugin
> 存下來的選項、secret 和資料也會刪掉。只想重新整理目錄，用 `update`。

---
### 7.2 Plugin

```text
/plugin install <plugin>@<marketplace>
/plugin list                                  # 列出版本、scope、狀態
/plugin disable <plugin>@<marketplace>        # 關閉，但保留安裝
/plugin enable <plugin>@<marketplace>
/plugin uninstall <plugin>@<marketplace>
```

更新要在 shell 執行：

```powershell
claude plugin update sync@jason-plugins
```

> [!note] 和舊筆記的差異
> 舊筆記寫 `/plugin update`。官方的 session 內指令表現在沒有 `update`，說明是在 shell 跑 `claude plugin`；面板的 **Installed** 分頁則有 **Update now**。

---
### 7.3 在 session 內安裝，scope 怎麼選

- `/plugin install <plugin>`（只有名稱）：打開詳情，讓你選 User / Project / Local。
- `/plugin install <plugin>@<marketplace>`：v2.1.339 起直接裝到 user scope，不再詢問。
- 在 shell 用 `--scope` 指定，見 [00-concept.md](00-concept.md) <u>Section 3</u>。

---
## 8. 更新之後，什麼時候要 reload？

### 8.1 更新的正確順序

```text
claude plugin marketplace update my-team-tools    ← 1. 先更新目錄
claude plugin update rag-eval@my-team-tools       ← 2. 再更新 plugin
/reload-plugins                                   ← 3. 最後讓 session 生效
```

Auto-update 開啟時，前兩步會自動做，第三步不會：
- 送出第一則訊息後，隨機等待最多十分鐘才開始更新。
- 有 plugin 更新時，會提示你跑 `/reload-plugins`，或等下次啟動。
- 執行中的 session 繼續用啟動時載入的版本，不會在你工作到一半時抽換元件（舊筆記的解釋：延遲是刻意設計）。

三個條件和實測見 [03-auto-update.md](03-auto-update.md)。

---
### 8.2 哪些情況要 reload

```mermaid
flowchart TD
    A["剛改了 plugin"] --> B{"怎麼改的"}
    B -->|"session 內 install，顯示 Plugin is now active."| C["不用 reload"]
    B -->|"在 /plugin 面板裡改"| D["關閉面板時自動 reload"]
    B -->|"shell 的 claude plugin install"| E["/reload-plugins"]
    B -->|"auto-update"| E
    B -->|"手動改 settings.json"| E
    D --> F{"會讓 prompt cache 失效嗎"}
    E --> F
    F -->|"不會"| G["已套用"]
    F -->|"會，例如增減 plugin 的 MCP server"| H["暫不套用，只顯示警告<br>要加 --force"]
```

- 在 session 外做的更動，都要自己 reload。
- `/reload-plugins --force` 的代價：下一則訊息要重新讀整段對話，不能用 cache。
