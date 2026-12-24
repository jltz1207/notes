---
title: Claude Code — Skills 的載入位置與時機
aliases: [skill loading, .claude/skills]
tags: [claude-code, skills, context]
created: 2026-08-11
related: ["[[claude-code/4_skills/00-concept]]", "[[01-loading-mode]]", "[[loading-method-compare]]"]
---

# Skills 的載入位置與時機

> [!summary] TL;DR
> - 掃三類位置：專案級 `.claude/skills/`（從 cwd 往上走）、使用者級 `~/.claude/skills/`（固定）、子目錄的 `.claude/skills/`（工作到該子目錄的檔案時才發現）。
> - 從專案樹之外啟動，專案級 skill 會找不到。
> - 啟動時只載入 name + description（約 100 token / 個）；body 在 skill 觸發時才讀；reference 檔和 scripts 用到那一步才讀。
> - 跟 CLAUDE.md 的差別：CLAUDE.md 靠「放在哪一層目錄」控制載入，skill 靠「description 寫得好不好」。
> - `SKILL.md` 沒有用文字連結指向的檔案，同資料夾裡的任何檔案都不會被載入。

---
## 1. 載入位置（掃哪些位置？）

session 啟動時，Claude Code 掃三類固定位置：

**① 專案級：會從 cwd 往上走。**
- 它在當前目錄找 `.claude/skills/`，並往上走目錄樹。
- 如果你從 `project-root/src/` 啟動，它會往上找到 `project-root/.claude/skills/`。
- 但如果你從整個專案樹之外啟動，就會失敗。

> 所以：**是的，它會往上找 `.claude/skills/`。** Claude Code 從當前工作目錄向上掃描，尋找 `.claude/skills` 資料夾。

**② 使用者級：固定在 home 目錄。**
- 個人 skill 檢查 `~/.claude/skills/`。
- 不受 cwd 影響，永遠在你家目錄，跨所有專案生效。

**③ Sub-directories：往下也會找，但要「用到」才載。**
- 子目錄裡的 skill 會依你當前的檔案 context 被發現。
- 編輯 `backend/src/api.js` 時，Claude 會同時從 `project/.claude/skills/` 和 `project/backend/.claude/skills/` 發現 skill。

---
### 1.1 跟 CLAUDE.md 的關鍵差異

雖然兩者都「會往上找」，但差異在**往上找的時機和載入的東西**：

| | CLAUDE.md(ancestor) | Skill |
|---|---|---|
| 往上找 `.claude/` | ✅ 啟動時走到根目錄 | ✅ 從 cwd 往上找 `.claude/skills/` |
| 往上找到後載入什麼 | **整份檔案內容**進 context | 只有 **name + description**(body 等觸發才讀) |
| 往下(子目錄) | 讀到該目錄檔案時,整份 lazy 載入 | 工作到子目錄檔案時,自動發現 `.claude/skills/` |
| 從專案外啟動 | 仍會往上找到祖先 | 從專案樹之外啟動會失敗 |

---
## 2. 何時載入？載入什麼？

它走的是自己的三層漸進式披露：

| 層 | 是什麼 | 何時進 context | 佔多少 |
|---|---|---|---|
| 1. metadata | name + description | 啟動時,永遠在 | ~100 token |
| 2. body | SKILL.md 內文 | description 命中、skill 觸發時 | 整份 SKILL.md |
| 3. referenced files | reference 檔 + scripts | 流程真的用到那一步時 | 只有被讀的那個檔 |

---
### 2.1 和載入 CLAUDE.md 的對照

| | CLAUDE.md | Skill |
|---|---|---|
| 啟動時載入什麼 | 祖先鏈的**整份內容**(eager) | 只有 name + description(約 100 token/個) |
| 觸發後 | (無此概念) | 讀 SKILL.md body,再按需讀 reference / 執行腳本 |
| lazy 的觸發條件 | 讀取該子目錄的檔案 | 模型判斷任務與 description 相關 |
| 你控制載入的方式 | 靠檔案**放在哪一層目錄** | 靠 **description 寫得好不好** |

---
## 3. 備註

- 只要 `SKILL.md` 沒有用文字連結去指向它，同資料夾裡的任何檔案或子資料夾都不會被載入。
