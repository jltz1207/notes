---
title: CLAUDE.md 08 — Debugging Playbook（除錯手冊）
aliases: [CLAUDE.md debugging, Claude 不理我的規則]
tags: [claude-code, claude-md, debugging]
created: 2026-08-04
related:
  - "[[07-enforcement]]"
  - "[[01-loading-mode]]"
  - "[[06-when-to-load]]"
source: https://code.claude.com/docs/en/memory
---

# 08 · Debugging Playbook（除錯手冊）

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `00`–`07` 全部

> [!summary] TL;DR
> - 照順序檢查：① `/context` 看有沒有載入 → ② 位置會不會被載入 → ③ `/memory` 打開來看 → ④ `InstructionsLoaded` hook 取得完整載入軌跡 → ⑤ 找跨層矛盾 → ⑥ 才動措辭 → ⑦ 是不是機制選錯了。
> - 大部分「Claude 不理我的規則」在第 ① 步就結案：檔案不在 `/context` 裡，Claude 就看不到。
> - 精簡 CLAUDE.md 的有效程度：path-scoped rules（唯一真正減少啟動 context）> 刪掉能從 codebase 推導的內容 > imports（只整理、不省）；`/doctor`（v2.1.206+）會給精簡建議。
> - `/memory` 回答「可能載入什麼」，`/context` 回答「此刻實際載入了什麼」。

工作用的一篇。其他都在講機制，這一篇負責讓你脫困。

---
## 依序檢查清單

**永遠照這個順序。** 多數人從第 5 步開始，然後浪費一小時。

---
### 1 · 到底有沒有載入？

```text
/context
```

檢查 **Memory files** 清單。**如果檔案不在裡面，Claude 就看不到它** — 此時檔案怎麼寫完全不重要。
大部分「Claude 不理我的規則」的回報，在這一步就結案了。

---
### 2 · 它所在的位置會被載入嗎？

如果不在清單裡，對照 `02` 檢查：它在 cwd 之上還是之下？它是不是一條正在等待符合檔案被讀取的
path-scoped rule？你啟動的目錄是不是剛好跳過了它（`01`）？你是不是拒絕過 external-import 對話框
（`03`）？

---
### 3 · 打開來看

```text
/memory
```

列出 user 與 project scope 下的 CLAUDE.md、CLAUDE.local.md 及其他 memory 位置。選取檔案會在你的
編輯器開啟；選到尚未存在的檔案則會先建立它。

VS Code 這類 GUI 編輯器會另開視窗，你可以繼續使用 session；Vim 這類終端編輯器則會佔用終端直到
你離開。*(在 v2.1.216 之前，`/memory` 會等你關閉檔案才回應。)*

---
### 4 · 取得完整載入軌跡

```text
InstructionsLoaded hook
```

記錄**確切有哪些指令檔案被載入、何時載入、為什麼載入**。專為除錯 path-scoped rules 與延遲載入的
子目錄檔案而設 — 這兩種情況下，某一瞬間的 `/context` 並不能說明全貌。

---
### 5 · 找矛盾

如果它載入了卻仍不被遵守，掃過每一層 — project CLAUDE.md、巢狀 CLAUDE.md、`.claude/rules/`、
user 檔案 — 找互相拉扯的指令。**矛盾產生的是任意選擇，不是勝負。**

在 monorepo 裡，用 `claudeMdExcludes`（`02`）把其他團隊不相關的檔案排掉。

---
### 6 · 把措辭寫緊

**到這一步才動措辭。** 寫到具體可驗證：

| 弱 | 強 |
| --- | --- |
| Format code properly | Use 2-space indentation |
| Test your changes | Run `npm test` before committing |
| Keep files organised | API handlers live in `src/api/handlers/` |

---
### 7 · 是不是機制選錯了？

如果它必須在特定時刻發生、或絕對不能發生，**停止修改指令**，回到 `07`。

---
## 症狀 → 成因

| 症狀 | 可能成因 | 筆記 |
| --- | --- | --- |
| 規則到處都沒作用 | 檔案不在 `/context` — 位置錯了 | `02` |
| 在某目錄有效、換個目錄無效 | cwd 上下分界 | `01` |
| 一開始有效，session 中途失效 | Compaction 丟掉了巢狀檔案 | `06` |
| `src/api/` 的規則在規劃階段被忽略 | Path-scoped，只在讀檔時載入 | `04`、`06` |
| 同一 session 內遵守得時好時壞 | 跨層級矛盾 | `05` |
| Worktree 裡個人檔案不見了 | 被 gitignore 的 `CLAUDE.local.md` 是各 worktree 獨立的 | `02` |
| Import 的檔案從沒出現 | 被反引號包住，或 external-import 對話框被拒絕 | `03` |
| Path rule 安靜地什麼都比對不到 | Glob 裡有無效的 `[`，或 brace 預算超標 | `04` |
| Claude「知道」某件過時或錯誤的事 | Auto memory 有壞掉的項目 | `05` |
| 在對話中打的指令消失了 | 從沒寫下來；compaction 時遺失 | `06` |
| 檔案越長、遵守度越差 | 檔案太長 — 目標控制在 200 行以內 | 見下 |

---
## 大小與精簡

CLAUDE.md **不論多長都會完整載入**，但超過約 200 行會消耗更多 context 並可能降低遵守度。
可用手段，依有效程度排序：

1. **Path-scoped rules（`04`）** — 唯一真正能減少啟動 context 的選項。
2. **精簡。** 砍掉任何 Claude 能從 codebase 推導出來的內容。
3. **Imports（`03`）** — 只有整理效果，**不省** context。

```text
/doctor
```

會針對已 commit 的 CLAUDE.md 提出精簡建議：**砍掉 Claude 能從 codebase 推導的內容** — 目錄結構、
相依套件清單、架構概觀 — **保留踩坑經驗、決策理由，以及與工具預設不同的慣例**。需要
**v2.1.206+**。

那條「留什麼／砍什麼」的分界，就算手動編輯也是很好的原則：
**如果 Claude 讀 repo 就能學到，它就不該放在 CLAUDE.md。**

---
## 兩個指令，兩個問題

| 指令 | 回答 |
| --- | --- |
| `/memory` | **可能**載入什麼，並讓我編輯它 |
| `/context` | 這個 session、此時此刻**實際**載入了什麼 |

把這個區別內化，上面一半的問題都會變成五秒鐘的檢查。

---
## Related docs

- Debug your configuration — `/docs/en/debug-your-config`
- Skills — `/docs/en/skills`
- Settings — `/docs/en/settings`
- Hooks — `/docs/en/hooks-guide`
- Context window — `/docs/en/context-window`
- Monorepos and large repos — `/docs/en/large-codebases`
