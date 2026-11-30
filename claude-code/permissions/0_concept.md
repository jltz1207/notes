---
title: Claude Code — Permissions（權限管理系統）
aliases: [permissions, allow ask deny, permission modes]
tags: [claude-code, permissions]
created: 2026-08-04
related:
  - "[[1_sandbox-and-dangerous-skip]]"
  - "[[0_permissions-deny-bypass]]"
  - "[[0_concept]]"
---

# Permissions（權限管理系統）

> [!summary] TL;DR
> - 單一層級內最嚴格者勝出：**deny > ask > allow**。
> - 規則語法：Bash 用字面首碼匹配（`Bash(npm test*)`）；檔案操作用 glob（`Read(~/Documents/**)`）；MCP 用 `mcp__<server>__<tool>`。
> - permission mode 不只本篇記載的三種，現行有 `default`、`acceptEdits`、`plan`、`auto`、`dontAsk`、`bypassPermissions`；以 `8_plan-mode/0_concept.md` 為準。
> - 設定分多個層級，高優先權覆寫低優先權的 scalar，陣列通常合併；本篇原始 export 在層級清單中途截斷。

> **Note:** The source export this file was split from was truncated mid-sentence at the end (item 2 of the precedence tree). The content below is everything that was captured, reformatted for readability — nothing was added or paraphrased.

Claude Code 的**權限管理系統 (Permissions)** 是其「代理人 (Agentic)」架構的核心安全防線，決定了 Claude 能在你的電腦上執行哪些操作。這套系統不僅管控工具的執行，還能透過多層次的配置與模式切換，在開發效率與系統安全之間取得平衡。

---
## 1. 權限評估邏輯：最嚴格者優先

Claude Code 在執行任何工具（如 `Bash`、`Write`、`Edit`）前，會根據 `settings.json` 中的 `permissions` 區塊進行評估。

在單一層級內，**最嚴格的匹配始終勝出**。權限的評估順序為：**拒絕 (Deny) > 詢問 (Ask) > 允許 (Allow)**

- **拒絕 (deny)**：硬性禁止。如果操作符合 deny 模式，Claude 不會嘗試執行，也不會詢問用戶。
- **詢問 (ask)**：即使操作在允許名單中，只要符合 ask 模式，系統就必須彈出提示請求用戶批准。
- **允許 (allow)**：自動核准。符合此模式的操作將直接執行，不會中斷對話流程。

```json
{
  "permissions": {
    "allow": [
      "Bash(node -e \"require('pptxgenjs')\")",
      "Bash(npm install *)",
      "Bash(node build_pptx.js)"
```

*(config snippet is incomplete in the source)*

**實際應用範例**

1. 檔案存取控制：如果你在 allow 中設定了允許讀取所有文件 `Read(/**)`，但在 deny 中設定了 `Read(~/Desktop/**)`，那麼當 Claude 嘗試讀取桌面檔案時，「拒絕」規則會勝出，確保敏感路徑受到保護
2. 指令過濾：如果你允許所有以 npm 開頭的指令 `Bash(npm *)`，但想確保發佈套件時必須經過你確認，你可以將 `Bash(npm publish)` 加入 ask 名單。此時，對於 npm publish 而言，「詢問」規則比「允許」更嚴格，因此系統會彈出詢問視窗

---
## 2. 三種核心權限模式 (Permission Modes)

你可以透過 `Shift+Tab` 快捷鍵在三種模式間動態切換：

> [!note] 本節已過時
> 目前的 permission mode 不只三種：`default`、`acceptEdits`、`plan`、`auto`、`dontAsk`、`bypassPermissions`，而且 v2.1.283 起 interactive terminal 的起始 mode 是 `auto`，不是 Default。`Shift+Tab` 的實際循環順序與各 mode 能做什麼，以 [8_plan-mode/0_concept.md](../8_plan-mode/0_concept.md) <u>Section 1</u>、<u>Section 2.2</u> 的實測為準（2026-09-29，Claude Code 2.1.284）。下面 2.1–2.3 保留原 export 內容。

---
### 2.1 預設模式 (Default / Ask Before Edits)

這是會話啟動時的標準狀態，遵循「先問再做」的原則。

- **行為細節**：對於每一次的工具調用，系統都會根據 `settings.json` 中的規則（allow/ask/deny）進行評估。如果涉及修改或建立檔案，Claude 會彈出 **diff 檢視器**（綠色表示新增，紅色表示刪除），要求你逐一核准。
- **適用場景**：
  - 剛開始使用 Claude Code，還在建立信任感時。
  - 執行的任務具備高風險，一旦出錯代價巨大時。

---
### 2.2 自動接受編輯模式 (Auto-Accept Edits)

此模式旨在加速代碼產出的過程，減少重複的點擊確認。

- **行為細節**：所有的**代碼編輯操作**（如 `Edit` 和 `Write` 工具）都會自動執行，不再彈出核准視窗。然而，**其他工具**（例如執行 `Bash` 指令）仍然會嚴格遵守原本的權限規則。
- **適用場景**：當你已經透過「計畫模式」審核過整體的實施方案，並對 Claude 的改動方向感到放心時，可以開啟此模式讓它快速完成大量檔案的寫入。
- **安全建議**：不要將此模式設為永久預設，應在確認計畫正確後才動態切換，以避免錯誤快速累積。

---
### 2.3 計畫模式 (Plan Mode)

這是一個**唯讀（Read-only）**的推理模式，用於處理複雜任務前的構思。

- **行為細節**：
  - **允許的工具**：僅限於讀取類工具，如 `Read`、`Glob`、`Grep`、`WebFetch`、`WebSearch` 以及唯讀性質的 `Agent`（舊名 `Task`）。
  - **禁止的工具**：所有具備修改能力的工具都會被封鎖，包括 `Edit`、`Write`、`NotebookEdit` 以及任何會改動系統狀態的 `Bash` 指令。
    - **更正**：`Bash` 不是一律封鎖。預設由 auto mode classifier 審查，核准就會執行；在 `bypassPermissions` 位於 mode cycle 的 interactive terminal 中，plan mode 的封鎖完全不強制執行。見 [8_plan-mode/1_bash-and-enforcement.md](../8_plan-mode/1_bash-and-enforcement.md)。
  - **產出結果**：Claude 會提出一份結構化的計畫，說明它打算修改哪些檔案、順序為何、以及具體的邏輯流程，並由你決定是否採納。
- **適用場景**：
  - 進行大型重構或架構決策時。
  - 任務需求不明確，需要先釐清邏輯時。
  - 任何一旦執行就難以恢復原狀的複雜修改。

---
### 2.4 模式管理與配置

- **動態切換**：這些模式屬於「會話狀態」，不會永久儲存在 `settings.json` 中，方便你根據當前任務隨時使用 `Shift+Tab` 切換。
- **初始設定**：如果你希望每次開機都先進入特定模式（例如先進入計畫模式），可以在 `settings.json` 的 `permissions` 區塊中設定 `defaultMode: "plan"`。
- **例外情況**：在完全隔離的沙盒環境中，可以使用 `--dangerously-skip-permissions` 旗標來繞過所有權限規則，但這不屬於一般開發流程中的核心模式。

---
## 3. 配置語法與模式匹配

權限規則使用特定工具的語法來定義：

- **Bash 指令**：使用字面首碼匹配。例如 `"Bash(npm test*)"` 會自動允許所有以 `npm test` 開頭的指令。
- **文件操作 (`Read`, `Edit`, `Write`)**：使用 Glob 模式匹配路徑。例如 `"Read(~/Documents/**)"` 涵蓋該目錄下的所有檔案。
- **MCP 工具**：格式為 `mcp__<伺服器名>__<工具名>`。你可以允許特定工具（如 `mcp__filesystem__read_file`）或整個伺服器的所有工具 (`mcp__filesystem`)。
- **更新功能**：2026 年 6 月的更新增加了在工具名稱位置使用萬用字元的功能，例如 `"*"` 可以拒絕所有工具執行。

---
## 4. 配置層級 (Precedence Tree)

權限設定分布在五個層級，優先權由低到高排列。

- 高優先權的層級會覆蓋低優先權的標量設定（如預設模式），而陣列內容（如允許清單）則通常會合併。

1. **使用者預設** (`~/.claude/settings.json`)：個人的跨專案習慣。
   - `C:\Users\User\.claude\settings.json`
2. **專案預設** (`...` — *source cuts off here*)
