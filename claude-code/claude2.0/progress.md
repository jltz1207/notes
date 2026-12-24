---
title: claude2.0 — 進度與決策
concept: claude2.0
topic: progress
tags: [claude-code, claude2.0, progress]
created: 2026-11-30
---

# claude2.0 進度

## 架構決策

- 範圍只寫 **desktop 的 Code 分頁**（2026-11-30 訪談決定）；遠端控制、雲端 Projects、Cowork 併入只在 `00-overview.md` 帶過。
- 原本規劃 5 篇；「嵌套對話」和「側邊對話＋分屏」拆成兩篇，變成 6 篇（0–5）。
- 來源：影片 A（李厂长来了，無字幕）、影片 B（李哈利 | AI，有逐字稿）、官方文件 `code.claude.com/docs/en/desktop`、`/artifacts`、`/plugins/mods/interface`。
- 每篇 frontmatter 多了 `concept` / `topic`：`study-notes` plugin 的 hook 會把 `claude-code/plan.md` 當成它的 `PLAN.md`（Windows 不分大小寫），要求這兩個欄位才放行寫入。

---
## 完成狀態

| 檔案 | 狀態 |
|---|---|
| `00-overview.md` | ✅ 初稿 |
| `01-nested-sessions.md` | ✅ 初稿 |
| `02-side-chat-and-split-view.md` | ✅ 初稿 |
| `03-context-and-cost.md` | ✅ 初稿 |
| `04-slash-commands-and-mods.md` | ✅ 初稿 |
| `05-artifacts.md` | ✅ 初稿 |

---
## 待辦

- [ ] 取得影片 A 的逐字稿（目前沒有字幕），補進各篇。
- [ ] 實際派一次子 session，驗證 [01-nested-sessions.md](01-nested-sessions.md) <u>Section 2.1</u> 的流程。
- [ ] 實際開分割視窗，記錄 `get_window_layout` 的輸出。
- [ ] 實際跑 `/advisor`、`/insights`、`/skill-doctor`、`/doctor`，補實測輸出。
- [ ] 截圖核對 Context 卡片的中文介面名稱（影片叫「背景資訊」）。
- [ ] 讀官方的 Projects 頁面（`code.claude.com/docs/en/claude-projects`）。
- [ ] 跑 `mermaid.parse()` 驗證所有圖（本機沒裝 `mermaid` / `jsdom`）。
