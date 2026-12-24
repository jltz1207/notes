---
title: Claude Code — ToolName(specifier) 規則格式
aliases: [ToolName, specifier, tool rule format]
tags: [claude-code, tools, permissions, hooks]
created: 2026-08-10
related: ["[[claude-code/1_basic/tools/00-concept]]", "[[01-all-tools]]"]
---

# Claude Code — ToolName(specifier) 規則格式

> [!summary] TL;DR
> - `ToolName(specifier)` 是官方文件寫規則的通式，例如 `Bash(npm run *)`、`Read(~/secrets/**)`。
> - 三個性質：大小寫必須完全一致（寫錯會靜默失效）；不是所有 tool 都吃 specifier；specifier 格式由 tool 決定，而且跨 tool 共用。
> - `Read(...)` 同時管到 `Grep`、`Glob`、`LSP`，`Edit(...)` 同時管到 `Write`、`NotebookEdit`；Read 的 deny 連同路徑的 Edit 也擋。
> - 同一組 tool name 字串出現在五個地方：`permissions`、`--allowedTools`、subagent `tools`、skill `allowed-tools`、hook `matcher`。

---
## 1. ToolName 是什麼

- 官方文件用它來寫規則的通式。
- 實際使用時：
    - 把 ToolName 換成真正的 tool 名字
    - 把 specifier 換成該 tool 接受的 parameter

```text
Bash(npm run *)
Read(~/secrets/**)
Edit(/src/**)
Agent(Explore)
WebFetch(domain:example.com)
```

---
## 2. 三個要注意的性質

1. **大小寫必須完全一致。**
    - `bash` 不等於 `Bash`，系統不會幫你修正，也不會報錯：規則就是靜默失效。

2. **不是所有 tool 都吃 specifier。**
    - 像 `ExitPlanMode`、`WebSearch` 只接受裸名，寫 `WebSearch(something)` 沒有意義。

3. **specifier 的格式由 tool 決定，而且會跨 tool 共用。**
    - `Read(...)` 那個路徑格式同時管到 `Grep`、`Glob`、`LSP`。
    - `Edit(...)` 同時管到 `Write`、`NotebookEdit`。
    - 所以「一條規則對應一個 tool」的直覺是錯的。

---
## 3. Specifier 跨 tool 共用

例子：`{ "permissions": { "deny": ["Read(~/secrets/**)"] } }`
- 寫規則時用的那個名字，不一定只約束那個 tool。
- 字面上你只提到 `Read`，但這條規則實際上同時擋掉了 `Read`、`Grep`、`Glob`、`LSP` 對 `~/secrets/` 的存取。

| 規則格式 | 實際覆蓋的 tool |
|---|---|
| `Bash(npm run *)` | Bash、**Monitor** |
| `Read(~/secrets/**)` | Read、**Grep、Glob、LSP** |
| `Edit(/src/**)` | Edit、**Write、NotebookEdit** |
| `Agent(Explore)` | Agent |
| `Skill(deploy *)` | Skill |
| `WebFetch(domain:example.com)` | WebFetch |
| `WebSearch` | 無 specifier |

連動：
- `Read(...)` 的 deny 會同時擋住同路徑的 `Edit`，連在那裡新建檔案都不行。
    - 理由是編輯需要把結果讀回來驗證。
    - 所以 `Read(config/**)` 的 deny 比你以為的更廣。
- `Edit(...)` 的 allow 會順帶給同路徑的讀取權，不必再寫一條 `Read(...)`。

---
## 4. Tool name 是統一控制面

五個設定 tool 的位置共用同一組字串（大小寫敏感）：
- 分散在不同檔案
- 不同語法脈絡

```mermaid
graph LR
    A["permissions.allow / deny"] --> T["ToolName(specifier)"]
    B["--allowedTools CLI flag"] --> T
    C["subagent 的 tools 欄位"] --> T
    D["skill 的 allowed-tools"] --> T
    E["hook 的 matcher / if"] --> T
```

- 五個入口最後都比對同一個 `ToolName(specifier)` 字串，所以大小寫寫錯會在五個地方同樣靜默失效。

| # | 設定位置 | 檔案 | 實際寫法 | 約束對象 |
|---|---|---|---|---|
| **A** | `permissions` | `.claude/settings.json` | `{`<br>`  "permissions": {`<br>`    "allow": ["Read", "Grep", "Bash(uv run *)", "Edit(app/**)"],`<br>`    "deny": ["Bash(rm -rf*)", "Read(.env)"],`<br>`    "ask": ["Bash(git push*)"]`<br>`  }`<br>`}` | 整個 session |
| **B** | `--allowedTools` | CLI 參數 | `claude -p "分析架構" \`<br>`  --allowedTools "Read,Grep,Glob"` | 單次 run |
| **C** | subagent `tools` | `.claude/agents/reviewer.md` | `---`<br>`name: doc-reviewer`<br>`tools: Read, Grep, Glob`<br>`---` | 該 subagent |
| **D** | skill `allowed-tools` | `.claude/skills/x/SKILL.md` | `---`<br>`name: deploy-check`<br>`allowed-tools: Read, Bash(kubectl get *)`<br>`---` | 該 skill 執行期間 |
| **E** | hook `matcher` | `.claude/settings.json` | `{`<br>`  "hooks": {`<br>`    "PreToolUse": [{`<br>`      "matcher": "Write\|Edit",`<br>`      "hooks": [{ "type": "command", "command": "python check.py" }]`<br>`    }]`<br>`  }`<br>`}` | 不約束，選觸發時機 |

---
## 5. 常見場景 × 完整設定

| 場景 | 設定內容 |
|---|---|
| **CI 唯讀審查** | `{`<br>`  "permissions": {`<br>`    "allow": ["Read", "Grep", "Glob", "Bash(pytest *)"],`<br>`    "deny": ["Edit", "Write", "Bash(git commit*)", "Bash(git push*)"]`<br>`  }`<br>`}` |
| **寫入後自動 format** | `{`<br>`  "hooks": {`<br>`    "PostToolUse": [{`<br>`      "matcher": "Write\|Edit",`<br>`      "hooks": [{ "type": "command", "command": "uv run ruff format" }]`<br>`    }]`<br>`  }`<br>`}` |
| **擋敏感檔（exit 2）** | `{`<br>`  "hooks": {`<br>`    "PreToolUse": [{`<br>`      "matcher": "Write\|Edit",`<br>`      "hooks": [{`<br>`        "type": "command",`<br>`        "command": "python .claude/scripts/guard.py"`<br>`      }]`<br>`    }]`<br>`  }`<br>`}`<br>*guard.py 命中時 `sys.exit(2)`* |
| **Windows 啟用 PowerShell** | `{`<br>`  "env": { "CLAUDE_CODE_USE_POWERSHELL_TOOL": "1" },`<br>`  "hooks": {`<br>`    "PreToolUse": [{ "matcher": "Bash\|PowerShell", "hooks": [...] }]`<br>`  }`<br>`}` |
| **AsistAi：強制 kb filter** | `{`<br>`  "hooks": {`<br>`    "PreToolUse": [{`<br>`      "matcher": "Write\|Edit",`<br>`      "hooks": [{`<br>`        "type": "command",`<br>`        "command": "python .claude/scripts/check_kb_filter.py"`<br>`      }]`<br>`    }]`<br>`  }`<br>`}` |
