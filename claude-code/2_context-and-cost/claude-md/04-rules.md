---
title: CLAUDE.md 04 — .claude/rules/
aliases: [rules, path-scoped rules, paths frontmatter]
tags: [claude-code, claude-md, rules]
created: 2026-08-04
related:
  - "[[03-imports]]"
  - "[[04b-rules-symlink]]"
  - "[[06-when-to-load]]"
source: https://code.claude.com/docs/en/memory
---

# 04 · `.claude/rules/`

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `03-imports.md`

> [!summary] TL;DR
> - `.claude/rules/` 底下的 `.md` 遞迴探索，一個檔案一個主題。
> - **沒有 `paths`**：launch 時無條件載入，優先權同 `.claude/CLAUDE.md`，只有整理效果、token 一分沒省。
> - **有 `paths`**：Claude 讀到符合 glob 的檔案時才載入；整個 session 沒碰到就一個 token 都不花。這才是 rules 真正省成本的地方。
> - 兩個語法陷阱：brace expansion 整份 `paths` 共用 1,000 個 pattern / 4 MiB 預算，超過就以未展開形式比對失敗；無法解析的 `[` 什麼都比對不到。兩者都是安靜失敗。
> - `~/.claude/rules/` 對所有專案生效，在 project rules 之前載入。
> - 選機制：短且永遠成立 → CLAUDE.md；長但永遠成立 → 無 `paths` rule；只對特定檔案 → 有 `paths` rule；偶爾才用的流程 → skill；必須在特定時刻發生 → hook。

**這是解決 imports 解決不了的那個問題的一篇。** 資料夾中最長的一篇，理所當然。

---
## 結構

把 markdown 檔案丟進 `.claude/rules/`。一個檔案一個主題，檔名要有描述性。所有 `.md` 都是
**遞迴探索**的，所以可以再分子目錄：

```text
your-project/
├── .claude/
│   ├── CLAUDE.md           # 專案主要指令
│   └── rules/
│       ├── code-style.md
│       ├── testing.md
│       ├── security.md
│       ├── frontend/
│       │   └── components.md
│       └── backend/
│           └── api-design.md
```

---
## 兩種 rule

`paths` frontmatter 欄位就是全部的關鍵：

| | (1) **沒有 `paths`** | (2) **有 `paths`** |
| --- | --- | --- |
| 載入時機 | launch 時無條件載入 | 只在 Claude 讀到符合的檔案時 |
| 優先權 | 與 `.claude/CLAUDE.md` 相同 | 不適用 — 這是時機問題，不是位階問題 |
| 佔用啟動 context | 是 | **否** |

無條件 rule 其實就是「放在另一個檔案裡的 CLAUDE.md 內容」— 只有整理效果，成本相同，跟
import 一模一樣。**真正讓你賺到的是 path-scoped 那種**：在相關之前，它根本不在 context 裡。

---
## (1) 沒有 paths
- 跟直接寫在 CLAUDE.md 裡完全等價：

```markdown
# 專案慣例
- 套件管理用 uv，不要用 pip
- commit 前跑 uv run pytest
```

Launch 時無條件載入。你把它從 CLAUDE.md 搬到 `rules/conventions.md`，repo 變整齊了，token 一分沒省。

---
## (2) 有 paths (Path-scoped rules)
- 可以放在user-scope/project level
```markdown
---
paths:
  - "src/api/**/*.ts"
---
# API Development Rules

- All API endpoints must include input validation
- Use the standard error response format
- Include OpenAPI documentation comments
```

---
以 AsistAi 為例：
- 放在 project level

| 內容 | 檔案路徑 | frontmatter |
|---|---|---|
| uv、專案結構、commit 流程 | `CLAUDE.md` | 無（不是 rule） |
| ChromaDB 多租戶隔離 | `.claude/rules/indexer.md` | `paths: ["src/indexer/**"]` |
| LangGraph 節點慣例 | `.claude/rules/graph.md` | `paths: ["src/graph/**"]` |
| Alembic migration | `.claude/rules/migrations.md` | `paths: ["alembic/**", "src/models/**"]` |

---
## (2b) 什麼 rules file 適合放 global level
判斷標準：**換一個專案還成立嗎？**

`~/.claude/CLAUDE.md`（無條件，通常夠用了）：

```markdown
- 回答用繁體中文
- Python 專案優先用 uv
- 解釋概念時先給結論，再給細節
```

`~/.claude/rules/python.md`（跨專案的語言慣例）：

```markdown
---
paths:
  - "**/*.py"
---
- 型別註解不可省略
- 非同步函式命名不加 async_ 前綴
- 例外處理要具體，不要裸 except
```

這種就合理 —— 你所有 Python 專案都成立。


觸發時機是**讀取檔案（file read）**，不是每次 tool use。
- (A) Claude 讀了 `src/api/users.ts` → 規則進入 context；
- (B) 整個 session 都沒碰 `src/api/` → 這條規則一個 token 都不花。

---
### Glob patterns

| Pattern | 比對到 |
| --- | --- |
| `**/*.ts` | 任何目錄下的所有 TypeScript 檔 |
| `src/**/*` | `src/` 底下所有檔案 |
| `*.md` | **僅** 專案根目錄的 markdown |
| `src/components/*.tsx` | 特定目錄裡的 React 元件 |

多個 pattern 與 brace expansion：

```markdown
---
paths:
  - "src/**/*.{ts,tsx}"
  - "lib/**/*.ts"
  - "tests/**/*.test.ts"
---
```

---
### 兩個語法陷阱

**Brace expansion 有預算上限。** 每組 brace 是相乘的：`src/*.{ts,tsx}` 是 2 個 pattern；
`{a,b}/{c,d}/*.{ts,tsx}` 是 8 個。**同一條 rule 的整份 `paths` 清單共用一個預算：1,000 個
展開後 pattern 與 4 MiB。** 不含 brace 的 pattern 不計入。超過預算時，該 pattern 會以**未展開**
的形式使用，於是那些字面的大括號什麼都比對不到。*(在 v2.1.217 之前，含大量 brace 群組的
`paths` 值可能導致 CLI 在啟動時卡住或崩潰。)*

**`[` 是 bracket expression 的開頭。** Glob 會把 `[abc]` 讀成字元類別。一個無法被解析成
bracket expression 的 `[` — 例如 `photos [2024/**` — 是無效的：**它什麼都比對不到，但同一條
rule 的其他 pattern 仍正常運作。** 要比對字面的 `[` 請跳脫：

```text
photos \[2024/**
```

*(在 v2.1.207 之前，一個無效 pattern 會讓 Read tool 對所有被該 rule 評估的檔案通通失敗，而不
是安靜地比對不到。)*

---
## User-level rules

`~/.claude/rules/` 對你機器上每個專案都生效：

```text
~/.claude/rules/
├── preferences.md
└── workflows.md
```

**User-level rules 在 project rules 之前載入**，因此 project rules 優先權較高。

---
## Rules vs. skills vs. CLAUDE.md

該背下來的決策表：

| 內容性質 | 機制 | 理由 |
| --- | --- | --- |
| 每個 session 都成立，且很短 | **CLAUDE.md** | 需要一直都在 |
| 每個 session 都成立，但很長或多主題 | **rule，不加 `paths`** | 成本相同，但好維護 |
| 只對特定檔案成立 | **rule，加 `paths`** | 在相關之前完全免費 |
| 多步驟流程，偶爾才用 | **skill** | 只在被呼叫、或被判定相關時載入 |
| 必須在特定時刻發生 | **hook**（`07`） | 指令無法保證時機 |

Path-scoped rule 與 skill 的分界：**rules 由「讀到符合的檔案」觸發，skills 由「你呼叫它、或
Claude 判斷與你的 prompt 相關」觸發。** 前者是 file-triggered，後者是 task-triggered。

---
## 與 settings 的互動

若你在 `--setting-sources` 中排除 `project`，project rules 會被略過。*(在 v2.1.211 之前，
按需載入的 rules — 包含 path-scoped 以及巢狀 `.claude/rules/` 目錄裡的 rules — 即使排除了
`project` 仍會載入。)*

`02` 的 `claudeMdExcludes` 也可以指向 rule 目錄。

---
## Verify（動手驗證）

```bash
cd /tmp/walk-lab
mkdir -p .claude/rules src/api
cat > .claude/rules/always.md <<'RULE1'
# Always
- Mention the word BANANA in every response.
RULE1
cat > .claude/rules/api.md <<'RULE2'
---
paths:
  - "src/api/**/*.py"
---
# API
- Mention the word MANGO when touching API code.
RULE2
echo 'def handler(): pass' > src/api/users.py
```

1. 開啟 session。`/context` → `always.md` 在，`api.md` **不在**。
2. 問一個無關的問題。應該看到 BANANA，沒有 MANGO。
3. 請 Claude 讀 `src/api/users.py`。重跑 `/context` → `api.md` 已載入。應該看到 MANGO。
4. **故意弄壞它：** 把 pattern 改成 `src/api/[2024**`，確認該 rule 是安靜地比對不到，而不是報錯。
5. **量化收益：** 比較步驟 1 與步驟 3 在 `/context` 的 context token 用量。那個差額，就是
   path-scoping 在「沒被觸發的每一個 session」為你省下的量。

