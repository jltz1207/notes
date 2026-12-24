---
title: CLAUDE.md 05 — Auto Memory
aliases: [auto memory, MEMORY.md, topic file]
tags: [claude-code, claude-md, memory]
created: 2026-08-04
related:
  - "[[01-loading-mode]]"
  - "[[06-when-to-load]]"
source: https://code.claude.com/docs/en/memory
---

# 05 · Auto Memory

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `00-basic.md`（兩套系統對照表）

> [!summary] TL;DR
> - Auto memory 是 Claude 自己寫給自己的筆記，預設開啟，存在 `~/.claude/projects/<project>/memory/`；同一個 git repo 的所有 worktree 共用，只在本機、不 commit。
> - `MEMORY.md` 是索引，只有前 200 行或前 25KB（先到者為準）在啟動時載入；超過時寫入仍成功但會回錯誤要求重寫。
> - Topic file（如 `debugging.md`）是被 200 行上限逼出來的細節層：啟動時不載入、沒有大小限制，Claude 需要時才 Read。
> - 開關：`/memory` 的 toggle、專案 settings 的 `autoMemoryEnabled: false`、`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`；`autoMemoryDirectory` 改位置。
> - 有 frontmatter 的 memory 檔會被自動補上 `modified` 時間戳（v2.1.214+）；subagent 不繼承主對話的 auto memory（fork 例外）。
> - 叫 Claude「記住」會存進 auto memory（本機私有）；團隊慣例要明講「add this to CLAUDE.md」。

---
## 它是什麼

**Claude 自己寫給自己的**那一半 memory。工作過程中，Claude 會存下筆記：build commands、
除錯心得、架構觀察、程式風格偏好、工作流程習慣。

它**不是每個 session 都存**。它會依據「這項資訊對未來對話有沒有幫助」來決定值不值得記。當你
在介面上看到 *"Saved 2 memories"* 或 *"Recalled 2 memories"*，就是這件事在發生。

**預設為開啟。**

實務上的比喻：**CLAUDE.md 是你在第一天會告訴新同事的事；auto memory 是那位同事在第一個月
自己摸索出來、寫在便利貼上的事。**

---
## 存放位置

```text
~/.claude/projects/<project>/memory/
├── MEMORY.md          # 精簡索引 — 每個 session 都載入
├── debugging.md       # 詳細筆記
├── api-conventions.md
└── ...                # Claude 自行建立的其他主題檔
```

`<project>` 由 **git repository** 推導而來，所以同一個 repo 的所有 worktree 與子目錄**共用同一個
auto memory 目錄**。不在 git repo 內時，改用 project root。

**Machine-local（僅限本機）。** 不跨機器或 cloud 環境共享，也不會被 commit。同一個 repo 的兩位
開發者，auto memory 完全各自獨立。

---
## Topic File

### 誰建立、何時建立

Claude 自己建,而且是**被 200 行上限逼出來的**。

流程是這樣:一開始所有筆記都塞在 `MEMORY.md`。寫著寫著接近上限,Claude Code 量測後提醒 Claude 精簡。Claude 的處理方式就是把細節搬到新檔案,`MEMORY.md` 只留一行指標。

---
### 內容長什麼樣

`MEMORY.md`(索引層):
```markdown
- Windows uvicorn --reload 後 port 未釋放 → debugging.md
- ChromaDB client 必須 lru_cache singleton → architecture.md
```

`debugging.md`(細節層):
```markdown
# Debugging

## uvicorn --reload 在 Windows 上的 shutdown 問題
debugpy attach 時,reload 子行程不會正常收 SIGINT,
port 保持 LISTEN 狀態。用 --reload-dir 限制監看範圍可緩解。
專案在 OneDrive 路徑下時更容易觸發。
```

一句話總結分工:**索引回答「有沒有這回事」,topic file 回答「細節是什麼」。**

---
### 三個關鍵性質

1. **啟動時不載入。** 一個字都不進 context,直到 Claude 主動 Read 它。

2. **沒有大小限制。** 200 行/25KB 的規則只管 `MEMORY.md`。topic file 想多長都行,因為它不是每次都載入的東西。

3. **純 markdown,可直接編輯。** `/memory` 選 auto memory 資料夾就能開來改或刪。Claude 下次讀到的就是你改過的版本。

---
## 最快的診斷 （有沒有開auto-memory）

Session 裡直接跑:

```text
/memory
```

它會列出所有 memory 檔案位置,包含 auto memory 資料夾。從那裡開啟,就是 Claude 實際在寫的地方 —— 不用猜路徑。

同時看 `/memory` 裡的 auto memory toggle 是不是開著。

---
## 想主動記在Memory

跟 Claude 講「記住這個」,例如:

```text
記住這個專案的測試要先起 local Postgres 在 5433
```

然後看介面有沒有出現 "Saved 1 memory"。有的話再回去看資料夾,應該就有 `MEMORY.md` 了。沒有的話就是被關掉了。

**實測例子**

![輸入「記住這個專案 要用中文去回答」後，Claude 顯示 Recalled 1 memory, wrote 2 memories，並確認之後都用繁體中文回覆](images/1785987579660.png)

![memory 資料夾裡新增的兩個檔案：feedback_respond_in_chinese.md（2 KB）和 MEMORY.md（1 KB）](images/1785987272130.png)

---
## 200 行規則

`MEMORY.md` 只有**前 200 行或前 25KB（先到者為準）**會在啟動時載入,超出部分不會進 context。

因此 `MEMORY.md` 是**索引**而非文件:細節推到 topic files,session 中按需以 file tools 讀取。**Topic files 不在啟動時載入。**

Claude Code 每次寫入後會量測並主動執行這條限制:

- **接近上限** → 提醒縮短:每筆一行、細節移出、合併或刪除過時項目
- **超過上限** → 寫入仍成功,但回傳錯誤要求重寫索引,因為**超出部分下次載入時會被丟棄**

量測只計「真正載入的內容」——**YAML frontmatter 與 block-level HTML comment 先被剝除**,不計入。*(v2.1.211 前量測原始檔案,frontmatter 或註解可能在實際內容未超標時就觸發錯誤。)*

> 對照 CLAUDE.md:**不論多長都完整載入** —— 但越短遵守度越好。

例子
```text
Memory

- 測試指令是 uv run pytest，不是 pytest → testing.md
- Windows 上 uvicorn --reload 有 shutdown 問題 → debugging.md
- ChromaDB client 用 lru_cache singleton → architecture.md
```

---
## 設定

| 目的 | 做法 |
| --- | --- |
| 互動式開關 | `/memory` → auto memory toggle（會把 `autoMemoryEnabled` 存到 `~/.claude/settings.json`） |
| 針對單一專案關閉 | 在該專案 settings 加 `{"autoMemoryEnabled": false}` |
| 用環境變數關閉 | `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` |
| 更改儲存位置 | `{"autoMemoryDirectory": "~/my-custom-memory-dir"}` |

`autoMemoryDirectory` 可從任何 settings scope 讀取 — user、project、local、policy 或
`--settings`。值必須是絕對路徑或以 `~/` 開頭。若設在專案的 `.claude/settings.json` 或
`settings.local.json`，則**只有在你接受該資料夾的 workspace trust 對話框之後才生效** — 與管控
hooks 的是同一道關卡。

---
## Memory 檔案的「保鮮期標記」

當 Claude 寫入一個以 YAML frontmatter 開頭的 memory 檔案時，Claude Code 會在 `modified` 欄位
記錄寫入時間（ISO 8601）— 讓你和 Claude 讀回這條筆記時，都知道這項事實有多新。

```text
為什麼需要?

因為 memory 會過期,而過期的 memory 比沒有 memory 更糟。

假設三個月前 Claude 記了「Gemini 的 fallback 用 ServiceUnavailable 攔」,但你後來換了 SDK 版本、例外類別改了。Claude 讀回這條筆記時,沒有時間戳就無從判斷可信度;有 `modified: 2026-05-02` 就知道這是三個月前的事,值得先驗證一下再照做。

對你也一樣 -> 用 `/memory` 翻檔案時,一眼看得出哪些該清理。
```

| 檔案原本狀態 | Claude Code 行為 |
|---|---|
| 有 frontmatter | 下次寫入時補上 `modified` (v2.1.214+)|
| 沒有 frontmatter | 什麼都不做 |

- 所以這功能是**選擇性加入**的。你想要某個檔案有時間戳,自己在開頭加個空的 frontmatter 就行

---
## Subagents

主對話的 auto memory **不會**載入 subagents — 它們使用聚焦的 context，而非繼承全部。例外是
**fork**，它會繼承 parent conversation 與 system prompt。

Subagent 可透過 `memory` 欄位維護**自己的** auto memory，那是另一個獨立目錄。

---
## 檢視

全部都是純 markdown，可讀、可改、可刪。

```text
/memory
```

然後選 auto memory 資料夾瀏覽。**把過時或錯誤的項目刪掉** — 錯誤的 memory 比沒有 memory 更糟，
因為它每個 session 都載入，而且讀起來很權威。

養成定期檢查的習慣，尤其在一次 refactor 讓 Claude 學到的舊結構失效之後。

---
## 刻意把東西放進去

用自然語言講就好：

> 「always use pnpm, not npm」
> 「remember that the API tests require a local Redis instance」

Claude 會把這些存進 **auto memory**。

若要存進 **CLAUDE.md**，必須明講 — *"add this to CLAUDE.md"* — 或自己用 `/memory` 編輯檔案。
**這個區別很重要：auto memory 是本機私有的；CLAUDE.md 是已 commit 且共享的。團隊慣例必須放
CLAUDE.md，否則隊友永遠拿不到。**

---
## Verify（動手驗證）

1. `/memory` → 打開 auto memory 資料夾，讀讀看累積了什麼。若這是你第一次檢視一個活躍專案，
   **預期你會找到錯的東西**。
2. 叫 Claude 記住一件辨識度高的事，然後在 `~/.claude/projects/<project>/memory/` 底下找到它。
3. 驗證 repo-scoping：從同一 repo 的兩個 worktree 啟動，確認兩邊指向同一個 memory 目錄。
4. 手動把 `MEMORY.md` 灌超過 200 行，重啟，確認尾端沒有載入。
5. 設 `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`，確認 memory 相關項目從 `/context` 消失。
