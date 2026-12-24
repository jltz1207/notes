# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

This is Jason's personal technical knowledge base — a tree of Markdown notes, not a software project. There is no code to build, lint, or test, and no package manifest at the root. Work here means reading, writing, reorganizing, or auditing notes, not running an application.

Topics covered: LLM/AI engineering (LangGraph, RAG), Claude Code internals, Python (FastAPI, Pydantic, SQLAlchemy, Alembic, core syntax), databases (PostgreSQL), and Docker deployment.

## Repository organization

Top-level folders are subject areas: `ai/`, `claude-code/`, `code/python/`, `database/`, `deploy/docker/`, `investment/`. Within each, the convention is:

- **A `README.md` per topic folder acts as an index**, linking to every file below it with a one-line description of what it covers (e.g. `claude-code/README.md`, `ai/graph/README.md`, `code/python/fastapi/README.md`). When adding a new note file, add a corresponding line to its folder's `README.md` index — don't leave new files undiscoverable.
- **Subtopics get their own folder**, not just a longer filename (e.g. `code/python/fastapi/dependency-injection/`, `ai/graph/state-management/`). A folder typically holds several narrowly-scoped `.md` files rather than one long one.
- **Number file names only in folders with a learning order**: `NN-name.md` (`01-btree-index.md`), numbered by dependency, so a note comes after the ones it builds on. Folders of independent notes need no number prefix.
- **Images are saved as files in an `images/` folder next to the note**, linked by relative path: `![short description](images/langgraph-state-flow.png)`. Never embed base64 (`data:` URIs), inline or reference-style: GitHub does not render them, so the images are invisible on the web and on mobile.
  - **File name**: lowercase English kebab-case describing the content (`docker-workflow.png`), unique within that `images/` folder, with the extension matching the actual format. No spaces, no timestamps.
  - **Alt text**: always meaningful, in 繁體中文. Put each image on its own line, right where it's discussed.
  - **Link syntax**: standard Markdown only, not Obsidian `![[...]]` wikilinks, which GitHub does not render.
  - **Moving a note**: move its images with it (`git mv`) and re-check the links. Delete an image file only if no other note still references it.
  - Legacy `images/` folders from older export splits (`image1.png`, `image2.png`, ...) keep their file names; don't rename them unless asked.
  - If you're ever asked to split up a big export file: one file per topic, extract its images into the `images/` folder next to the topic files, and write a `README.md` index describing what landed where (see `ai/graph/README.md` and `code/python/fastapi/README.md` for the exact tone/format to match).
- Files named `concept.md`, `overview.md`, or `cmd.md` inside a single-topic folder (e.g. `claude-code/hooks/concept.md`) are the note itself — the folder exists to keep future related files on that topic nearby.

## Content conventions

- Language. Body text in 繁體中文 even though transcripts come out simplified — convert. Keep technical terms in English (VCP, pivot, RS Rating, tickers); gloss an uncommon one on first use: 「VCP（Volatility Contraction Pattern，波動收縮形態）」.

- Every note starts with frontmatter. Order of a note: frontmatter → TL;DR → numbered sections. Folder `README.md` indexes, `CLAUDE.md` and `progress.md` don't need it.

  ```yaml
  ---
  title: B-Tree Index
  aliases: [B-Tree, database index]
  tags: [database, postgresql, indexing]
  created: 2026-11-06
  related: ["[[02-row-locking]]"]
  ---
  ```

  - **All five fields**: `title`, `aliases`, `tags`, `created` (`YYYY-MM-DD`, the day the note was written), `related`.
  - **`related` is the only place for wikilinks** (`[[file-name]]`), and only to notes that exist. Links in the body stay standard Markdown.

- No self-test section. Do not append quizzes or review questions. Exception: if the speaker sets homework, record it as 「講者給的練習」 — that is content, not your invention.

- Concise, but every detail survives. The goal is 去蕪存菁, not summarising. Cut filler, repetition and false starts; keep every number, threshold, step, exception, causal link and judgement criterion. The test: could a reader who never saw the video reconstruct every actual decision rule the speaker gave? Never generalise a specific away — "市值要 3 億美元以上" must not become "市值要夠大".

- One idea per line; don't pack a paragraph into one sentence. A line that chains definition, process, stopping condition and examples with `：` and `，` is hard to read. Split it: a short lead sentence, then a bullet per point, with sub-bullets for qualifications; put a takeaway in its own `>` line.
  - Avoid:
    ```markdown
    **BPE（Byte-Pair Encoding）** 是一種 tokenization 演算法：從最小單位（字元或 byte）開始，反覆把語料裡最常一起出現的相鄰 pair 合併成一個新 token，直到 vocabulary 達到目標大小。GPT 系列、Llama、Qwen 都用 BPE 的變體（Section 2.3 的 6 個 tokenizer 都是）。
    ```
  - Prefer:
    ```markdown
    Token 數決定三件事：
    - API 費用
    - context window 用掉多少
    - `chunk_size` 實際多大

    > 而 token 怎麼切，不是語言學規則，是 **tokenizer 在訓練語料上數出來的統計結果**。

    - **是估計值**：實際送出時的 input tokens「可能有少量差異」。
        - 計數可能包含 Anthropic **為系統最佳化自動加入的 token**，`這些不收費`，帳單只算你的內容。
    ```

- Explain a brand-new concept the easy way first. When a note introduces a concept the reader hasn't met yet, open with an intuitive explanation before the formal one. Reference: `ai/context-engineering/01-fundamentals/01b-bpe.md` Section 1.3–3.1.
  - **Frame it as the question the reader would ask** (`vocab 裡要放「多大塊」的東西？`), not as a term (`為什麼是 subword`).
  - **Minimise analogies; explain with the running example itself.** The intuitive explanation should come from concrete inputs and outputs (real strings, token counts, a step-by-step trace), not from an everyday comparison. Use an analogy only when the concrete example cannot carry the idea on its own: at most one per note, kept to a single line, never as a section heading, and never reused as a running metaphor through later sections. Introduce the formal term (`word-level`, `OOV`) directly, next to the example.
    - Avoid: `### 0.1 運費按整個包裹算，不只是內容物`, then 箱子 / 說明書 / 附件 for template / system / tools.
    - Prefer: `### 0.1 使用者只打了 19 tokens，模型看到 187`, then one line per component with its measured token count.
  - **Walk through the options or steps one at a time**, each as its own short block ending in a `>` takeaway, instead of packing them into one comparison table. Keep the table for later reference sections.
  - **Show the mechanism step by step on the running example**: a trace where each line is one step (`規則 1：to k e n ...`), with a bullet explaining the non-obvious step (why a later `t` was not merged). The trace must come from real execution.
  - The formal details (code, edge cases, tie-breaking) come afterwards in their own sections.

- Show every calculation in full on the running example. Reference: `ai/context-engineering/01-fundamentals/02b-qkv.md` Section 5.3–5.6.
  - **Restate the input values** (vectors, matrices, weights) right next to the calculation; don't make the reader scroll back to find them.
  - **Don't skip terms that multiply to 0**, and don't jump straight to per-dimension sums: first show each item's contribution (one line per item), then the sum.
  - **Use one format for one kind of calculation** across the note, e.g. `第 1 格：[0, 0, 1, 0] · [0, 0, 3, 0] = 0×0 + 0×0 + 1×3 + 0×0 = 3`.

- Explain at the point of first use. If a step uses something the reader hasn't seen explained (how a vector was computed, why a formula divides by √d_k), put the explanation right there as a supplementary blockquote (see next rule) — don't defer it to a later standalone section. A later section is only for content that builds on the finished example.

- Put supplementary explanations in a blockquote. When a section's main flow needs a side explanation — a term the reader may not know (`l2` 是什麼？), a conversion between two related numbers (distance vs similarity), or a distinction between two easily confused terms (embedding model vs transformer model) — wrap the whole explanation in `>` so the reader can see it is a detour and skip it. References: `ai/rag/concept/basic/vector/04-vectors-in-rag.md` Section 3.3–3.4, `ai/rag/concept/basic/vector/03-tokenizer-model-pairing.md` Section 0.1.
  - **Open with a bold lead line** naming the question or topic (`> **Distance 和 similarity 怎麼換算**：`).
  - **Wrap the entire block**, including tables, code blocks and bullets: prefix every line with `> `, and write blank lines inside it as a bare `>`.
  - **Separate two adjacent blockquotes with `<br/>`**: a blank line alone leaves no visible gap, so the two read as one block. Pattern: `> ...last line` → blank line → `<br/>` → blank line → `> **Next lead**：...`.
  - **Put `<br/>` above a supplement of 3 or more lines**, even when the line before it is body text, not another blockquote: a long detour then starts visibly apart from the main flow. Pattern: `body text` → blank line → `<br/>` → blank line → `> **Lead**：...`. A 1–2 line blockquote needs no `<br/>` above it.
  - **Callouts are exempt from both `<br/>` rules**: only plain blockquotes need it. `> [!note]`, `> [!warning]` and other `> [!...]` callouts already render as their own box, so they need no `<br/>` before or after them, even next to another callout or blockquote.
  - **The main flow must still read without it.** If the content is part of the argument itself, it is not a supplement; keep it in the body.
  - **Not a substitute for callouts or takeaways**: `> [!warning]` / `> [!note]` keep their meanings (see "Use callouts for consequences"), and a one-line `>` takeaway stays a single line. A supplement may end with its own takeaway line inside the same blockquote.
  - The 實測 / 推論 / 示意 labels still apply inside the blockquote.

- Write cross-references in exactly one form, `<u>Section N.N</u>`: `見 <u>Section 1.3</u>`, `[02-attention.md](02-attention.md) <u>Section 3.3</u>`. Not `§N.N`, not 「第 N 節」, not a bare `4.3`, not `Section N.N` without the underline — one form keeps renumbering to a single grep.
  - Each number gets its own wrapper: `<u>Section 5.4</u>、<u>Section 5.5</u>`, not `<u>Section 5.4、5.5</u>`.
  - Not inside headings or code blocks.
  - After moving or renumbering sections, grep the note and its siblings for `Section ` (and legacy `§` / 「第 N 節」), and check that each reference's target heading still says what the sentence expects; report any that don't.

- Prefer diagrams and tables over prose. Whenever the content is a process, a filtering/narrowing funnel, a classification, a comparison, or a cause-effect chain, reach for mermaid or a markdown table first. Funnels with real numbers are especially worth a flowchart. Wrap CJK node labels in double quotes — A["第一階段<br>做底"] — or mermaid fails to parse.

- Diagrams show the note's own concrete example, not abstract boxes. A node labelled `Query` → `Retriever` → `Document` teaches nothing; `Query：ACME operating margins` → `BM25 2.21（同分）` does. See `ai/rag/concept/advanced/rag_techniques/contextual-retrieval/01-concept.md` for the reference style.
  - **Real data in the labels**: actual strings, file names, token ranges, timestamps and measured scores. Every number in a diagram must match the 實測 output in the same note; anything illustrative is labelled 示意 or 未實測.
  - **One running example per note**, reused across diagram, code and prose, so the reader never has to map between two examples.
  - **Problem before fix, before/after on the same input**: draw what goes wrong first (e.g. two chunks tie at 2.21), then the fix with the same input, and put the delta on the edge (`+1.125（多了 acme）`).
  - **One diagram per phase or question**: split ingestion vs query time, request 1 vs request 2; number steps ①②③ when the prose refers to them.
  - **Decision flowcharts put example inputs on the edges** (`是：JIRA-4802 status?`), including the cases that go wrong (`⚠️ 如何重設密碼？也被分到這裡`).
  - **Pick the type by what the reader asks**: flowchart for pipelines and decisions; sequenceDiagram for timing or repeated calls, with timestamps in the messages; pie for how a budget is split; subgraphs for side-by-side comparison; `==>` to highlight the path that matters; `classDef` for status colours.
  - **Under every diagram, 1–3 bullets saying what to look at** — the conclusion, not a restatement of the boxes.
  - **Syntax pitfalls**: quote every label containing CJK, punctuation or brackets (edge labels too: `-->|"是"|`); no HTML entities or raw `<` / `>` inside labels — write 低於 / 大於. When possible, run every block through `mermaid.parse()` (npm `mermaid` + `jsdom`) before finishing.

- Horizontal rule before every heading. The line directly above any `#`, `##` or `###` heading must be `---`, and `---` itself must have a blank line above it — otherwise Markdown reads the preceding text line as a setext `##` heading. Pattern: `text` → blank line → `---` → `## Heading`. Exceptions: headings inside code blocks, and the first heading right after the frontmatter's closing `---` (that `---` already counts).
  - A `###` that directly follows its own `##` with no body text in between must **not** have a `---` above it — write `## 1. 概念` → blank line → `### 1.1 …`, never an empty-looking rule between them.
  - Likewise, a `##` that directly follows the note's `#` title with no body text in between must **not** have a `---` above it — write `# Title` → blank line → `## 1. …`. Many renderers already draw an underline under `#`, so an extra `---` shows up as two stacked lines.

## Writing technical notes (tools, CLI, config)

These apply to notes about a tool's behavior (e.g. `claude-code/7_worktree-with-claude/`), on top of the conventions above. The goal is that a reader understands *why* before *what*, and can tell measured facts from claims.

- **Break every `##` section into `###` subsections that follow a question order**, picking only the ones that apply:
  1. 為什麼要注意 / 這個設定在決定什麼 — the problem it solves, or what goes wrong without it
  2. 圖解 — a mermaid diagram built from a concrete example (real commit SHAs, real paths), not abstract boxes
  3. 實測 — the measured result, as a table or verbatim output
  4. 該選哪一個 / 判斷流程 — a decision flowchart framed as the question the reader actually asks
  5. 怎麼設定 / 被擋了怎麼辦 — the exact config or command, both the persistent and one-off form
  6. 限制 / 細節 / 適用範圍 — edge cases, version requirements, exceptions
  A section that is one flat table plus a few bullets is not finished.
- **Explain every flag and command the first time it appears.** For a one-liner that hides several steps (e.g. `claude -w name`), show the equivalent plain commands it replaces. When output has a non-obvious marker (`locked`, a `+` in `git branch`), say what it means.
- **Measure, don't paraphrase the docs.** Run the demo in a throwaway repo (never in this vault), paste real output, and normalize absolute paths to placeholders declared in the 查證 callout (`<lab>`, `<main>`). Every claim is one of three kinds, and must be labelled when it isn't the first:
  - **實測** — ran it, output shown
  - 引自官方文件，未實測 — mark per section or per bullet
  - **推論** — reasoning from measured facts; say what it's inferred from
- **When measurement contradicts or narrows the docs, say so explicitly** in a `> [!note] 和官方文件的差異` callout: quote the doc line, state which case it holds for, and which case it doesn't.
- **Include negative results.** What was *not* blocked / *not* released / *not* loaded is as useful as what was. If a test was inconclusive because something else interfered, say that instead of drawing a conclusion.
- **Use callouts for consequences, not decoration**: `> [!warning]` for anything that loses work or silently removes a safety net (e.g. "remove deletes the branch too", "after resume the session is no longer isolated"); `> [!note]` for doc differences.
- **Keep the TL;DR in sync with the body.** After rewriting a section, re-read the TL;DR bullet that summarizes it; if a measurement changed the conclusion, the TL;DR changes too.
- **Section cross-references must stay correct** (`[02-lifecycle.md](02-lifecycle.md) <u>Section 3</u>`). After renumbering a file, grep sibling notes for `Section` references to it (and for legacy `§` references in older notes).

## Working style expected in this repo

- When asked to audit or explain notes rather than edit them, stay read-only and cite claims as `file.md:line`. Don't soften gaps to be encouraging, and don't claim something is covered if you can't point to where.
- Prefer extending the existing structure (add a file + index entry in the right topic folder) over introducing a new top-level convention.
- Don't "fix" casual git commit messages or repo quirks (e.g. date-only commit messages) — this is a personal repo, not a team project with commit-message standards.
