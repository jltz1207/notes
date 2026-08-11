
## 1. **載入位置（掃哪些位置？）**
session 啟動時,Claude Code 掃三類固定位置:

**① 專案級——會從 cwd 往上走。**
- 它在當前目錄找 `.claude/skills/`,並往上走目錄樹。
- 如果你從 project-root/src/ 啟動,它會往上找到 project-root/.claude/skills/
- 但如果你從整個專案樹之外啟動,就會失敗。

這一點回答了你的問題:**是的,它會往上找 `.claude/skills/`。** Claude Code 從當前工作目錄向上掃描,尋找 `.claude/skills` 資料夾。

---
**② 使用者級——固定在 home 目錄。**
- 個人 skill 則檢查 `~/.claude/skills/`。這個不受 cwd 影響,永遠在你家目錄,跨所有專案生效。

---
**③ Sub-directories——往下也會找,但要「用到」才載。**
- Sub-directories 裡的 skill 會依你當前的檔案 context 被發現。編輯 backend/src/api.js 時,Claude 會同時從 project/.claude/skills/ 和 project/backend/.claude/skills/ 發現 skill。

---
### 跟 CLAUDE.md 的關鍵差異

雖然兩者都「會往上找」,但差異在**往上找的時機和載入的東西**:

| | CLAUDE.md(ancestor) | Skill |
|---|---|---|
| 往上找 `.claude/` | ✅ 啟動時走到根目錄 | ✅ 從 cwd 往上找 `.claude/skills/` |
| 往上找到後載入什麼 | **整份檔案內容**進 context | 只有 **name + description**(body 等觸發才讀) |
| 往下(子目錄) | 讀到該目錄檔案時,整份 lazy 載入 | 工作到子目錄檔案時,自動發現 `.claude/skills/` |
| 從專案外啟動 | 仍會往上找到祖先 | 從專案樹之外啟動會失敗 |

---
## 2. 何時Load？Load什麽?

#### 它走的是自己的三層漸進式披露:

| 層 | 是什麼 | 何時進 context | 佔多少 |
|---|---|---|---|
| 1. metadata | name + description | 啟動時,永遠在 | ~100 token |
| 2. body | SKILL.md 內文 | description 命中、skill 觸發時 | 整份 SKILL.md |
| 3. referenced files | reference 檔 + scripts | 流程真的用到那一步時 | 只有被讀的那個檔 |

---

#### 與Load Claude.md 時的對照
| | CLAUDE.md | Skill |
|---|---|---|
| 啟動時載入什麼 | 祖先鏈的**整份內容**(eager) | 只有 name + description(約 100 token/個) |
| 觸發後 | (無此概念) | 讀 SKILL.md body,再按需讀 reference / 執行腳本 |
| lazy 的觸發條件 | 讀取該子目錄的檔案 | 模型判斷任務與 description 相關 |
| 你控制載入的方式 | 靠檔案**放在哪一層目錄** | 靠 **description 寫得好不好** |
