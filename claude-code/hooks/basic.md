# Hooks

**Hooks (鉤子)** 是指由使用者提供的 **Shell 指令**，開發工具（Harness）會在會話 Lifecycle的特定時間點自動執行這些指令。

它們是 Claude Code 的主要**強制執行與自動化機制**，讓開發者能攔截生命週期事件，藉此阻擋危險操作、轉換提示詞、記錄事件或觸發外部自動化流程。

---

## 存儲在 settings.json

每個生命週期事件(如 `PreToolUse`)底下是一個**陣列**,陣列元素是 `{matcher, hooks}` 物件,不是扁平的 `{command, match, if}`:

- `matcher`:限定這條規則對哪些**工具**生效(如 `"Write|Edit"`),不會在不符合的工具(如 `Read`)上觸發。它比對的是工具名稱,**不是**指令內容本身的模式——若要偵測「這個 Bash 指令是不是 `rm -rf`」這類內容層級的判斷,要在 hook script 自己的邏輯裡做(見下方範例),不是靠一個宣告式的 `if` 欄位。
- `hooks`:同一個 `matcher` 下可以掛多個 command,依序執行,每個物件目前已知的 `type` 值是 `"command"`。

Example — 實作自動檢查點、歷史備份與危險指令攔截:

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
            "command": "jq -r '.tool_input.file_path' | xargs npx prettier --write"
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

> [VERIFY]:上方 schema 與範例整理自 `claude-code-progress.md` 的修正版本,尚未在本 session 對照 `/hooks` 或官方文件重新確認,細節待查證見 `hooks/hook-config-schema.md`。

---

## 1. 核心運作機制

- **觸發方式**：當特定事件發生時，Harness 會將相關資訊（如工具名稱、輸入參數或結果 JSON）透過 **stdin** 傳遞給 Hook 指令。
- **執行結果 (Exit Codes)**:Hook 指令的結束代碼決定了後續動作:
  - **`0`**:允許操作,繼續正常執行。AI **完全不會察覺**到 Hook 的存在,它會像平常一樣順暢地執行工具(如寫入檔案或執行指令)。
  - **`2`**:**拒絕操作**(僅適用於可阻擋的事件,如 `PreToolUse`)。Harness 會中止該工具調用,stderr 內容會回饋給 Claude 作為阻擋原因。這通常用於安全護欄(Guardrails),例如防止 AI 執行危險指令。
  - **其他非 0、非 2 代碼(如 `1`)**:視為一般性錯誤,**不**阻擋執行。stderr 主要顯示給使用者,並非必然進入 Claude 的 context——**修正**:舊版筆記在此主張「代碼 1 = 允許但會向 AI 顯示警告」,依 `claude-code-progress.md` 的審計,這個說法過度簡化,真正「跟 AI 溝通」的可靠管道是上面的 exit 2,以及下方的 JSON stdout channel,不要把 exit 1 當成對 AI 溝通的機制使用。
  - **JSON stdout channel**:除了 exit code,hook 還可以在 stdout 印出結構化 JSON(例如 `permissionDecision: "allow"/"deny"/"ask"`),表達比 exit code 更細緻的三態決策,或透過 `additionalContext` 在不阻擋的前提下把資訊餵回 Claude。細節與版本敏感的欄位名見 `hooks/exit-code-vs-json-decision-channel.md`。
- **配置位置**:Hooks 定義在 `settings.json` 的 `hooks` 區塊中,並支援多層級配置(使用者、專案、企業管理層)。

---

## 2. 關鍵生命週期事件

在 Claude Code 中，**鉤子 (Hooks)** 是使用者提供的 Shell 指令，由工具控制台 (Harness) 在會話生命週期的特定時間點自動執行。這些鉤子是主要的強制執行與自動化機制，可用於阻擋工具調用、修改提示詞、記錄審計日誌或觸發外部自動化流程。

### 1. 會話生命週期鉤子

- **`SessionStart`**：在會話**最開始**時觸發。
  - **接收內容**：會話元數據（Session metadata）。
  - **典型用途**：設置臨時目錄或傾倒環境資訊。此外，它還可以回傳 `reloadSkills: true` 以使安裝的技能在同一個會話中立即生效。
- **`SessionEnd`**：在**結束退出**會話時觸發（2026年5月新增）。
  - **接收內容**：會話摘要。
  - **典型用途**：執行清理工作或歸檔對話紀錄。

### 2. 輸入與顯示鉤子

- **`UserPromptSubmit`**：當使用者**提交提示詞**時觸發。
  - **接收內容**：原始提示詞文本。
  - **特點**：**可以阻擋**並修改提示詞內容。
  - **典型用途**：注入額外的上下文、遮蔽秘密資訊或附加全域規則。
- **`MessageDisplay`**：當**助理訊息顯示**前觸發（2026年5月新增）。
  - **典型用途**：允許鉤子在顯示訊息前對文本進行轉換或隱藏。

### 3. 工具執行鉤子

- **`PreToolUse`**：在**每個工具執行前**觸發。
  - **接收內容**：工具名稱及工具輸入的 JSON 數據。
  - **特點**：**可以阻擋**操作。若鉤子結束代碼為 `2`，則拒絕該工具執行。
  - **典型用途**：設置安全護欄（如禁止 `rm -rf`）、指令檢查或秘密資訊掃描。
- **`PostToolUse`**：在**每個工具執行後**觸發。
  - **接收內容**：工具名稱及執行結果的 JSON 數據。
  - **典型用途**：審計日誌、自動格式化（如執行 `prettier`）或寫入後的 lint 檢查。

### 4. 代理人行為鉤子

- **`Stop`**：當**主代理人完成回應**時觸發。
  - **接收內容**：會話摘要。
  - **最新功能**：可回傳 `additionalContext` 給 Claude 以提供反饋並繼續對話。
  - **典型用途**：播放完成音效、觸發部署或運行測試。
- **`SubagentStop`**：當**子代理人返回**結果時觸發。
  - **接收內容**：子代理人摘要。
  - **最新功能**：同樣支援回傳 `additionalContext`。
  - **典型用途**：針對各個子代理人進行獨立審計。

### 5. 環境與通知鉤子

- **`Notification`**：當 Claude 發送**系統通知**時觸發。
  - **接收內容**：通知文本。
  - **典型用途**：轉發至桌面通知或 Slack 提醒。
- **`PreCompact`**：在**內容壓縮（Compaction）運行前**觸發。
  - **接收內容**：壓縮前狀態。
  - **典型用途**：保存對話紀錄或標記檢查點。
- **`PostCompact`**：在**內容壓縮完成後**觸發。
  - **接收內容**：壓縮後的摘要，支援過濾自動或手動觸發。
  - **典型用途**：重新載入引導上下文、重新注入專案規則或刷新待辦事項狀態。

---

## 3. 實戰範例與應用

Hooks 讓專案管理變得更加專業且安全：

- **安全護欄**：使用 `PreToolUse` 鉤子來否決危險的指令（如 `rm -rf /`）或在代碼寫入前掃描敏感金鑰。
- **自動化流程**：設定 `PostToolUse` 在 Claude 修改檔案後自動執行 `prettier --write`，確保代碼始終符合規範。
- **提示詞加固**：利用 `UserPromptSubmit` 在每個提示詞前自動加上專案特定的安全準則。
- **反饋機制**：最新的更新允許 `Stop` 和 `SubagentStop` 鉤子返回 `additionalContext` 給 Claude，讓 AI 能根據 Hook 的結果繼續工作而不會被視為錯誤。

---

## 4. 管理與檢查

你可以隨時使用斜槓指令 **`/hooks`** 來檢查當前會話中生效的鉤子配置。
