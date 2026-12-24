---
title: Claude Code — Hooks 基礎
aliases: [hooks, hook, lifecycle events]
tags: [claude-code, hooks]
created: 2026-08-04
related:
  - "[[01-hook-config-schema]]"
  - "[[02-exit-code-vs-json-decision-channel]]"
  - "[[04-event-decision-matrix]]"
---

# Hooks

> [!summary] TL;DR
> - Hook 是使用者提供的 shell 指令，由 harness 在 session lifecycle 的特定時間點自動執行；是 Claude Code 主要的強制執行與自動化機制。
> - 寫在 `settings.json` 的 `hooks` 區塊：event → 陣列 → `{matcher, hooks: [...]}` 兩層結構；`matcher` 比對的是 tool 名稱，不是指令內容。
> - 同一個 matcher group 裡的多個 command **平行執行**，順序不保證。
> - Exit code：`0` 放行；`2` 拒絕（只對可阻擋的 event 有效），stderr 回饋給 Claude；其他非 0 是一般錯誤、不阻擋。更細的三態決策用 JSON stdout。
> - 最常用 12 個 event：`PreToolUse`、`PostToolUse`、`UserPromptSubmit`、`SessionStart`、`Stop`、`PreCompact` 等；用 `/hooks` 檢查目前生效的設定。

---
## 1. 是什麼

**Hooks** 是由使用者提供的 **shell 指令**，**harness** 會在 session lifecycle 的特定時間點自動執行。

它們是 Claude Code 主要的**強制執行與自動化機制**，讓開發者攔截 lifecycle event，用來：
- 阻擋危險操作
- 轉換 prompt
- 記錄事件
- 觸發外部自動化流程

---
## 2. 寫的地方

### 2.1 選擇 A：直接寫一行 shell 指令（簡單的事，不用另開檔案）

```json
{ "type": "command", "command": "echo 'session 開始' >> ~/mylog.txt" }
```

---
### 2.2 選擇 B：叫它去跑你寫的 script（邏輯複雜時）

```json
{ "type": "command", "command": "uv run python .claude/hooks/format_file.py" }
```

---
### 2.3 設定檔位置

| 檔案位置 | 生效範圍 | 用途 |
|---|---|---|
| `~/.claude/settings.json` | **所有專案**（使用者層級） | 你個人到處都想要的 hook |
| `.claude/settings.json`（專案根目錄） | **這個專案**，且會 commit 進 git | 團隊共用的 hook |
| `.claude/settings.local.json` | **這個專案**，但不進 git | 只有你自己、不想分享的 hook |

---
## 3. settings.json 裡的結構

每個 lifecycle event（如 `PreToolUse`）底下是一個**陣列**，陣列元素是 `{matcher, hooks}` 物件，不是扁平的 `{command, match, if}`：

- `matcher`：限定這條規則對哪些 **tool** 生效（如 `"Write|Edit"`），不會在不符合的 tool（如 `Read`）上觸發。
    - 它比對的是 tool 名稱，**不是**指令內容本身。
    - 要偵測「這個 Bash 指令是不是 `rm -rf`」這類內容層級的判斷，要在 hook script 自己的邏輯裡做（見下方範例），不是靠一個宣告式的 `if` 欄位。
- `hooks`：同一個 `matcher` 下可以掛多個 command，每個物件目前已知的 `type` 值是 `"command"`。
    - 例子見下方 `PostToolUse`。
    - **執行順序不保證**：同一個 matcher group 內的 commands 是平行跑的，不是由上而下。

範例：實作自動檢查點、歷史備份與危險指令攔截：

```jsonc
{
  "hooks": {
    // 壓縮前 (PreCompact):自動備份對話紀錄並提交 Git 檢查點
    "PreCompact": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "cat - > transcripts/backup_$(date +%s).md && git add . && git commit -m 'Auto-checkpoint before compaction'"
          }
        ]
      }
    ],
    // 工具執行後 (PostToolUse):自動格式化代碼——檔案路徑從 stdin 傳入的 JSON 讀取,
    // 不是環境變數(舊筆記的 $CLAUDE_TOOL_FILE_PATH 是虛構的)
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [
          {
            "type": "command",
            "command": "uv run python .claude/hooks/format_file.py"
          },
          {
            "type": "command",
            "command": "uv run python .claude/hooks/lint_file.py",
            "timeout": 30
          },
          {
            "type": "command",
            "command": "uv run python .claude/hooks/audit_log.py"
          }
        ]
      }
    ],
    // 工具執行前 (PreToolUse):偵測危險指令——matcher 只限定「這是 Bash 工具」,
    // 實際的內容比對(是不是 rm -rf)由 hook script 自己讀 stdin JSON 判斷
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "jq -r '.tool_input.command' | grep -qE 'rm -rf' && { echo '警告:偵測到危險刪除操作' >&2; exit 2; } || exit 0"
          }
        ]
      }
    ]
  }
}
```

> [!warning] 範例中 `PreCompact` 的 `git add . && git commit` 不建議照抄
> compaction 可能在任務做到一半時自動發生，會把半成品甚至敏感檔一起 commit。見 [00-long-session-best-practices.md](../1_basic/workflows/00-long-session-best-practices.md) <u>Section 2</u>。

<br/>

> [VERIFY]：上方 schema 與範例整理自 `claude-code-progress.md` 的修正版本，尚未在本 session 對照 `/hooks` 或官方文件重新確認，細節待查證見 `3_hooks/01-hook-config-schema.md`。

---
## 4. 核心運作機制

- **觸發方式**：特定事件發生時，harness 把相關資訊（如 tool 名稱、輸入參數或結果 JSON）透過 **stdin** 傳給 hook 指令。
- **執行結果（Exit Codes）**：hook 指令的結束代碼決定後續動作：
    - **`0`**：允許操作，繼續正常執行。
        - AI **完全不會察覺**到 hook 的存在，會像平常一樣執行 tool（如寫入檔案或執行指令）。
    - **`2`**：**拒絕操作**（只適用於可阻擋的事件，如 `PreToolUse`）。
        - harness 中止該 tool call，stderr 內容回饋給 Claude 作為阻擋原因。
        - 通常用於安全護欄（guardrails），例如防止 AI 執行危險指令。
    - **其他非 0、非 2 代碼（如 `1`）**：視為一般性錯誤，**不**阻擋執行。
        - stderr 主要顯示給使用者，不一定進入 Claude 的 context。
- **JSON stdout channel**：除了 exit code，hook 還可以在 stdout 印出結構化 JSON。
    - 例如 `permissionDecision: "allow"/"deny"/"ask"`，表達比 exit code 更細緻的三態決策
    - 或透過 `additionalContext`，在不阻擋的前提下把資訊餵回 Claude
    - 細節與版本敏感的欄位名見 `3_hooks/02-exit-code-vs-json-decision-channel.md`
- **配置位置**：hooks 定義在 `settings.json` 的 `hooks` 區塊，支援多層級配置（使用者、專案、企業管理層）。

<br/>

> **修正說明**：舊版筆記主張「代碼 1 = 允許但會向 AI 顯示警告」。
> - 依 `claude-code-progress.md` 的審計，這個說法過度簡化。
> - 真正「跟 AI 溝通」的可靠管道是 exit 2 和 JSON stdout channel，不要把 exit 1 當成對 AI 溝通的機制。

---
## 5. 關鍵 lifecycle events

### 5.1 最常用（12 個）

這批覆蓋絕大多數自動化場景：護欄、格式化、審計、context 注入。

| 事件 | 觸發時機 | 能否阻擋 | 典型用途 |
|---|---|---|---|
| `PreToolUse` | 工具調用執行前 | ✅ 阻擋工具調用 | 禁止 `rm -rf`、保護 `.env`、改寫工具參數 |
| `PostToolUse` | 工具調用**成功**後 | ❌ 但可回饋 Claude | 自動 `prettier`、寫入後 lint、改寫工具結果 |
| `PostToolUseFailure` | 工具調用失敗後 | ❌ 但可回饋 Claude | 失敗重試提示、錯誤分類記錄 |
| `UserPromptSubmit` | 提交提示詞後、Claude 處理前 | ✅ 阻擋並清除該提示 | 注入上下文、遮蔽秘密、附加全域規則 |
| `PermissionRequest` | 工具調用需要權限決策時 | ✅ `decision.behavior` | 自動核准安全操作、代使用者決策 |
| `SessionStart` | 會話開始或恢復時 | ❌ 僅注入上下文 | 載入 git 狀態、`CLAUDE_ENV_FILE`、`reloadSkills` |
| `SessionEnd` | 會話終止時 | ❌ | 清理、歸檔（注意共用 1.5 秒預算） |
| `Stop` | Claude 完成回應時 | ✅ 讓對話繼續 | 跑測試才准停、完成音效、`additionalContext` 回饋 |
| `SubagentStop` | 子代理完成時 | ✅ 阻止子代理停止 | 子代理獨立驗收與審計 |
| `Notification` | Claude Code 發出通知時 | ❌ | 桌面通知、Slack；用 `terminalSequence` 而非 `/dev/tty` |
| `PreCompact` | 壓縮前 | ✅ 阻擋壓縮 | 保存紀錄、標記檢查點 |
| `PostCompact` | 壓縮完成後 | ❌ | 重新注入專案規則、刷新待辦狀態 |

---
### 5.2 沒有這麼常用（19 個）

多為進階場景：權限細節、子代理／agent team、worktree、MCP elicitation、環境觀測。

| 事件 | 觸發時機 | 能否阻擋 | 典型用途 |
|---|---|---|---|
| `Setup` | `--init-only`，或 `-p` 模式下的 `--init` / `--maintenance`；正常啟動不觸發 | ❌ | CI 一次性安裝依賴、排程清理 |
| `UserPromptExpansion` | 使用者輸入的指令展開成提示詞、送達 Claude 前 | ✅ 阻擋展開 | 檢查自訂 slash command 的展開內容 |
| `PermissionDenied` | 工具調用被 auto mode 分類器拒絕時 | ❌（退出碼被忽略） | 回傳 `retry: true` 允許模型重試 |
| `PostToolBatch` | 整批平行工具調用完成後、下次模型調用前 | ✅ 中止 agentic loop | 批次後統一驗證、成本閘門 |
| `MessageDisplay` | 助理訊息文字顯示時 | ❌ | `displayContent` 只改螢幕顯示，transcript 與 Claude 端仍是原文 |
| `SubagentStart` | 子代理被生成時 | ❌ 僅注入上下文 | 給特定 agent type 注入專屬規則 |
| `TaskCreated` | 透過 `TaskCreate` 建立任務時 | ✅ 回滾建立 | 任務命名規範、外部工單同步 |
| `TaskCompleted` | 任務被標記完成時 | ✅ | 完成前強制驗收條件 |
| `StopFailure` | 因 API 錯誤結束回合時；輸出與退出碼都被忽略 | ❌ | rate limit／overload 告警 |
| `TeammateIdle` | agent team 隊友即將 idle 時 | ✅ 讓它繼續工作 | 多代理協作的持續推進閘門（注意迴圈安全） |
| `InstructionsLoaded` | CLAUDE.md 或 `.claude/rules/*.md` 載入時，含延遲載入 | ❌ | 合規稽核、觀測哪些規則真的進了 context |
| `ConfigChange` | 會話中設定檔變更時 | ✅（`policy_settings` 除外） | 防止 session 中被竄改設定 |
| `CwdChanged` | 工作目錄改變時，例如 Claude 執行 `cd` | ❌ | 搭配 direnv 做反應式環境管理 |
| `DirectoryAdded` | 透過 `/add-dir` 或 SDK `register_repo_root` 中途加入目錄 | ❌ | 多 repo 工作區的權限與規則同步 |
| `FileChanged` | 被監看檔案在磁碟變動時 | ❌ | `matcher` 指定檔名；配合 SessionStart 的 `watchPaths` |
| `WorktreeCreate` | 建立 worktree 時，取代預設 git 行為 | ✅ **任何非零退出碼**都會失敗 | 自訂 worktree 建立策略（回傳路徑） |
| `WorktreeRemove` | 會話結束、子代理完成或刪除背景 session 時 | ❌ | worktree 清理 |
| `Elicitation` | MCP server 在工具調用中請求使用者輸入時 | ✅ 拒絕 elicitation | 自動填表、封鎖特定 server 的提問 |
| `ElicitationResult` | 使用者回應後、送回 server 前 | ✅ 變成 decline | 回應內容覆寫與稽核 |

---
## 6. 實戰範例與應用

- **安全護欄**：用 `PreToolUse` 否決危險的指令（如 `rm -rf /`），或在程式碼寫入前掃描敏感金鑰。
- **自動化流程**：設定 `PostToolUse`，在 Claude 修改檔案後自動執行 `prettier --write`，確保程式碼始終符合規範。
- **Prompt 加固**：用 `UserPromptSubmit` 在每個 prompt 前自動加上專案特定的安全準則。
- **回饋機制**：`Stop` 和 `SubagentStop` hook 可以回傳 `additionalContext` 給 Claude，讓 AI 根據 hook 的結果繼續工作，而不會被視為錯誤。

---
## 7. 管理與檢查

隨時用 slash command **`/hooks`** 檢查當前 session 中生效的 hook 設定。

---
## 8. 例子解析：同一個 matcher 掛三支 script

```json
"PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [
          {
            "type": "command",
            "command": "uv run python .claude/hooks/format_file.py"
          },
          {
            "type": "command",
            "command": "uv run python .claude/hooks/lint_file.py",
            "timeout": 30
          },
          {
            "type": "command",
            "command": "uv run python .claude/hooks/audit_log.py"
          }
        ]
      }
    ]
```

- 意思是：每當 Claude 用完 `Write` 或 `Edit` 之後，跑這三支 script。
- 三支是**同時**跑的：

```text
├─ format_file.py   ┐
├─ lint_file.py     ├─ 三支「同時」發車，不等彼此
└─ audit_log.py     ┘
```
