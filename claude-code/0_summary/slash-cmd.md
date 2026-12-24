---
title: Claude Code — Slash commands quick reference
aliases: [slash commands, slash-cmd]
tags: [claude-code, slash-command, cheatsheet]
created: 2026-08-04
related:
  - "[[01-plugin-essentials]]"
  - "[[06-marketplace-and-lifecycle]]"
  - "[[01-skill-md-frontmatter]]"
---

# Claude Code — Slash commands quick reference

> [!summary] TL;DR
> - Context：同一個 task 要騰出空間用 `/compact`，換 task 用 `/clear`，換專案又不想失去 prompt cache 用 `/cd`。
> - 分派工作：大改動之前用 `/plan`，試另一個方向用 `/branch` / `/fork`，只要摘要的旁支探索用 `/subtask`，整個 codebase 的 migration 用 `/batch`（在平行的 worktree 執行）。
> - 背景：`/loop` 定時輪詢，`/background` 把整個 session 放到背景，`/autofix-pr` 在 cloud 看著 CI。
> - 自己的 skill 可以用 `$ARGUMENTS`、依位置的 `$N`，或 frontmatter `arguments:` 命名的參數接收文字。

---
## Index

- [Context and session](#context-and-session)
- [Direction and delegation](#direction-and-delegation)
- [Loops and background work](#loops-and-background-work)
- [Investigation and generation](#investigation-and-generation)
- [Review](#review)
- [Reporting](#reporting)
- [Semi-structured (constrained values, not free prose)](#semi-structured-constrained-values-not-free-prose)
- [Your own skills](#your-own-skills)
- [Takes no arguments](#takes-no-arguments)

---
## Context and session

| 語法 | 作用 | 什麼時候用 | 例子 |
|---|---|---|---|
| `/compact [instructions]` | 把對話整理成摘要，騰出 context；可以加指示，決定要保留什麼 | 同一個 task，context 快滿了，需要空間但不想重來 | `/compact keep the reranker latency numbers and the ChromaDB filter bug we found` |
| `/clear [name]` | 用空的 context 開始新對話；加上名稱會標示舊對話，方便在 `/resume` 選單找到 | 換到不相關的 task，不讓舊 context 影響 | `/clear hybrid-search spike` |
| `/rename [name]` | 改 session 名稱，顯示在 prompt bar；不給名稱時，從歷史自動產生 | 同時開好幾個 terminal，分不清哪個是哪個 | `/rename adaptive-chunking-cjk-fix` |
| `/export [filename]` | 把對話匯出成純文字；有給檔名就直接寫入，不開 dialog | 把 debug 過程存檔，給自己的筆記或同事。<br>/export 依賴本機的互動式 terminal 功能，或桌面版的匯出 hook | `/export ~/notes/rag-eval-session.txt` |
| `/add-dir <path>` | 讓這個 session 可以存取另一個目錄的檔案；不會讀那裡的 `.claude/` 設定，但會讀它的 skill | Backend 的 session 需要讀 frontend repo | `/add-dir ../asistai-frontend` |
| `/cd <path>` | 把 session 移到新的 working directory；做法是附加新的 `CLAUDE.md`，不重建 system prompt，所以保留 prompt cache | 換專案，但不想失去對話 | `/cd ~/projects/asistai/backend` |

---
## Direction and delegation

| 語法 | 作用 | 什麼時候用 | 例子 |
|---|---|---|---|
| `/plan [description]` | 進入唯讀的 plan mode；有寫描述就立刻開始規劃那個 task | 改動大到「方向錯了會越錯越多」之前 | `/plan add BM25 hybrid retrieval alongside the existing Chroma vector search` |
| `/goal [condition]` | Claude 跨多個 turn 持續工作，直到條件達成 | 需要多個 turn，而且完成條件很明確 | `/goal pytest tests/retrieval passes and ruff reports no errors` |
| `/btw [question]` | 回答旁支的問題，不加進對話 | 工作到一半想快速查個東西，不想污染 context | `/btw does asyncpg pool sizing interact with Celery prefork workers?` |
| `/branch [name]` | 從這裡分支對話並切換過去；原本的對話可以用 `/resume` 找回 | 自己試另一個方向，隨時可以回頭 | `/branch try-pgvector-instead` |
| `/fork [prompt]` | 把對話複製到獨立的背景 session，你繼續在這裡工作 | 兩個方向都值得同時進行 | `/fork write the Alembic migration for the document_chunk table changes` |
| `/background [prompt]` | 把整個 session 變成 background agent，釋放 terminal；用 `claude agents` 監看 | 要跑很久、想先離開的 task | `/background finish the ingestion pipeline tests, then stop` |
| `/subtask` | 把旁支工作交給 subagent，完成後回報到這個對話 | 想要探索結果的摘要，不想把過程全塞進 context | `/subtask find every call site of get_vectorstore()` |
| `/batch <instruction>` | 把大改動拆成 5–30 個獨立單位，每個單位在自己的 git worktree 開一個 background subagent；各自實作、測試、開 PR | 整個 codebase 的 migration，或機械式套用同一個 pattern | `/batch migrate all sync SQLAlchemy queries in app/ to async` |

---
## Loops and background work

| 語法 | 作用 | 什麼時候用 | 例子 |
|---|---|---|---|
| `/loop [interval] [prompt]` | session 開著時重複執行同一個 prompt；不寫間隔就由 Claude 自己決定 | 輪詢外部狀態，或每次修改後都要做的檢查 | `/loop 10m check if the nightly ingestion job finished and summarize failures` |
| `/autofix-pr [prompt]` | 開一個 cloud session 看著目前 branch 的 PR；CI 失敗或 reviewer 留言時，推送修正；可以用 prompt 縮小它的範圍 | 已經開了 PR，不想一直盯著 CI | `/autofix-pr only fix lint and type errors, don't touch test assertions` |

---
## Investigation and generation

| 語法 | 作用 | 什麼時候用 | 例子 |
|---|---|---|---|
| `/debug [description]` | 打開這個 session 的 debug log，讀 log 來找問題；描述可以讓分析更集中 | 只看 code 找不出原因的 runtime 行為 | `/debug uvicorn hangs on shutdown under --reload on Windows` |
| `/deep-research <question>` | 在背景同時做多個 web search，交叉核對來源，寫出附引用的報告 | 要了解整體狀況、一次搜尋不夠的問題 | `/deep-research current tradeoffs between ColBERT-style late interaction and cross-encoder reranking` |
| `/dataviz [request]` | 圖表和 dashboard 的設計指引，會檢查色盲友善和對比 | 把 eval 數字變成容易讀的圖 | `/dataviz chart recall@k across three chunking strategies` |
| `/design-sync [hint]` | 轉換 repo 裡的 React design system，上傳到 Claude Design；hint 是它的名稱 | 每個 design system 做一次，有改動時再做 | `/design-sync AsistAi DS` |

---
## Review

| 語法 | 作用 | 什麼時候用 | 例子 |
|---|---|---|---|
| `/code-review` | review 目前的 diff，找正確性 bug 和可以清理的地方 | commit 之前的預設檢查 | `/code-review` |
| `/code-review [level] [--fix]` | 更深入的 effort level；`--fix` 把結果直接套用到 working tree | 想直接修好 diff，不只是列出問題 | `/code-review high --fix` |
| `/code-review [target]` | 只 review 某個 path | diff 很大，只有一部分重要 | `/code-review app/retrieval/` |
| `/code-review [level] <pr#> [--comment]` | 用多個 agent review 一個 PR；`--comment` 把結果貼成 GitHub 的 inline comment | 認真 review 別人的 PR | `/code-review high 412 --comment` |
| `/code-review ultra` | 在 cloud 做深入的 multi-agent review | 上線不容易 rollback 的東西之前 | `/code-review ultra` |

---
## Reporting

| 語法 | 作用 | 什麼時候用 | 例子 |
|---|---|---|---|
| `/bug [report]` | 回報 bug；自己選擇要附上多少 session 歷史，並在同意畫面確認 | 可以重現、值得讓 Anthropic 知道的問題 | `/bug the /context grid double-counts skill descriptions after compaction` |
| `/feedback [report]` | 用同樣的 dialog 和同意步驟送出產品意見 | 缺少功能，而不是 bug | `/feedback I want /compact to accept a token budget, not just focus instructions` |

---
## Semi-structured (constrained values, not free prose)

| 語法 | 作用 | 什麼時候用 | 例子 |
|---|---|---|---|
| `/config [key=value]` | 不開 Settings UI，直接改設定；`/config --help` 列出所有 key | 快速切換一個已知的設定 | `/config thinking=false` |
| `/model [model]` | 切換 model 並存成預設；在選單按 `s` 只切換這個 session | 依 task 的成本和難度選 model | `/model opus` |
| `/advisor [model]` | 在關鍵時刻請教第二個 model；接受 `opus`、`sonnet` 或完整的 model ID | 困難的架構決定，想要第二意見 | `/advisor opus` |
| `/mcp reconnect <server>` | 不開 dialog，重新連接一個斷線的 MCP server | Session 進行到一半 server 斷線 | `/mcp reconnect postgres` |
| `/plugin <subcommand>` | 直接操作 plugin：`list`、`install`、`enable`、`disable` | 從 marketplace 安裝 | `/plugin install skill-creator@claude-plugins-official` |
| `/copy [N]` | 複製倒數第 N 個回應；有 code block 時會開選單（按 `w` 寫入檔案） | 只要複製一段 code，尤其是透過 SSH 時 | `/copy 2` |

---
## Your own skills

每個自訂的 skill 都可以用 `$ARGUMENTS` 接收文字。

| 欄位 | 作用 | 什麼時候用 | 例子 |
|---|---|---|---|
| `$ARGUMENTS` | 展開成 command 名稱後面輸入的所有內容；body 裡沒有寫時，參數會以 `ARGUMENTS: <value>` 附加在最後 | 只有一段文字輸入 | `/fix-issue 412` → "Fix GitHub issue 412..." |
| `$ARGUMENTS[N]` / `$N` | 依位置取值，從 0 開始 | 參數數量固定的 command | `/migrate-component SearchBar React Vue` → `$0`, `$1`, `$2` |
| `arguments:` frontmatter + `$name` | 名稱依順序對應位置，placeholder 讀起來像一般文字 | 想讓 skill 內容容易讀 | `arguments: [component, from, to]` → `$component`, `$from`, `$to` |
| `argument-hint:` | autocomplete 時顯示的提示 | 會忘記參數怎麼寫的 skill | `argument-hint: [issue-number]` |

依位置取值時用 shell 的方式解析，所以多個單字的值要加引號： `/my-skill "hybrid search" retrieval`.

```yaml
---
description: Fix a GitHub issue following our standards
disable-model-invocation: true
argument-hint: [issue-number]
---
Fix GitHub issue $ARGUMENTS following our coding standards.
```

---
## Takes no arguments

`/help`, `/context [all]`, `/diff`, `/init`, `/memory`, `/permissions`, `/hooks`, `/skills`, `/doctor`, `/usage`, `/tasks`, `/status`, `/insights`, `/recap`, `/rewind`, `/resume`, `/teleport`, `/remote-control`, `/simplify`, `/security-review`, `/review`, `/verify`, `/run`, `/focus`, `/vim`, `/exit`，另外還有只接受固定選項的 (`/effort low|medium|high|xhigh|max|ultracode|auto`, `/color red|blue|…|default`, `/fast on|off`).