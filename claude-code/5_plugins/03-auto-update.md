---
title: Claude Code — Push 之後 Plugin 會自動更新嗎？
aliases: [plugin auto-update, autoUpdate, plugin 自動更新]
concept: plugins
topic: auto-update
tags: [claude-code, plugins, marketplace, auto-update]
created: 2026-12-17
related: ["[[claude-code/5_plugins/00-concept]]", "[[01-plugin-essentials]]", "[[02-install-step-by-step]]", "[[06-marketplace-and-lifecycle]]", "[[07-plugin-manifest]]"]
---

# Claude Code — Push 之後 Plugin 會自動更新嗎？

> [!summary] TL;DR
> - 會，但只 install 不夠，要同時符合三個條件：
>     1. 那台電腦的 marketplace 開了 `autoUpdate`（第三方預設關閉）。
>     2. 版本字串有變：省略 `version`，或每次都 bump。
>     3. 那台電腦開了 session，等背景更新跑完，再 `/reload-plugins` 或重開。
> - 更新是每台電腦自己去**拉**，不是 GitHub 推過來。
> - 只更新**已安裝**的 plugin；marketplace 裡新增的 plugin 要另外裝。

> [!note] 查證
> - 查證日期：2026-12-17，Claude Code 2.1.332，Windows 11
> - 實測方法：用獨立的 `CLAUDE_CONFIG_DIR` 和本機 git repo 建一個測試 marketplace `demo-mkt`，以手動指令執行更新。
> - 背景 auto-update 的觸發時機和預設值引自官方文件，未實測：[loading](https://code.claude.com/docs/en/plugins/loading)、[discover-plugins](https://code.claude.com/docs/en/discover-plugins)。

---
## 1. 流程：從 push 到新版生效

例子：`demo-mkt` 裡的 plugin `unpinned`（沒有寫 `version`），`SKILL.md` 從 v1 改成 v2。

```mermaid
sequenceDiagram
    participant A as 電腦 A
    participant G as Git remote：demo-mkt
    participant B as 電腦 B：已安裝 unpinned（v1）
    A->>G: push commit 206d894（v2）
    Note over B: 開 session，送出第一則訊息
    Note over B: 隨機等待，最多十分鐘
    B->>G: 更新 marketplace 的本機 clone
    Note over B: 比較版本：ecfa7af → 206d894，不同
    Note over B: 把 v2 裝進 cache
    Note over B: /reload-plugins 或重開後，載入 v2
```

- push 當下，電腦 B 不會收到任何通知。
- 兩台電腦是示意，commit SHA 是實測值；等待時間引自官方文件，未實測。

---
## 2. 條件一：marketplace 開了 `autoUpdate`

`autoUpdate` 設在 marketplace 上，不是設在 plugin 上，所以 install plugin 不會順便開啟它。

在 `~/.claude/settings.json` 開啟：

```json
{
  "extraKnownMarketplaces": {
    "jason-plugins": {
      "source": { "source": "github", "repo": "jltz1207/jason-plugins" },
      "autoUpdate": true
    }
  }
}
```

- 也可以在 `/plugin` → Marketplaces 分頁切換。
- `settings.json` 的值優先於 `known_marketplaces.json`（引自官方文件，未實測）。
- 預設值：官方 marketplace 大多開啟，第三方和本機的關閉（引自官方文件，未實測）。
- `CLAUDE_CODE_PLUGIN_SEED_DIR` 指定的 seed 目錄也是關閉：它是唯讀的，`git pull` 會失敗（舊筆記，2026-08，未重新查證）。
- 管理員可以在 managed settings 的 marketplace entry 上逐項設 `"autoUpdate": true`（同上）。

---
## 3. 條件二：版本字串有變

Claude Code 比較的是**版本字串**，不是檔案內容。

`demo-mkt` 有兩個 plugin，兩個的 `SKILL.md` 都從 v1 改成 v2，然後 push：

```mermaid
flowchart LR
    P["push commit 206d894<br>兩個 SKILL.md：v1 → v2"]
    P --> A["pinned<br>version: 0.1.0"]
    P --> B["unpinned<br>沒有 version，用 commit SHA"]
    A -->|"0.1.0 → 0.1.0，相同"| A2["跳過，仍是 v1"]
    B -->|"ecfa7af → 206d894，不同"| B2["更新成 v2"]
```

實測輸出（先更新 marketplace，再對兩個 plugin 各跑一次 `claude plugin update`）：

```text
✔ pinned is already at the latest version (0.1.0).
✔ Plugin "unpinned" updated from ecfa7af478e6 to 206d894def23 for scope user. Restart to apply changes.
```

之後把 `pinned` 的 `version` 改成 `0.2.0` 再 push，它才更新。

> [!warning] 寫死 `version` 又忘記 bump，會顯示「已是最新」
> 沒有任何錯誤訊息，但內容仍是舊的。自己用的 plugin 建議省略 `version`。

> **省略 `version` 的代價**：同一個 repo 裡，只改 `pinned` 的 commit 也讓 `unpinned` 變成新版本（實測：`206d894` → `c4ae0f3`，內容沒變）。

---
## 4. 條件三：開 session，再 reload

背景更新只改磁碟上的檔案，執行中的 session 要 reload 才會載入新版（引自官方文件，未實測）。

不想等背景更新，可以手動跑：

```powershell
claude plugin marketplace update jason-plugins
```

```powershell
claude plugin update sync@jason-plugins
```

然後在 session 內執行 `/reload-plugins`，或重開 session。

- 順序不能反：沒有先更新 marketplace，`plugin update` 會拿舊的 clone 比較，回報 `already at the latest version`（實測）。

---
## 5. 哪些改動會自動同步？

以下假設三個條件都符合。這張表是從前面的規則推論，未逐項實測：

| 在 `jason-plugins` 的改動 | 其他電腦會自動拿到？ |
| --- | --- |
| 修改 `sync` 裡的 skill | ✅ |
| 在 `sync` 裡加一個新 skill | ✅ 更新單位是整個 plugin |
| 新增一個 plugin，例如 `repo-learning` | ❌ 要另外 install，或加進 `enabledPlugins` |
| 只 commit，沒有 push | ❌ |

---
## 6. 沒有更新時，依序檢查

1. GitHub 上看得到那個 commit 嗎？
2. `/plugin` → Marketplaces，`jason-plugins` 的 auto-update 開了嗎？
3. `plugin.json` 有寫死 `version` 嗎？
4. 送出第一則訊息後，超過十分鐘了嗎？跑過 `/reload-plugins` 嗎？
5. 有設 `DISABLE_AUTOUPDATER=1` 嗎？它會連 plugin 的 auto-update 一起關掉，除非加上 `FORCE_AUTOUPDATE_PLUGINS=1`（引自官方文件，未實測）。

想自己管 Claude Code 的更新、但保留 plugin 自動更新，就兩個都設：

```shell
export DISABLE_AUTOUPDATER=1
export FORCE_AUTOUPDATE_PLUGINS=1
```
