### **1. 用 git 同步 context 檔**

以下檔案都能 commit 進 repo，`git pull` 之後在任何電腦上都一致：

| 檔案 | 用途 |
|---|---|
| `CLAUDE.md` | 專案規則、架構、慣例，每個 session 開頭會自動載入 |
| `.claude/settings.json` | 專案層級的權限、hook |
| `.claude/commands/`、`.claude/agents/`、`.claude/skills/` | 自訂 slash command、subagent、skill |
| `.mcp.json` | 專案的 MCP server 設定 |

不該 commit 的：`.claude/settings.local.json`，這是個人或本機專用的設定。

---
### **2. 個人層級設定要自己同步**
- `~/.claude/CLAUDE.md` 和 `~/.claude/settings.json` 是使用者層級設定，只存在那台電腦上。
- 可以用 dotfiles repo 加 symlink 管理，讓每台電腦都套用同一份。

---
### **3. 換裝置前 留 handoff 文件**
- 收工前請 Claude 把決策、目前狀態、下一步寫進 `progress.md`（或 `docs/` 下的筆記），然後 commit 並 push。
- 在另一台電腦上，`git pull` 之後開新 session，先說「讀 `progress.md` 接續」。
- 這是最可靠的做法，也能避免 session 太長被 compact 時遺失細節。