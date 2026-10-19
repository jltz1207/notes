# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

This is Jason's personal technical knowledge base — a tree of Markdown notes, not a software project. There is no code to build, lint, or test, and no package manifest at the root. Work here means reading, writing, reorganizing, or auditing notes, not running an application.

Topics covered: LLM/AI engineering (LangGraph, RAG), Claude Code internals, Python (FastAPI, Pydantic, SQLAlchemy, Alembic, core syntax), databases (PostgreSQL), and Docker deployment.

## Repository organization

Top-level folders are subject areas: `ai/`, `claude-code/`, `code/python/`, `database/`, `deploy/docker/`, `investment/`. Within each, the convention is:

- **A `README.md` per topic folder acts as an index**, linking to every file below it with a one-line description of what it covers (e.g. `claude-code/README.md`, `ai/graph/README.md`, `code/python/fastapi/README.md`). When adding a new note file, add a corresponding line to its folder's `README.md` index — don't leave new files undiscoverable.
- **Subtopics get their own folder**, not just a longer filename (e.g. `code/python/fastapi/dependency-injection/`, `ai/graph/state-management/`). A folder typically holds several narrowly-scoped `.md` files rather than one long one.
- **Images are inlined as base64 data URIs**, not saved as separate files: `![short description](data:image/png;base64,iVBORw0...)`, with the MIME type matching the actual format (`image/png`, `image/jpeg`, `image/gif`, `image/webp`). Always give a meaningful alt text — it's the only readable part of the line. Put each image on its own line, right where it's discussed.
  - Existing `images/` folders (from older export splits, where images were pulled out into `image1.png`, `image2.png`, ...) are legacy. Leave them and their relative links alone unless explicitly asked to convert a note; when converting, replace each link with the base64 form, then delete the image file only if no other note still references it.
  - If you're ever asked to split up a big export file: one file per topic, keep images inline as base64 inside the topic file they belong to, and write a `README.md` index describing what landed where (see `ai/graph/README.md` and `code/python/fastapi/README.md` for the exact tone/format to match).
- Files named `concept.md`, `overview.md`, or `cmd.md` inside a single-topic folder (e.g. `claude-code/hooks/concept.md`) are the note itself — the folder exists to keep future related files on that topic nearby.

## Content conventions

- Language. Body text in 繁體中文 even though transcripts come out simplified — convert. Keep technical terms in English (VCP, pivot, RS Rating, tickers); gloss an uncommon one on first use: 「VCP（Volatility Contraction Pattern，波動收縮形態）」.

- No self-test section. Do not append quizzes or review questions. Exception: if the speaker sets homework, record it as 「講者給的練習」 — that is content, not your invention.

- Concise, but every detail survives. The goal is 去蕪存菁, not summarising. Cut filler, repetition and false starts; keep every number, threshold, step, exception, causal link and judgement criterion. The test: could a reader who never saw the video reconstruct every actual decision rule the speaker gave? Never generalise a specific away — "市值要 3 億美元以上" must not become "市值要夠大".

- Prefer diagrams and tables over prose. Whenever the content is a process, a filtering/narrowing funnel, a classification, a comparison, or a cause-effect chain, reach for mermaid or a markdown table first. Funnels with real numbers are especially worth a flowchart. Wrap CJK node labels in double quotes — A["第一階段<br>做底"] — or mermaid fails to parse.

- Diagrams show the note's own concrete example, not abstract boxes. A node labelled `Query` → `Retriever` → `Document` teaches nothing; `Query：ACME operating margins` → `BM25 2.21（同分）` does. See `ai/rag/concept/advanced/rag_techniques/self_notes/contextual-retrieval/01-concept.md` for the reference style.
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
- **Section cross-references must stay correct** (`[2_lifecycle.md](2_lifecycle.md) §3`). After renumbering a file, grep sibling notes for `§` references to it.

## Working style expected in this repo

- When asked to audit or explain notes rather than edit them, stay read-only and cite claims as `file.md:line`. Don't soften gaps to be encouraging, and don't claim something is covered if you can't point to where.
- Prefer extending the existing structure (add a file + index entry in the right topic folder) over introducing a new top-level convention.
- Don't "fix" casual git commit messages or repo quirks (e.g. date-only commit messages) — this is a personal repo, not a team project with commit-message standards.
