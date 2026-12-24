---
title: Claude Code — Session 與 Context 的儲存位置
aliases: [transcript, session storage, context window storage]
tags: [claude-code, session, context, resume]
created: 2026-08-04
related:
  - "[[01-compaction-threshold]]"
  - "[[05-auto-memory]]"
---

# Session & Context Storage（Session 與 Context Window 的儲存）

> [!summary] TL;DR
> - 對話紀錄（transcript）存在 `~/.claude/projects/<project-slug>/<session-id>.jsonl`，預設保留 30 天（`cleanupPeriodDays` 可調）。
> - 當前 context window **不存在任何資料夾**，是對話過程中的 in-memory 狀態；開新 session 就清空。
> - `/resume` 或 `claude --continue`（`-c`）會從磁碟讀回 transcript 重新餵給模型：要花 token，太長的對話可能觸發 compaction 而丟失細節（推論）。
> - 把關鍵決策和未完成任務寫進 `progress.md`、`CLAUDE.md` 等檔案，比依賴對話歷史可靠。

---
## 1. 實作例子：建立 Hook 的 prompt

> 請幫我在專案的 .claude/settings.json 中配置一個 SessionEnd 鉤子（Hook）。這個鉤子需要實現以下邏輯：每當會話即將結束時，它會讀取由 stdin 傳入的會話摘要（Session Summary）。請編寫一個 shell 指令或腳本，讓該鉤子從摘要中判斷是否有執行過 Write 或 Edit 等代碼修改工具；如果有變更，請將這些變更的簡要總結自動附加到專案根目錄的 SESSION_CHANGES.md 檔案中。

---
## 2. 聊天紀錄（Chat History / Transcripts）的儲存位置

Claude Code 的所有狀態資訊和聊天紀錄，預設存在你的**使用者主目錄**下的隱藏資料夾中：

- **Root Directory**：**`~/.claude/`**。
    - Claude Code 存放所有持久性資料（如設定、登入憑證和日誌）的地方。
- **對話紀錄（transcript）**：每個 session 一個 JSONL 檔，放在 `~/.claude/projects/<project-slug>/<session-id>.jsonl`。
    - `<project-slug>` 是啟動時的 cwd 把 `/` 和 `.` 都換成 `-`。
    - 例如 cwd `/mnt/c/Users/me/notes/.claude/worktrees/x` → `-mnt-c-Users-me-notes--claude-worktrees-x`（**實測**，2026-09-29，Claude Code 2.1.285）。
    - 更完整的規則是**所有非英數字元**都換成 `-`（Windows 的 `:`、`\` 也是），見 [../memory/00-concept.md](../memory/00-concept.md) <u>Section 1.2</u>。
    - CLI 和 desktop 的 session 各存了什麼、換帳號的影響，見 [../session/00-cli-vs-desktop.md](../session/00-cli-vs-desktop.md)。
- **自動記憶（Auto-Memory）**：如果啟用了記憶功能，跨 session 的個人筆記和專案紀錄會存放在：
    - **`~/.claude/projects/<workspace-slug>/memory/`**
- **本地保存期限**：這些對話紀錄預設保留 **30 天**。
    - 期限可透過 `cleanupPeriodDays` 設定調整。
    - 這也是為什麼你可以用 `/resume` 找回舊對話。

---
## 3. 當前 Context Window 的儲存方式

和磁碟上的檔案不同，**當前 context window 本身並不存在任何資料夾中**：

- **運作機制**：context window 是存在於**對話過程中的即時狀態（in-memory）**。
    - 大小依 model 而定，部分 model 可到 1M token；見 [2_context-and-cost/01-compaction-threshold.md](../2_context-and-cost/01-compaction-threshold.md)。
- **非持久性**：來源明確指出，plan mode 下的計畫或對話中的即時推理過程是**「保存在對話上下文中，不會寫入磁碟」**。
- **Session 重置**：除了磁碟上已有的檔案（如 `CLAUDE.md` 或程式碼檔案）外，一旦開啟全新 session，模型內部的 context 就會清空。
    - 除非使用 `--resume` 或 `--continue`，否則系統不會把上一次 session 的「思維狀態」從資料夾載入到新視窗中。
    - resume 時做的事，是把「長期記憶」轉回「短期記憶」：
        - **重構 context**：輸入 `/resume` 並選擇一個 session 時，系統會從上述資料夾讀取該次對話的完整 transcript。
        - **重新注入**：Claude Code 把這些文字重新「餵給」模型的 context window。
            - 這會消耗 token
            - 但能讓模型重新獲得之前的對話細節、已讀取的程式碼以及推理邏輯

---
## 4. 重啟後的具體影響

重啟並用 `/resume` 恢復對話時，會有以下影響：

- **重新載入的成本**：系統必須從硬碟讀取對話紀錄，重新餵給模型以重建 context。這會消耗你的 **token 額度**。
- **細節遺失的風險（compaction）**（**推論，未實測**）：
    - 如果之前的對話非常長，重新載入時可能觸發 **compaction**。
    - 舊的對話回合會被總結成簡短摘要。
    - 原始的 tool 執行細節（如具體的報錯日誌或 Bash 輸出）可能被捨棄，只保留核心的概念主線。
- **推理脈絡的重建**：
    - 雖然 Claude 能讀到之前的對話文字，但它需要重新「思考」一次，來建立對專案的心理模型。
    - 如果對話中包含複雜、尚未寫入檔案的邏輯，Claude 可能需要一些時間（或額外的提示）才能回到先前的狀態。

---
## 5. 如何把影響降到最低？

為了讓重啟後的對話儘可能連貫，來源資料建議：

- **使用持久化檔案**：不要依賴對話歷史來記住重要事情。
    - 把關鍵決策和未完成任務寫入 **`progress.md`**。
    - 重啟後引導 Claude 讀取此檔案，能讓它立刻找回思維脈絡。
- **維護核心文件**：確保專案根目錄有 **`CLAUDE.md`** 和 **`PRD.md`**。
    - 這些檔案在每個新 session 開始時提供穩定的背景資訊，彌補 context window 重置帶來的記憶斷層。
- **利用 `/resume` 或 `claude --continue`（`-c`）**：
    - `/resume` 是 session 內的 slash command。
    - `--continue` 是啟動 flag，直接接回目前目錄最近一次的對話。
    - 沒有 `/continue` 這個 slash command（**實測**：`claude --help` 只列出 `-c, --continue` 與 `-r, --resume [value]`）。
    - 需要回到最近的任務時，用這些指令從本地載入對話紀錄，而不是開一個完全空白的新 session。

<br/>

> **總結**：重啟會讓 AI 的「即時記憶」消失，只留下硬碟上的「文字紀錄」。
> - 雖然可以恢復，但極長或極複雜的對話，可能因為 **compaction** 和**摘要化**而丟失部分細節。
> - 養成「結束前總結到檔案」的習慣是最佳的應對方案。
