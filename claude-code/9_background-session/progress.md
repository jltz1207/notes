# 9_background-session — progress

## 架構決策

- 來源：2026-10-15 一個 AsistAi 專案下的 bg session（`3c2af9fa`）中的問答，2026-10-16 整理成筆記。
- agent view 的基本概念（列表範圍、`/fork`、刪除與 worktree、狀態檔位置）已寫在 [../6_session-branching/03-agent-view.md](../6_session-branching/03-agent-view.md)，本資料夾不重複，只補：`/resume` 對比、狀態語意、bg vs 普通 session、使用時機與 attach。
- 檔名沿用 vault 慣例 `N_name.md`。

---
## 完成狀態

- [x] [00-resume-vs-agent-view.md](00-resume-vs-agent-view.md)
- [x] [01-session-states.md](01-session-states.md)
- [x] [02-bg-vs-normal-session.md](02-bg-vs-normal-session.md)
- [x] [03-when-and-how.md](03-when-and-how.md)

---
## 待辦（未查證項目）

- 實測：直接關掉終端機視窗後，bg session 是否繼續跑。
- 查證：Completed 與 Ready for review 的分組規則；`state` 值與 UI 分組的官方對照。
- 實測：`claude --bg --resume <session-id>` 什麼情況會沿用原 ID、什麼情況會開 copy。
- 實測：`leftArrowOpensAgents`、`disableAgentView` 的實際效果。
