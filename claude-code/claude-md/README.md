# Claude Code · Instruction Loading（指令載入機制）

CLAUDE.md、rules、imports 與 auto memory 是**如何**進到 context window 的 — 以及當它們沒進去時
該怎麼辦。

> **所有筆記的來源：** https://code.claude.com/docs/en/memory
> **查證日期：** 2026-08-04 · 版本相關細節請在信任前重新查證。

---

## 閱讀順序

| # | 筆記 | 涵蓋內容 |
| --- | --- | --- |
| 00 | [Mental Model](00-mental-model.md) | Concatenation 而非 precedence；三條軸線 |
| 01 | [Resolution Walk](01-resolution-walk.md) | 目錄樹搜尋、排序、eager vs lazy |
| 02 | [Scopes and Locations](02-scopes-and-locations.md) | 四個位置、`/init`、`claudeMdExcludes` |
| 03 | [Imports](03-imports.md) | `@path`、四層上限、`AGENTS.md` 橋接 |
| 04 | [Rules Directory](04-rules-directory.md) | `.claude/rules/`、path scoping、globs |
| 05 | [Auto Memory](05-auto-memory.md) | `MEMORY.md`、200 行限制、稽核 |
| 06 | [Lifecycle and Compaction](06-lifecycle-and-compaction.md) | 何時載入；`/compact` 後什麼還在 |
| 07 | [Enforcement Boundary](07-enforcement-boundary.md) | Guidance vs hooks vs permissions |
| 08 | [Debugging Playbook](08-debugging-playbook.md) | 依序檢查清單、症狀對照表 |

`00` 與 `08` 是值得反覆重讀的兩篇，中間七篇當參考資料。

---

## 值得背下來的三句話

1. **CLAUDE.md 是接在 system prompt 之後的一則 user message，不是 system prompt 的一部分。**
   它是 context，永遠不是 enforcement。
2. **檔案是 concatenate，不是 override。** Load order 只是 soft weighting。解衝突要靠**刪除**
   矛盾，不是搬動位置。
3. **只有 path-scoped rules 能減少啟動 context。** Imports 只是整理，成本完全相同。

---

## 共用實驗場

`01` 會在 `/tmp/walk-lab` 建一棵拋棄式目錄樹；`03`、`04`、`06` 都在它之上延伸。**建一次，然後
依序做完各篇的 Verify 段落** — 整個資料夾大約四小時可跑完，而那些實驗才是讓知識留下來的東西。

每一篇都附 `Verify` 段落正是為此。**Read-then-check，絕不 read-then-believe。**

---

## 一則體例說明

技術名詞、指令、路徑、設定鍵一律保留英文原文（CLAUDE.md、`paths` frontmatter、hook、
`permissions.deny`……），中文只負責解釋與描述。這樣做是為了讓你搜尋官方文件、閱讀錯誤訊息、
與人討論時，用的都是同一組詞彙。
