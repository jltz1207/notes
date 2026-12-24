---
title: CLAUDE.md 02 — Scopes and Locations（層級與存放位置）
aliases: [CLAUDE.md scope, CLAUDE.local.md, claudeMdExcludes, /init]
tags: [claude-code, claude-md, settings]
created: 2026-08-04
related:
  - "[[01-loading-mode]]"
  - "[[03-imports]]"
source: https://code.claude.com/docs/en/memory
---

# 02 · Scopes and Locations（層級與存放位置）

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `01-loading-mode.md`

> [!summary] TL;DR
> - 四個位置：Managed policy（全組織）、User `~/.claude/CLAUDE.md`（只有你，處處生效）、Project `./CLAUDE.md` 或 `./.claude/CLAUDE.md`（團隊，靠版控）、Local `./CLAUDE.local.md`（只有你、只在此專案，要 gitignore）。
> - 決定放哪裡只問：還有誰需要這條規則？它在別人機器上會不會是錯的？最常見的錯誤是把個人偏好塞進已 commit 的 project 檔。
> - `/init` 從 codebase 產生草稿，已有 CLAUDE.md 時只提建議不覆寫；推導不出來的坑和決策理由要自己補。
> - Worktree 陷阱：`CLAUDE.local.md` 被 gitignore，不會出現在新 worktree；解法是在 `CLAUDE.md` 用 `@~/.claude/...` 指向 home 底下的單一檔案。
> - `claudeMdExcludes` 用絕對路徑 glob 排除 walk-up 撈到的檔案，跨層 merge；managed policy CLAUDE.md 無法排除，`claudeMd` 內嵌內容只在 managed settings 有效。

**本篇地圖：**
- 四個位置（Managed / User / Project / Local）該怎麼選
- `./CLAUDE.md` 與 `./.claude/CLAUDE.md` 兩種放法的差異
- `/init` 產生草稿
- Worktree 陷阱（`CLAUDE.local.md` 不會跟著 checkout）
- 排除不想要的檔案、不用檔案的 managed 內容

---
## 四個位置（The four slots）

依 load order 排列，範圍由大到小。但真正決定「東西該放哪」的，是**最後一欄 — 誰看得到**，
不是 precedence。

| Scope | 位置 | 用途 | 誰看得到 |
| --- | --- | --- | --- |
| **Managed policy** | macOS `/Library/Application Support/ClaudeCode/CLAUDE.md`<br>Linux/WSL `/etc/claude-code/CLAUDE.md`<br>Windows `C:\Program Files\ClaudeCode\CLAUDE.md` | IT/DevOps 管理的組織級指令 | 組織內所有人 |
| **User** | `~/.claude/CLAUDE.md` | 你個人的偏好，跨所有專案 | 只有你，處處生效 |
| **Project** | `./CLAUDE.md` **或** `./.claude/CLAUDE.md` | 團隊共用的專案脈絡 | 團隊，透過版本控制 |
| **Local** | `./CLAUDE.local.md` | 個人的、專案專屬偏好 | 只有你，只在這個專案 |

Project 指令會排在 user 指令**之後**進入 context。那是 load order，不是 override — 見 `00`。

---
## 怎麼選（Choosing a slot）

只問一個問題：**還有誰需要這條規則？它在別人機器上會不會是錯的？**

- Build commands、架構說明、命名慣例 → **project**。對所有人都成立，所以 commit 它。
- 「先解釋再給程式碼」、你慣用的 shell alias → **user**。跨 repo 對你都成立。
- 你的 sandbox URL、本機測試資料路徑、個人暫存 DB → **local**。只對你、只在這裡成立。
  **記得加進 `.gitignore`。**
- 資安政策、合規提醒、強制審查步驟 → **managed policy**。透過 MDM / Group Policy / Ansible
  派送，而且獨一無二地**無法被個人設定排除**。

最常見的錯誤：把個人偏好塞進已 commit 的 project 檔案，等於偷偷強加給整個團隊。

---
## `./CLAUDE.md` 與 `./.claude/CLAUDE.md`

**`./CLAUDE.md`（位於專案根目錄）：**
* **特點：** 直接放在專案的最上層。
* **優點：** 非常顯眼，任何剛進入專案的人或工具都能第一時間看到。
* **適合：** 專案結構簡單，或者團隊希望 Claude 指令檔能像 `README.md` 一樣直接公開展示。

**`./.claude/CLAUDE.md`（位於隱藏資料夾內）：**
* **特點：** 放在專案根目錄下的 `.claude/` 隱藏資料夾中。
* **優點：** 可以保持專案根目錄（Root Directory）的整潔，避免根目錄堆積太多工具的設定檔（例如 `.vscode/`, `.github/` 等）。
* **適合：** 專案根目錄已有許多設定檔、希望保持根目錄乾淨，或者專案中同時使用了 `.claude/` 資料夾下的其他設定（例如自訂的 commands 或 prompt templates）。

##### 在CLI 工具的「主動搜尋機制」（Scanner Logic）

Claude Code CLI 在初始化專案 Context 時，程式碼內建了固定的搜尋清單。它會在專案根目錄下主動檢查以下路徑是否存在：

1. ./CLAUDE.md
2. ./.claude/CLAUDE.md

---
## `/init` — 產生第一版草稿

```text
/init
```

Claude 會分析 codebase，寫出一份起始 CLAUDE.md，內含它能發現的 build commands、test
instructions 與專案慣例。**若 CLAUDE.md 已存在，`/init` 會提出改進建議，而不會覆寫它。**

它也會讀取 Cursor rules（`.cursor/rules/`、`.cursorrules`）與 Copilot instructions
（`.github/copilot-instructions.md`），把相關部分整併進來。

另有一個藏在環境變數後面的互動式多階段流程：

```bash
CLAUDE_CODE_NEW_INIT=1
```

該版本會先問你要建立哪些 artifacts（CLAUDE.md、skills、hooks），用 subagent 探索 codebase，
再以追問補足缺口，最後在寫入任何檔案前給你一份可審閱的提案。它也會讀 `AGENTS.md`、
`.devin/rules/`、`.windsurf/rules/` / `.windsurfrules` 與 `.clinerules`。

**然後要手動修。** `/init` 給你的是「從程式碼可推導出來」的部分；**你的價值在於補上推導不出
來的東西** — 踩過的坑、決策理由，以及與工具預設不同的慣例。

---
## Worktree 陷阱

### worktree 是什麼
`git worktree` 讓同一個 repo 同時 checkout 多個分支到不同資料夾，共用同一份 `.git` 物件庫：

```text
~/code/asistai/          ← 主 worktree，分支 main
~/code/asistai-hotfix/   ← 第二個 worktree，分支 hotfix
~/code/asistai-rag/      ← 第三個，分支 feature/reranker
```

好處是不用 stash 就能平行處理多條線。你在 hotfix 那邊改 bug，main 那邊的 dev server 照跑不受影響。

---
### 陷阱在哪
Git 只同步**被追蹤的檔案**。`CLAUDE.md` 有 commit，所以每個 worktree 都拿得到。但 `CLAUDE.local.md` 你刻意放進 `.gitignore` 了（因為裡面是你的 sandbox URL、測試帳號那類東西），git 完全不管它。

結果就是：

| 檔案 | main worktree | 新開的 hotfix worktree |
|---|---|---|
| `CLAUDE.md` | ✅ | ✅ 跟著 checkout 過來 |
| `CLAUDE.local.md` | ✅ 你手動建的 | ❌ 空的 |

它不是壞掉，是**根本沒被複製過去**。而且失敗方式很安靜 —— Claude Code 不會報錯，只是你的個人指令突然不生效了，你可能要 debug 一陣才想到是這個原因。

---
### 解法的原理

`CLAUDE.local.md` 被 gitignore，因此**只存在於你建立它的那個 worktree**。同一個 repo 再開一個
worktree，你的個人指令就無聲無息消失了。

與其在每個 worktree 各放一份（改一次要改三次），不如只留一個**指標**：

```markdown
**放在CLAUDE.md (代替claude-local.md)**

# CLAUDE.md（有 commit，所以每個 worktree 都有）
# Individual Preferences
- @~/.claude/my-project-instructions.md
```

`CLAUDE.md` 本身會被 git 帶到每個 worktree，而 `~/.claude/my-project-instructions.md` 是 home 底下的單一實體檔案。內容改一次，三個 worktree 同步生效。

---
## 排除不想要的檔案

在大型 monorepo 裡，往上走的 walk 會撈到其他團隊的檔案。用路徑或 glob 略過它們：

```json
{
  "claudeMdExcludes": [
    "**/monorepo/CLAUDE.md",
    "/home/user/monorepo/other-team/.claude/rules/**"
  ]
}
```

- 比對的是**絕對路徑**，glob 語法。
- 可設在任何 settings layer — user、project、local 或 managed policy — 且陣列會跨層 **merge**
  （合併），而非互相取代。
- 放進 `.claude/settings.local.json`，排除設定就只留在你自己機器上。
- **Managed policy CLAUDE.md 無法被排除。** 這正是它存在的意義。

---
## 不用檔案的 managed 內容

組織也可以把內容直接內嵌在 `managed-settings.json`，不必另外派送檔案：

```json
{
  "claudeMd": "Always run `make lint` before committing.\nNever push directly to main."
}
```

Precedence 與 managed CLAUDE.md 檔案相同。**只在 managed / policy settings 中有效** — 設在
user、project 或 local settings 完全沒有作用。
