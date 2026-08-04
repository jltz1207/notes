# 05 · Auto Memory

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `00-mental-model.md`（兩套系統對照表）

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

```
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

## 200 行規則

只有 **`MEMORY.md` 的前 200 行，或前 25KB，以先到者為準**，會在 session 啟動時載入。超過門檻
的內容根本不會被載入。

這就是為什麼 `MEMORY.md` 是一份 **index（索引）**，而不是一份文件。Claude 會把它保持精簡，把
細節推到 topic files，之後在 session 中用一般 file tools 按需讀取。**Topic files 不會在啟動時
載入。**

Claude Code 會主動執行這條限制。每次寫入 `MEMORY.md` 後它會量測檔案：

- **接近上限** → 提醒 Claude 縮短：每筆一行、細節移到 topic files、合併或刪除過時項目。
- **超過上限** → 寫入仍會成功，但會回傳錯誤要求 Claude 重寫索引，因為**超出的部分會在下次
  載入時被丟棄**。

量測只計算「真正會載入的內容」：**YAML frontmatter 與 block-level HTML comment 會先被剝除**，
不計入。*(在 v2.1.211 之前量測的是原始檔案，因此 frontmatter 或註解可能在實際載入內容還沒
超標時就觸發錯誤。)*

> 對照 CLAUDE.md：**不論多長都會完整載入** — 不過檔案越短，遵守度仍然越好。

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

## 時間戳記

當 Claude 寫入一個以 YAML frontmatter 開頭的 memory 檔案時，Claude Code 會在 `modified` 欄位
記錄寫入時間（ISO 8601）— 讓你和 Claude 讀回這條筆記時，都知道這項事實有多新。

任何**已經有 frontmatter** 的檔案會在下次寫入時獲得該欄位，包含舊版本建立的檔案。Claude Code
**絕不會為原本沒有 frontmatter 的檔案加上 frontmatter**。需要 **v2.1.214+**。

---

## Subagents

主對話的 auto memory **不會**載入 subagents — 它們使用聚焦的 context，而非繼承全部。例外是
**fork**，它會繼承 parent conversation 與 system prompt。

Subagent 可透過 `memory` 欄位維護**自己的** auto memory，那是另一個獨立目錄。

---

## 稽核

全部都是純 markdown，可讀、可改、可刪。

```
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

---

## Next

`06-lifecycle-and-compaction.md` — 時間軸。
