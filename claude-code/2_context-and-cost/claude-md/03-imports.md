---
title: CLAUDE.md 03 — Imports（@path 匯入）
aliases: [CLAUDE.md imports, "@path", AGENTS.md]
tags: [claude-code, claude-md]
created: 2026-08-04
related:
  - "[[02-scopes-and-locations]]"
  - "[[04-rules]]"
source: https://code.claude.com/docs/en/memory
---

# 03 · Imports（`@path` 匯入）

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `02-scopes-and-locations.md`

> [!summary] TL;DR
> - CLAUDE.md 裡的 `@path` 會在 launch 時展開並載入 context；relative path 相對於寫 import 的那個檔案，最多遞迴四層。
> - Imports 只負責整理，**不會減少 context**：拆成六個檔案，token 成本一模一樣。要縮小啟動 context 用 path-scoped rules 或 skills。
> - code span 和 code fence 裡的 `@path` 不會被 import。
> - project 檔案 import working directory 之外的檔案（external import）時會跳核准對話框；拒絕一次就永遠停用、不再詢問。
> - 已有 `AGENTS.md` 的 repo，在 CLAUDE.md 寫 `@AGENTS.md` 再接 Claude 專屬內容；Windows 建 symlink 要管理員權限，改用 import。

**本篇地圖：**
- 它做什麼（`@path` 語法、launch 時展開）
- 常見誤解：imports 只整理檔案，不會縮小 context
- 語法規則：path 解析 / 遞迴層數 / code span 略過
- External imports 的核准對話框
- `AGENTS.md` 橋接
- 何時該用 imports、何時不該

---
## 它做什麼

在CLAUDE.md裏面，可以用 reference 的方式拉進其他檔案：

```markdown
See @README for project overview and @package.json for available npm commands.

# Additional Instructions
- git workflow @docs/git-instructions.md
```

被 import 的檔案會在 **launch 當下展開並載入 context**，與引用它的那份 CLAUDE.md 一起。`@`
可以出現在檔案任何位置 — 句子中間或條列項目皆可。

---
## Imports 只負責「整理」，不會「減少 context」

把一份 600 行的 CLAUDE.md 拆成六個 100 行的 import，你得到的是整齊的 repo 和**一模一樣的
token 成本**，因為每個被 import 的檔案反正都在 launch 時載入。

如果你的目標是**縮小啟動 context**，import 是錯的工具，你要的是 path-scoped rules（`04`）
或 skills。**當目標是可維護性時才用 import** — 分離擁有權、分離審查、分離變動頻率。

---
## 語法規則

### Relative 與 Absolute Path

- relative path 與absolute path 皆可。
  - relative path 是相對於**包含該 import 的那個檔案**，不是你的
    working directory。所以寫在 `docs/CLAUDE.md` 裡的 `@conventions.md` 指的是 `docs/conventions.md`。

---
### 遞迴（最多四層）

被 import 的檔案可以再 import，**最多四層（four hops）**。超過就不再展開。

---
### Code span 與 code fence 會被略過

Import 解析會忽略 markdown code span 與 fenced block。這就是你「提到路徑但不 import」的方法：

| 你寫 | 結果 |
| --- | --- |
| `@README` | 匯入該檔案 |
| `` `@README` `` | 純文字，不匯入 |

在你寫一篇「關於 CLAUDE.md 語法」的筆記、卻意外把半個 repo import 進來之前，先知道這件事。

---
## External imports 與核准對話框

- 當一個 **project 層** memory 檔案裡的 import，其落在 working directory **之外**時，
它就是 external — 例如 `02` 那個 `@~/.claude/...` 寫法。

- Claude Code 第一次在某專案遇到 external imports 時，會跳出對話框列出這些檔案。
**若你選擇拒絕，這些 import 就保持停用，而且對話框不會再出現。** 如果你習慣性地按了拒絕，
之後又納悶共用指令為何從來沒生效 — 記得這一條。

  - 這個對話框的用意，是保護你不受別人 commit 進共用 repo 的檔案影響。

- **User scope** 的 import（`~/.claude/CLAUDE.md`、`~/.claude/rules/`）是你自己寫的檔案，因此
不會跳對話框，信任層級與你其餘個人設定相同。

---
## `AGENTS.md` 橋接

Claude Code 讀的是 `CLAUDE.md`，**不是** `AGENTS.md`。若你的 repo 已為其他 coding agent 維護
`AGENTS.md`，不要複製一份 — 直接 import：

```markdown
@AGENTS.md

## Claude Code

Use plan mode for changes under `src/billing/`.
```

被 import 的檔案先載入，Claude 專屬的內容再接在後面。**單一真相來源，又保留 Claude 專用的
補充空間。**

若你不需要 Claude 專屬內容，symlink 也可以：

```bash
ln -s AGENTS.md CLAUDE.md
```

成功時不會有任何輸出 — 下個 session 用 `/context` 確認。**在 Windows 上**建立 symlink 需要
Administrator 權限或 Developer Mode，所以那邊請改用 `@AGENTS.md` import。

---
## 何時用哪個

| 目標 | 用 |
| --- | --- |
| 把長檔案拆開以便維護 | imports |
| 讓一個檔案跨 worktree 共用 | 從 `~/` import |
| 橋接 `AGENTS.md` | import 或 symlink |
| **縮小啟動 context** | **不是 imports** → 用 `04` 的 rules 或 skills |

---
## Verify（動手驗證）

在 `01` 的 lab 裡：

```bash
cd /tmp/walk-lab
mkdir -p docs
echo '# IMPORTED: always use pnpm, never npm' > docs/tooling.md
printf '# ROOT\n\n- tooling @docs/tooling.md\n' > CLAUDE.md
```

1. `/context` → 確認被 import 的檔案出現在 Memory files。
2. 現在把它用反引號包起來 — `` `@docs/tooling.md` `` — 重啟，確認它**不再載入**。這就是親眼
   看到 code span 略過機制。
3. 在 project 檔案加一行 `@~/.claude/some-note.md` 後重啟，觀察 external import 核准對話框。
   接受一次，然後注意它再也不會問。
4. 串五層試試（`a → b → c → d → e`），找出展開在哪裡停下來。
