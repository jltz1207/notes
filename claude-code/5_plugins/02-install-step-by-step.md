---
title: Claude Code — 逐個安裝 Plugin 與 Skill
aliases: [install plugin, install skill, 安裝 plugin, 安裝 skill, jason-plugins]
tags: [claude-code, plugins, skills, marketplace, how-to]
created: 2026-12-17
related: ["[[claude-code/5_plugins/00-concept]]", "[[01-plugin-essentials]]", "[[03-auto-update]]", "[[03-skill-vs-plugin-distribution]]", "[[06-marketplace-and-lifecycle]]"]
---

# Claude Code — 逐個安裝 Plugin 與 Skill

> [!summary] TL;DR
> - 裝 plugin 三步：`marketplace add`（只做一次）→ `plugin install <plugin>@<marketplace>` → `/reload-plugins` 或開新 session。
> - 安裝單位是 **plugin**，不是 skill：裝 `sync`，裡面的 2 個 skill 會一起進來。
> - 只想要其中一個 skill：把它的資料夾複製到 `~/.claude/skills/`，但之後不會自動更新。
> - 同一個 skill 不要兩種方式都裝，否則會有兩份並存。

> [!note] 查證
> - 查證日期：2026-12-17，Claude Code 2.1.332，Windows 11
> - 沒有特別標示的指令和輸出都是實測；其餘標明「未實測」或「推論」。

---
## 1. 先選安裝方式

例子：我想要 `explain-sql` 這個 skill，它放在 `sql-tools` plugin 裡。

```mermaid
flowchart TD
    A["想要 explain-sql"] --> B{"要自動更新，<br/>或多台裝置同步？"}
    B -->|"要"| C["裝 plugin：sql-tools@jason-plugins"]
    B -->|"不用，只在這台用"| D["複製資料夾到<br/>~/.claude/skills/explain-sql/"]
    C --> E["/sql-tools:explain-sql"]
    D --> F["/explain-sql"]
```

- 兩種方式的呼叫名稱不同：plugin 版有 `sql-tools:` 這個 namespace。

---
## 2. 逐個安裝 plugin

以下在 PowerShell 執行。在 session 內也可以用 `/plugin ...`，見 [01-plugin-essentials.md](01-plugin-essentials.md) <u>Section 3</u>。

---
### 2.1 第一步：加入 marketplace（每台裝置一次）

```powershell
claude plugin marketplace add jltz1207/jason-plugins
```

已經加過的話，改為更新清單：

```powershell
claude plugin marketplace update jason-plugins
```

```text
√ Successfully updated marketplace: jason-plugins
```

> [!warning] 先更新再安裝
> 本機的清單是一份 clone，可能落後 GitHub。
> 這次更新前只看到 4 個 plugin，缺了 `journal`、`sql-tools`、`dev-tools`。

> `add` 這次未實測，因為這台裝置早已加過。

---
### 2.2 第二步：一次裝一個 plugin

```powershell
claude plugin install sql-tools@jason-plugins
```

```text
√ Successfully installed plugin: sql-tools@jason-plugins (scope: user)
```

- 格式是 `<plugin>@<marketplace>`。
- 預設裝到 user scope，所有專案都能用。
- 只給某個專案用：在該專案目錄加上 `--scope project`（未實測）。

`jason-plugins` 目前有 7 個 plugin，需要哪個就跑哪一行（這次實際跑了後 5 行，前 2 個早已裝好）：

| 安裝指令 | 裝好後的 skill | 用途 |
| --- | --- | --- |
| `claude plugin install study-notes@jason-plugins` | `/study-notes:study-plan`<br>`/study-notes:study-build`<br>`/study-notes:study-status` | 規劃、產生學習筆記，查看進度 |
| `claude plugin install work-writing@jason-plugins` | `/work-writing:email-report`<br>`/work-writing:release-notes` | root cause email、release notes |
| `claude plugin install sync@jason-plugins` | `/sync:sync-wsl`<br>`/sync:sync-all-desk-session` | 同步 WSL / Windows、跨帳號的 session |
| `claude plugin install markdown-tools@jason-plugins` | `/markdown-tools:md-to-html` | Markdown 轉 HTML |
| `claude plugin install journal@jason-plugins` | `/journal:daily-recap` | 總結某一天做過的事 |
| `claude plugin install sql-tools@jason-plugins` | `/sql-tools:explain-sql` | 用假資料逐步解釋 SQL |
| `claude plugin install dev-tools@jason-plugins` | `/dev-tools:gen-test` | 寫手動 test case |

---
### 2.3 第三步：讓它生效

在 shell 安裝後，到 session 內執行：

```text
/reload-plugins
```

或直接開新 session。詳見 [00-concept.md](00-concept.md) <u>Section 3</u>。這一步這次未實測。

> [!note] 實測：desktop app 沒有 reload 也出現了
> 這次在 desktop app 的 session 裡用 shell 安裝，沒有跑 `/reload-plugins`，新 skill 之後也出現在同一個 session 的清單。
> 只觀察到這一次，CLI 未測，所以裝完仍建議 reload。

---
### 2.4 第四步：確認裝了什麼

```powershell
claude plugin list
```

```text
  > sql-tools@jason-plugins
    Version: 0.1.0
    Scope: user
    Status: √ enabled
```

看 plugin 裡有哪些 skill，以及佔多少 context：

```powershell
claude plugin details sync@jason-plugins
```

```text
Component inventory
  Skills (2)  sync-all-desk-session, sync-wsl
...
Projected token cost
  Always-on:   ~195 tok   added to every session
```

---
## 3. 只裝一個 skill

`plugin install` 只接受 plugin 名稱，沒有「只裝某個 skill」的選項（依 `claude plugin install --help`）。
要單獨裝，就把 skill 資料夾複製過去。

以下複製指令未實測；「放在 `~/.claude/skills/` 就能以 `/explain-sql` 呼叫」則是實測。

```powershell
git clone https://github.com/jltz1207/jason-plugins.git
```

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills"
```

```powershell
Copy-Item -Recurse jason-plugins\plugins\sql-tools\skills\explain-sql "$HOME\.claude\skills\"
```

完成後的結構：

```text
~/.claude/skills/
└── explain-sql/
    └── SKILL.md
```

- 複製**整個資料夾**，不要只複製 `SKILL.md`：`md-to-html` 等 skill 還需要 `scripts/`。
- 只給某個專案用，就放到 `<repo>/.claude/skills/`。

> [!warning] `md-to-html` 複製後要改路徑
> 它的 `SKILL.md` 用 `${CLAUDE_PLUGIN_ROOT}` 指向 script，這個變數是給 plugin 用的。
> 推論：單獨複製後會找不到 script，要改成 skill 資料夾的實際路徑。

---
## 4. 避免同一個 skill 有兩份

plugin 版不會覆蓋 `~/.claude/skills/` 的同名 skill，兩份會同時載入：

```text
explain-sql
sql-tools:explain-sql
```

- 兩份的 description 相同，自動觸發時 Claude 可能選中任何一份（推論）。
- 改用 plugin 版之前，先比較兩份內容，再移走舊的。
    - 這次 `gen-test` 的 user level 版多了 MsgBox repo 的提示，直接刪掉就會遺失，所以保留。

---
## 5. Plugin 改名後要手動換

`wsl-sync` 已從 marketplace 清單消失，由 `sync` 取代。
更新 marketplace 後，舊的仍留在本機，要自己換：

```powershell
claude plugin install sync@jason-plugins
```

```powershell
claude plugin uninstall wsl-sync@jason-plugins
```

```text
√ Successfully uninstalled plugin: wsl-sync (scope: user)
```
