---
title: Claude Code — Compaction 觸發閾值與 What-Survives 精確版
aliases: [compaction threshold, autocompact, what survives compaction]
tags: [claude-code, context, compaction]
created: 2026-08-10
type: system-behavior
status: draft
prerequisites: [2_context-and-cost/claude-md/06b-compaction, 2_context-and-cost/00-prompt-cache-invalidation]
related:
  - "[[06b-compaction]]"
  - "[[00-prompt-cache-invalidation]]"
last_reviewed: 2026-08-10
checked_against_version: "code.claude.com/docs/en/context-window (fetched 2026-08-10)"
---

# Compaction 觸發閾值與 What-Survives 精確版

> [!summary] TL;DR
> - **沒有固定的「92%」預設閾值**：沒設 window size 時，Claude Code 在對話達到該模型的 context 上限時才 compact。
>     - 例外：cloud session 接近上限就 compact；部分模型在 200K 邊界 compact；Sonnet 5 用 per-model 預設閾值。
> - 三層可調，優先權由低到高：`/autocompact <size>`（存檔）→ `--autocompact` flag（單次）→ `CLAUDE_CODE_AUTO_COMPACT_WINDOW` 環境變數；範圍 100K–1M token。
> - `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` 是另一回事：設定 window 內提前多少百分比觸發。
> - compaction 後：project-root CLAUDE.md、無 `paths` 的 rules、auto memory 從磁碟重新注入；path-scoped rules 和巢狀 CLAUDE.md 要再讀到對應檔案才回。
> - 已呼叫過的 skill body 會回來（單一 ≤5,000、總 ≤25,000 token）；**skill description 索引不會回來**，沒呼叫過的 skill 要等重啟才再出現。

---
## 觸發條件

gap-analysis 11.2 原本的提問是「compaction 觸發點的確切百分比數字（~92%）」，但這個前提本身查證後不成立。
- 依官方文件（`code.claude.com/docs/en/context-window`，2026-08-10 查證），**沒有一個固定的「92%」預設閾值**。

預設行為是：

> 沒有設定任何 window size 時,Claude Code 在對話達到該模型的 context 上限時才 compact。

也就是「幾乎滿了才 compact」,而非某個固定百分比提前觸發,但有幾個例外會提前:

- Cloud sessions(`claude-code-on-the-web`)在接近上限時就 compact。
- Sonnet 4.6、Opus 4.6(未開 extended context 時)在 200K 邊界 compact;Opus 4.8、Opus 5 若跑在 200K context window(例如 Amazon Bedrock、Google Cloud Agent Platform、Microsoft Foundry)也是 200K 邊界。
- Sonnet 5 在「該模型的預設閾值」compact——官方文件未給出一個跨模型統一的百分比數字,而是連到 model-config 頁面的 per-model 設定,本篇未進一步查證該頁確切數字。

> [VERIFY]:Sonnet 5「預設閾值」的確切數字(`/docs/en/model-config#sonnet-5-context-window`)本篇未追查,只確認了它不是一個寫死在 context-window 頁面上的通用百分比。

---
## 可調整的三個層級

- **`/autocompact <size>`**(例如 `/autocompact 500k`):存進使用者設定的 `autoCompactWindow`,套用到當前 session;若更高優先權的 scope(如 managed settings)已經設了這個 key,指令會存下你的值但這次 session 仍吃該 scope 的 window,並且指令會告訴你這件事。
- **`--autocompact` CLI flag**:只影響這次啟動,不改變存檔設定;不受更高優先權 scope 覆蓋(這點跟 `/autocompact` 指令不同)。
- **`CLAUDE_CODE_AUTO_COMPACT_WINDOW` 環境變數**:優先權最高,設定時會蓋過指令、flag 與存檔設定。

接受的數值範圍是 100K–1M token(環境變數只接受純數字 token 數,指令與 flag 額外接受 `500k`/`1M`/`200`(=200,000)這幾種寫法),並且會被 model 本身的 context window 上限封頂。

另外還有 `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` 這個環境變數,語意跟上面三個不同——它不是設定 window 的絕對 token 數,而是設定「window 內部提前多少百分比觸發」,例如設成 `70` 就是在 window 的 70% 容量時提前 compact,而不是等到 window 滿。

---
## 影響範圍(what survives compaction,精確版)

`2_context-and-cost/claude-md/06b-compaction.md` 既有的三行表(root CLAUDE.md 存活、sub-folder 不存活、口頭指令不存活)方向正確,但官方文件給出更完整的清單:

| 機制 | Compaction 後 |
|---|---|
| System prompt、output style | 不受影響,本來就不是 message history 的一部分 |
| Project-root CLAUDE.md、無 `paths` 的 rules | 從磁碟重新注入 |
| Auto memory | 從磁碟重新注入 |
| 有 `paths:` frontmatter 的 rules | 消失,直到再次讀到符合的檔案 |
| Sub-folder 的巢狀 CLAUDE.md | 消失,直到再次讀到該目錄下的檔案 |
| **已被呼叫過的 skill body** | 重新注入,但單一 skill 上限 5,000 token、總預算上限 25,000 token,超過時最舊呼叫的先被丟棄 |
| **Skill description 索引**(啟動時列出所有可呼叫 skill 的清單) | **不會**重新注入——這是之前 vault 裡完全沒記載的一點:只有「這個 session 實際呼叫過的」skill body 會回來,沒被呼叫過的 skill 連 description 都要等重啟才會再出現 |
| Hooks | 不適用——hook 是程式碼、不是 context 的一部分,不存在「存不存活」的問題 |

**Skill description 索引不回來**這一點,對 ACTIVE_DELIVERABLE(要寫至少 2 個 skill)有直接影響:如果一次長 session 中途 compact 過,而某個 skill 從未被呼叫過,之後 Claude 對它的「可呼叫性」認知會消失,直到下次重啟 session——這是既有 `decisions/02-skill-vs-claude-md.md`、`4_skills/02-auto-invocation.md` 都沒觸及的一個 compaction 特例。

---
## 如何觀察/驗證

- `/context` 查看目前 session 實際的 token 分佈與是否接近觸發點。
- 依 `2_context-and-cost/00-prompt-cache-invalidation.md` 已知的 [VERIFY] 缺口,本篇同樣未能給出「如何直接觀測某次請求是否命中 auto-compact 前的閾值」的具體指令,只能透過 `/context` 的用量百分比間接推算。

---
## References
- 官方文件:`code.claude.com/docs/en/context-window`(fetched 2026-08-10,「What survives compaction」表格與 auto-compact window 設定章節出處)
- `2_context-and-cost/claude-md/06b-compaction.md`(既有的簡化版三行表)、`2_context-and-cost/00-prompt-cache-invalidation.md`
