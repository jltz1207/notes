# 02 · Scopes and Locations（層級與存放位置）

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `01-resolution-walk.md`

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

## `./CLAUDE.md` vs `./.claude/CLAUDE.md`

兩者都可用、都算 project 層。實務上的取捨：`./CLAUDE.md` 放在 repo 根目錄一眼可見，方便人類
隊友注意到它的存在；搬進 `.claude/` 則讓根目錄乾淨，並與 `rules/`、`settings.json` 等擺在一起
— 一旦你採用 `.claude/rules/`（見 `04`）就會很一致。

**擇一即可，不要兩個同時存在。**

---

## `/init` — 產生第一版草稿

```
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

`CLAUDE.local.md` 被 gitignore，因此**只存在於你建立它的那個 worktree**。同一個 repo 再開一個
worktree，你的個人指令就無聲無息消失了。

解法 — 改成從 home directory import：

```markdown
# Individual Preferences
- @~/.claude/my-project-instructions.md
```

一個檔案，所有 worktree 通吃。注意這算 **external import**，會觸發一次核准對話框 — 見 `03`。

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

---

## Verify（動手驗證）

沿用 `01` 的 `/tmp/walk-lab`：

1. 建立 `~/.claude/CLAUDE.md`，寫一行辨識度高的內容。確認**從任何目錄**啟動，`/context` 都
   看得到它。
2. 把 lab 根目錄的 `CLAUDE.md` 移到 `.claude/CLAUDE.md`，確認 `/context` 仍然找得到。
3. 執行 `/memory`。它會列出 user 與 project scope 下的 CLAUDE.md、CLAUDE.local.md 及其他
   memory 位置 — **包含尚未存在的檔案**；選到不存在的那個，會先幫你建立。

> `/memory` = **可能**載入什麼。`/context` = **實際**載入了什麼。兩個都要會用。

---

## Next

`03-imports.md` — 用 `@` 把檔案組合起來。
