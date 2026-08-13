# 📌Plugin Marketplace 
## 做法 （需要先add marketplace?）
- 視 marketplace 而定——官方那個不用，其他都要。

| Marketplace | 需要先 add？ | 原因 |
| --- | --- | --- |
| `claude-plugins-official` | ❌ 不用 | 首次以互動模式啟動 Claude Code 時自動註冊 |
| `claude-community`（社群） | ✅ 要 | 需手動 `add` |
| 自建 / 團隊 catalog | ✅ 要 | 同上 |

```shell
# 官方：一行搞定
/plugin install code-review@claude-plugins-official

# 其他：兩步
/plugin marketplace add anthropics/claude-plugins-community
/plugin install some-plugin@claude-community
```
---
### 為什麼一定要兩步

因為 `install` 指令裡的 `@marketplace` 是**查表用的 key**。Claude Code 必須先有這張表（catalog 已 clone、`marketplace.json` 已讀過），才知道 `some-plugin` 對應的 source 在哪、要去哪裡抓檔案。沒 add 就 install，等於查一個不存在的表 → 找不到 marketplace。

註冊過的 catalog 記在 `~/.claude/plugins/known_marketplaces.json`，**per user 而非 per project**——所以 add 過一次，之後所有專案都不用再 add。

---
# 📌slash command
`/plugin` 有兩種用法：
1. 不帶參數開互動面板
2. 帶子指令直接執行

---
## 零、Debug
```
1. 
claude plugin details study-notes@jason-plugins

2.
# 驗你的原始碼
claude plugin validate ./study-notes --strict

# 驗 cache 裡實際安裝的那份
claude plugin validate ~/.claude/plugins/cache/jason-plugins/study-notes --strict
```

| 面向 | `claude plugin details` | `claude plugin validate` |
| --- | --- | --- |
| 參數 | `<plugin>@<marketplace>` 識別碼 | 檔案系統路徑（`./my-plugin`） |
| 對象 | cache 裡已安裝的副本 | 磁碟上任意目錄，未安裝也可 |
| 前提 | 必須已 install | 不需要 install |
| 回答的問題 | 「Claude Code **實際載入**了什麼？」 | 「這份 manifest **寫得對不對**？」 |
| 輸出 | 元件 inventory + token 成本估算 | error / warning 清單 |
| 檢查 schema 正確性 | ❌ | ✅ |
| 顯示 context 成本 | ✅ | ❌ |
| 典型使用時機 | 安裝後確認、排查「東西沒出現」 | 開發中、push 前、CI |
| `--strict` | 無此選項 | 把 warning 視為 error |

---
## 一、互動面板

```
/plugin
```
不帶參數執行 `/plugin` 開啟面板，按 `Tab` 循環以下四個分頁：
| 分頁 | 內容 | 可執行操作 |
| --- | --- | --- |
| **Discover** | 所有已註冊 marketplace 的可用 plugin | 瀏覽、安裝；查看 Context cost 與 **Will install** 清單 |
| **Installed** | 已安裝的 plugin，依 scope 分組 | `enable` / `disable` / `uninstall`；查看 **Last used** 與 **Not used recently** |
| **Marketplaces** | 已註冊的 catalog 來源 | 查看實際 marketplace 名稱、切換 auto-update、移除 catalog |
| **Errors** | 載入失敗的詳情 | 診斷（如 `Executable not found in $PATH`）|

> 💡 **Marketplaces** 分頁是確認 `enabledPlugins` key 中 `@` 後段的正確來源——
> catalog 名稱由 `marketplace.json` 自報，不等於 repo 路徑。

---
## 二、Marketplace 管理

```shell
/plugin marketplace add anthropics/claude-plugins-community # GitHub 的 owner/repo
/plugin marketplace list
/plugin marketplace update <marketplace-name>    # 更新 catalog到最新版本
/plugin marketplace remove <marketplace-name>
```

`/plugin marketplace add` 接受 GitHub 的 `owner/repo` 簡寫、完整 git URL（要含 `https://` 與 `.git`）、本地目錄，或直連 hosted `marketplace.json` 的 URL。

⚠️ 移除 marketplace 會連帶解除安裝所有從它安裝的 plugin。

官方 marketplace `claude-plugins-official` 首次啟動時自動註冊，不需 add。

---
## 三、Plugin 生命週期

```shell
/plugin install <plugin>@<marketplace>
/plugin list                                  # 依 scope 分組
/plugin disable <plugin>@<marketplace>        # 關閉但保留安裝
/plugin enable  <plugin>@<marketplace>
/plugin update  <plugin>@<marketplace> # 更新 local catalog内的最新版本
/plugin uninstall <plugin>@<marketplace>
```

完整流程三行：

```shell
/plugin marketplace add anthropics/claude-code
/plugin install commit-commands@anthropics-claude-code
/commit-commands:commit
```

注意第二行的 marketplace 名稱——它是 catalog 自報的名字，不是 repo 路徑。

---
### Update的正確順序
```
/plugin marketplace update my-team-tools    # 先把 catalog 拉新
/plugin update rag-eval@my-team-tools       # 再更新 plugin
/reload-plugins                             # 最後讓 session 生效
```
- Auto-update 開啟時，Claude Code 會在 session 啟動後（隨機延遲最多十分鐘）自動做前兩步
	- 平常不太需要手動跑
	- 但第三步不會自動做——它會提示你跑 /reload-plugins，或等下次啟動。

---
### Session 內的 /plugin 子指令，scope 是由介面詢問
```shell
/plugin install formatter@my-team-tools
  → 跳出選單：User / Project / Local
```
---
## 六、Auto-update 的實際節奏

Claude Code 會在 session 啟動後檢查 marketplace 與 plugin 更新，並隨機延遲最多十分鐘，讓執行中的 session 繼續使用啟動時載入的版本。若有 plugin 被更新，你會看到提示要求執行 `/reload-plugins`，或在下次啟動時載入新版本。

這個隨機延遲是刻意設計——避免更新在你工作到一半時抽換掉正在用的元件。

---
## 七、何時需要 reload

當安裝摘要回報 `Plugin is now active.` 時，Claude Code 已完成啟用，可跳過 reload。其餘情況（shell 安裝、auto-update、手動改 settings.json）都需要：

```shell
/reload-plugins
/reload-plugins --force    # 變更會使 prompt cache 失效時
