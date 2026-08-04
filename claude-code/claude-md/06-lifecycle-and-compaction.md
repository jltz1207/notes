# 06 · Lifecycle and Compaction（生命週期與壓縮）

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `01`、`04`、`05`

`01`–`05` 講的是**載入什麼**。這一篇講**何時載入** — 以及當 context window 被擠壓時會發生什麼事。

---

## t = 0 · Launch（啟動）

在你第一則訊息之前就完整載入：

- Managed policy CLAUDE.md（或 managed settings 內嵌的 `claudeMd`）
- `~/.claude/CLAUDE.md` 與 `~/.claude/rules/*.md`
- 從 filesystem root 到 cwd 的每一個 `CLAUDE.md` / `CLAUDE.local.md`
- Project `.claude/rules/*.md` 中**沒有** `paths` frontmatter 的
- 所有經由 `@` import 觸及的檔案，最多四層
- Auto memory `MEMORY.md` 的前 200 行 / 25KB

## t > 0 · On demand（按需）

Session 中途才進來，由 Claude 讀取檔案觸發：

- cwd **底下**子目錄裡的 `CLAUDE.md` / `CLAUDE.local.md`
- **有**符合 `paths` frontmatter 的 `.claude/rules/*.md`
- Auto memory topic files（`debugging.md` 等），以一般 file tools 讀取

## 永遠不會自動載入

- Skills — 需被呼叫，或被判定與你的 prompt 相關
- 超過 `MEMORY.md` 200 行 / 25KB 界線的任何內容

---

## 為什麼這個分界很重要

一條寫著「此模組絕不可 log PII」的 path-scoped rule，在 Claude **規劃**你的任務時**並不在
context 裡**，要等它打開符合的檔案才會到。通常沒問題。但如果這條規則應該影響的是**在讀任何
檔案之前就做出的決策** — 架構選擇、plan mode 的大綱 — 那 path-scoping 就是錯的存放處。把它
提升到 CLAUDE.md 或無條件 rule。

經驗法則：**path-scoped rules 管的是「程式碼怎麼寫」，不是「要不要寫」。**

---

## Compaction（壓縮）

當 context 滿了，`/compact` 會摘要對話。此時各類指令檔案的行為**並不相同**：

| | 能撐過 `/compact` 嗎？ |
| --- | --- |
| Project-root CLAUDE.md | **可以** — 會從磁碟重新讀取並重新注入 |
| 巢狀子目錄 CLAUDE.md | **不行** — 要等下次 Claude 讀該目錄的檔案才重新載入 |
| 只在對話中口頭給的指令 | **不行** — 除非被摘要保留，否則消失 |

於是就有了那個經典 bug：Claude 一小時內完美遵守你的慣例，compact 之後，開始違反一條存在
`src/frontend/CLAUDE.md` 的規則。**root 檔案回來了，巢狀那個沒有** — 而且要等 Claude 下次碰到
`src/frontend/` 才會回來。

### 診斷

Compaction 後消失的指令，必然是這兩者之一：

1. **只存在於對話中** — 你講過，但沒寫下來。修法：寫進 CLAUDE.md 讓它持久化。
2. **在尚未重新載入的巢狀 CLAUDE.md 裡。** 修法：要嘛提升到 root 檔案，要嘛接受它會在工作
   重新進入該子樹時回來。

**在深層目錄裡的長 session 受害最深** — 而那正是你最不容易察覺漂移的場合。

---

## 設計上的後果

- **把關鍵規則放在 project root。** 不是因為 root 在 precedence 上會贏（並不會，見 `00`），
  而是因為 **root 是 compaction 後會回來的那個**。「能存活」才是偏好它的真正理由。
- **巢狀 CLAUDE.md 是為了 locality，不是為了重要性。** 適合寫「這個目錄用不同的 test
  runner」，不適合寫「絕不可 commit secrets」。
- **長 session 會漂移。** 若一個 session 已經 compact 過不只一次、而且行為感覺不對，先跑
  `/context`，再去懷疑指令本身。

---

## Verify（動手驗證）

沿用 `01` 與 `04` 的 lab：

1. 從 `/tmp/walk-lab` 啟動，讓 Claude 讀 `mid/leaf/*` 以載入 LEAF，用 `/context` 確認。
2. 把 context 灌滿（貼一個大檔，或一直工作到它自動壓縮），然後執行 `/compact`。
3. 重跑 `/context`。預期：root 檔案在，LEAF 不見了。
4. 再請 Claude 讀 `mid/leaf/` 裡的東西，看著 LEAF 回來。
5. 另外做一次：只用對話給一條指令，compact，然後確認它不再被穩定遵守。**這就是「把事情寫下
   來」這個論點的實證。**

---

## Next

`07-enforcement-boundary.md` — 當「通常會遵守」不夠用時該怎麼辦。
