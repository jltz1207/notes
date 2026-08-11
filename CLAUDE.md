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

- Most content is English. The exceptions are `claude-code/claude-md/` (numbered `00-…` through `08-…`), which is written in Traditional Chinese with technical terms (file names, config keys, command names, code identifiers) deliberately kept in English so they match official docs and error messages verbatim — see the "一則體例說明" section at the bottom of `claude-code/claude-md/README.md` before writing in that folder — and `prompt-library/`, whose prompt-chain templates follow the same Chinese-with-English-terms register (see `prompt-library/review-finish-notes/CLAUDE.md`).
- `prompt-library/` is not notes content — it holds reusable prompt chains (multi-step prompt templates) that get run *against* this vault, e.g. `prompt-library/review-finish-notes/` for gap-analysis → design → generation. Don't treat files there as notes to index in a topic `README.md`.
- Notes about fast-moving products (chiefly `claude-code/`) sometimes carry a `查證日期` (verified-on date) near the top. Treat unstamped or old claims about tool schemas, config syntax, or CLI behavior as unverified — check current docs or run the feature (e.g. `/hooks`) before relying on them, and prefer updating the note over silently trusting it. `claude-code/claude-code-progress.md` documents a real instance of this catching fabricated hook config syntax; skim it for the kind of error to watch for.
- `ai/rag/advanced/rag_techniques/NirDiamant_RAG_techniques/` is a vendored copy of an external GitHub repo (it has its own `README.md`, `LICENSE`, and `CLAUDE.md`). Treat it as reference material to read, not a place to add personal notes — new notes about it belong in the sibling `ai/rag/advanced/rag_techniques/self_notes/` folder instead.

## Working style expected in this repo

- When asked to audit or explain notes rather than edit them, stay read-only and cite claims as `file.md:line`. Don't soften gaps to be encouraging, and don't claim something is covered if you can't point to where.
- Prefer extending the existing structure (add a file + index entry in the right topic folder) over introducing a new top-level convention.
- Don't "fix" casual git commit messages or repo quirks (e.g. date-only commit messages) — this is a personal repo, not a team project with commit-message standards.
