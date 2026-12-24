---
title: CLAUDE.md 06 — When to load
aliases: [when to load, 載入時機]
tags: [claude-code, claude-md, context]
created: 2026-08-06
related:
  - "[[01-loading-mode]]"
  - "[[04-rules]]"
  - "[[06b-compaction]]"
source: https://code.claude.com/docs/en/memory
---

# 06 · When to load

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `01`、`04`、`05`

> [!summary] TL;DR
> - **t = 0 啟動時**：managed policy、`~/.claude/CLAUDE.md` 與 user rules、root 到 cwd 的 walk-up 檔案、無 `paths` 的 project rules、`@` import（最多四層）、`MEMORY.md` 前 200 行 / 25KB。
> - **t > 0 按需**：cwd 底下子目錄的 CLAUDE.md、符合 `paths` 的 rules、memory topic files。
> - **永遠不會自動載入**：skills（要被呼叫或判定相關）、`MEMORY.md` 超過界線的內容。
> - path-scoped rule 要等 Claude 讀到符合的檔案才進 context，但規劃發生在讀檔之前；所以規劃階段就要知道的架構約束放 CLAUDE.md，動手時才需要的執行細節放 path-scoped rule。

`01`–`05` 講的是**載入什麼**。這一篇講**何時載入** — 以及當 context window 被擠壓時會發生什麼事。

---
## (A) t = 0 · Launch（啟動）

在你第一則訊息之前就完整載入：

- [Policy] 
  - Managed policy CLAUDE.md（或 managed settings 內嵌的 `claudeMd`）
- [Eager loading (fixed location)]
  - `~/.claude/CLAUDE.md` 與 `~/.claude/rules/*.md`
- [Eager loading (walk-up)]
  - 從 filesystem root 到 cwd 的每一個 `CLAUDE.md` / `CLAUDE.local.md`
- [No Path Rules]
  - Project `.claude/rules/*.md` 中**沒有** `paths` frontmatter 的
- [Import]
  - 所有經由 `@` import 觸及的檔案，最多四層
- [Memory]
  - Auto memory `MEMORY.md` 的前 200 行 / 25KB

---
## (B) t > 0 · On demand（按需）

Session 中途才進來，由 Claude 讀取檔案觸發：

- [Lazy Loading]
  - cwd **底下**子目錄裡的 `CLAUDE.md` / `CLAUDE.local.md`
- [Path Rules]
  - **有**符合 `paths` frontmatter 的 `.claude/rules/*.md`
- [Memory With Topic]
  - Auto memory topic files（`debugging.md` 等），以一般 file tools 讀取

---
## (C) 永遠不會自動載入

- Skills — 需被呼叫，或被判定與你的 prompt 相關
- 超過 `MEMORY.md` 200 行 / 25KB 界線的任何內容

---
## 執行細節 vs 規劃細節 （決定在哪個file寫）

### path-scoped rule 要等 Claude 讀到符合的檔案才進 context
```text
但 Claude 做決策的順序是:
1. 理解需求
2. 規劃架構、決定方案      ← rule 還不在 context
3. 開始讀檔、寫程式        ← rule 這時才到
```

---
### 例子 (有些規劃細節 應放在CLAUDE.md)

`.claude/rules/indexer.md`:
```markdown
---
paths: ["src/indexer/**"]
---
- 現有 collection 都是 768 維(Google text-embedding-004)
- 換 embedding model 需要重建全部 collection,不可混用
```
```text
你問:「幫我加一個支援本地 Ollama embedding 的選項,讓使用者可以選。」

Claude 開始規劃時,還沒讀任何 `src/indexer/` 的檔案。它可能設計出一個乾淨的 provider 抽象層,讓 Google 和 Ollama 可以動態切換 —— 架構上很漂亮,而且是你要的功能。

但 `nomic-embed-text` 是 768 維、`mxbai-embed-large` 是 1024 維。ChromaDB collection 的維度在建立時就固定了。這個「動態切換」的方案根本不成立,除非同時處理 collection 重建與遷移。

等 Claude 讀到 `src/indexer/vectorstore.py`,規則才進 context。這時 plan 已經寫完,可能連程式碼都動了一半。
```

---
### 該怎麼放

`CLAUDE.md`(架構約束,規劃階段就要知道):

```markdown
## 硬性約束
- Embedding 維度綁定 collection,換 model 必須連帶處理重建與遷移。
  任何涉及 embedding provider 的方案都要先講清楚這部分。
```

`.claude/rules/indexer.md`(執行細節,動手時知道就夠):

```markdown
---
paths: ["src/indexer/**"]
---
- collection 命名 user_<id>
- 查詢一律帶 knowledge_base_id filter
- client 用 lru_cache(maxsize=1) 取得
```
