# Session & Context Storage (會話與上下文視窗存儲)

## Practical Example: Prompt for Creating a Hook

> 請幫我在專案的 .claude/settings.json 中配置一個 SessionEnd 鉤子（Hook）。這個鉤子需要實現以下邏輯：每當會話即將結束時，它會讀取由 stdin 傳入的會話摘要（Session Summary）。請編寫一個 shell 指令或腳本，讓該鉤子從摘要中判斷是否有執行過 Write 或 Edit 等代碼修改工具；如果有變更，請將這些變更的簡要總結自動附加到專案根目錄的 SESSION_CHANGES.md 檔案中。

---

## 1. 聊天紀錄（Chat History / Transcripts）的存儲位置

Claude Code 的所有狀態資訊和聊天紀錄預設存儲在您的**用戶主目錄**下的隱藏資料夾中：

- **Root Directory**：**`~/.claude/`**。這是 Claude Code 存放所有持久性數據（如設定、登入憑證和日誌）的地方。
- **對話紀錄（transcript）**：每個 session 一個 JSONL 檔，放在 `~/.claude/projects/<project-slug>/<session-id>.jsonl`。`<project-slug>` 是啟動時的 cwd 把 `/` 和 `.` 都換成 `-`，例如 cwd `/mnt/c/Users/me/notes/.claude/worktrees/x` → `-mnt-c-Users-me-notes--claude-worktrees-x`（**實測**，2026-09-29，Claude Code 2.1.285）。
- **自動記憶（Auto-Memory）**：如果您啟用了記憶功能，跨會話的個人筆記和項目紀錄會存放在：
  - **`~/.claude/projects/<workspace-slug>/memory/`**
- **本地保存期限**：這些本地存儲的對話紀錄預設會保留 **30 天**（此期限可透過 `cleanupPeriodDays` 設定進行調整），這也是為什麼您可以使用 `/resume` 指令找回舊對話的原因。

---

## 2. 當前上下文視窗（Current Context Window）的存儲方式

與磁碟上的檔案不同，**當前上下文視窗本身並不存儲在任何資料夾中**：

- **運作機制**：上下文視窗（大小依 model 而定，部分 model 可到 1M token；見 [2_context-and-cost/1_compaction-threshold.md](../2_context-and-cost/1_compaction-threshold.md)）是存在於**對話過程中的即時狀態（In-memory）**。
- **非持久性**：來源明確指出，計劃模式下的計劃或對話中的即時推理過程是**「保存在對話上下文中，不會寫入磁碟」**。
- **會話重置**：除了磁碟上已有的檔案（如 `CLAUDE.md` 或代碼文件）外，一旦開啟全新會話，模型內部的上下文記憶就會清空。
  - 除非您使用 `--resume` 或 `--continue`，否則系統不會主動將上一次會話的「思維狀態」從資料夾載入到新視窗中：
    - 從「長期記憶」轉回「短期記憶」
    - **重構上下文**：當您輸入 `/resume` 並選擇一個會話時，系統會從上述資料夾讀取該次對話的完整轉錄稿 (Transcripts)
    - **重新注入**：Claude Code 會將這些存儲在磁碟上的文字內容重新「餵給」模型的上下文視窗。這會消耗 Token，但能讓模型重新獲得之前的對話細節、已讀取的代碼以及推理邏輯

---

## 3. 重啟後的具體影響

當您重啟並使用 `/resume` 恢復對話時，會產生以下影響：

- **重新加載的成本**：系統必須從硬碟讀取對話紀錄，並重新將這些文字「餵」給模型以重建上下文。這會消耗您的 **Token 額度**。
- **細節遺失的風險（壓縮機制）**：（**推論，未實測**）如果之前的對話非常長，當重新載入時，系統可能會觸發**壓縮（Compaction）**機制。這意味著舊的對話回合會被總結成簡短的摘要，而原始的工具執行細節（如具體的報錯日誌或 Bash 輸出）可能會被捨棄，僅保留核心的概念主線。
- **推理脈絡的重建**：雖然 Claude 能讀到之前的對話文字，但它需要重新「思考」一次來建立對專案的心理模型。如果對話中包含複雜的、尚未寫入檔案的邏輯，Claude 可能需要一些時間（或額外的提示）才能回到先前的狀態。

---

## 4. 如何將影響降到最低？

為了確保重啟後的對話儘可能連貫，來源資料建議採取以下專業實踐：

- **使用持久化文件**：不要依賴對話歷史來記住重要事情。將關鍵決策和未完成任務寫入 **`progress.md`**。重啟後引導 Claude 讀取此檔案，能讓它立刻找回思維脈絡。
- **維護核心文檔**：確保專案根目錄有 **`CLAUDE.md`** 和 **`PRD.md`**。這些文件在每個新會話開始時會提供穩定的背景資訊，彌補上下文視窗重置帶來的記憶斷層。
- **利用 `/resume` 或 `claude --continue`（`-c`）**：`/resume` 是 session 內的 slash command；`--continue` 是啟動 flag，直接接回目前目錄最近一次的對話，沒有 `/continue` 這個 slash command（**實測**：`claude --help` 只列出 `-c, --continue` 與 `-r, --resume [value]`）。當您需要回到最近的任務時，務必使用這些指令從本地加載對話紀錄，而不是開一個完全空白的新會話。

**總結來說**：重啟會導致 AI 的「即時記憶」消失，僅留下硬碟上的「文字紀錄」。雖然可以恢復，但對於極長或極複雜的對話，可能會因為**內容壓縮**和**摘要化**而丟失部分細節。養成「結束前總結至檔案」的習慣是最佳的應對方案。
