# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

This is Jason's personal technical knowledge base — a tree of Markdown notes, not a software project. There is no code to build, lint, or test, and no package manifest at the root. Work here means reading, writing, reorganizing, or auditing notes, not running an application.

Topics covered: LLM/AI engineering (LangGraph, RAG), Claude Code internals, Python (FastAPI, Pydantic, SQLAlchemy, Alembic, core syntax), databases (PostgreSQL), and Docker deployment.

## Repository organization

Top-level folders are subject areas: `ai/`, `claude-code/`, `code/python/`, `database/`, `deploy/docker/`, `investment/`. Within each, the convention is:

- **A `README.md` per topic folder acts as an index**, linking to every file below it with a one-line description of what it covers (e.g. `claude-code/README.md`, `ai/graph/README.md`, `code/python/fastapi/README.md`). When adding a new note file, add a corresponding line to its folder's `README.md` index — don't leave new files undiscoverable.
- **Subtopics get their own folder**, not just a longer filename (e.g. `code/python/fastapi/dependency-injection/`, `ai/graph/state-management/`). A folder typically holds several narrowly-scoped `.md` files rather than one long one.
- **Images live in a sibling `images/` folder** (`image1.png`, `image2.png`, ...) referenced by relative path from the notes, not inlined as base64. Many of these note sets started life as a single large exported document (Notion/OneNote-style export) that was split into per-topic files during import — the images were pulled out of inline base64 into real files at that time. If you're ever asked to split up a big export file, follow this same pattern: one file per topic, images extracted to `images/`, and a `README.md` index written to describe what landed where (see `ai/graph/README.md` and `code/python/fastapi/README.md` for the exact tone/format to match).
- Files named `concept.md`, `overview.md`, or `cmd.md` inside a single-topic folder (e.g. `claude-code/hooks/concept.md`) are the note itself — the folder exists mainly to keep an `images/` subfolder or future related files nearby.

## Content conventions

- Language. Body text in 繁體中文 even though transcripts come out simplified — convert. Keep technical terms in English (VCP, pivot, RS Rating, tickers); gloss an uncommon one on first use: 「VCP（Volatility Contraction Pattern，波動收縮形態）」.

- No self-test section. Do not append quizzes or review questions. Exception: if the speaker sets homework, record it as 「講者給的練習」 — that is content, not your invention.

- Concise, but every detail survives. The goal is 去蕪存菁, not summarising. Cut filler, repetition and false starts; keep every number, threshold, step, exception, causal link and judgement criterion. The test: could a reader who never saw the video reconstruct every actual decision rule the speaker gave? Never generalise a specific away — "市值要 3 億美元以上" must not become "市值要夠大".

- Prefer diagrams and tables over prose. Whenever the content is a process, a filtering/narrowing funnel, a classification, a comparison, or a cause-effect chain, reach for mermaid or a markdown table first. Funnels with real numbers are especially worth a flowchart. Wrap CJK node labels in double quotes — A["第一階段<br>做底"] — or mermaid fails to parse.

## Working style expected in this repo

- When asked to audit or explain notes rather than edit them, stay read-only and cite claims as `file.md:line`. Don't soften gaps to be encouraging, and don't claim something is covered if you can't point to where.
- Prefer extending the existing structure (add a file + index entry in the right topic folder) over introducing a new top-level convention.
- Don't "fix" casual git commit messages or repo quirks (e.g. date-only commit messages) — this is a personal repo, not a team project with commit-message standards.
