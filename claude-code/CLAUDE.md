# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

Personal study notes on **Claude Code itself** (the CLI tool) — not a software project. There is no
build, lint, or test tooling; every file is Markdown. The notes are sourced from the official docs
(https://code.claude.com/docs) plus the author's own hands-on verification, and are being actively
rewritten/expanded across sessions.

Prose is a mix of English and Traditional Chinese depending on the file (some files are fully
Chinese, some fully English). Regardless of prose language, technical terms — file names
(`CLAUDE.md`), config keys (`permissions.deny`, `matcher`), hook/event names (`PreToolUse`), tool
names, slash commands — are always kept in their original English form, never translated. Match
whatever language the file you're editing already uses; don't switch it wholesale.

## Structure

- `README.md` — top-level index. The old dead links (`slash-cmd/concept.md`,
  `claude-md-as-system-prompt/concept.md`) and the missing `claude-md/` listing were fixed
  2026-08-06. **Still stale**: it doesn't yet index `gap-analysis.md`, `progress.md`, or the
  `hooks/`, `subagents/`, `skills/`, `mcp/`, `plugins/`, `decisions/`, `pitfalls/`,
  `context-and-cost/`, `permissions/` notes generated since (see `progress.md` for the full list).
- `<topic>/concept.md` (`hooks/`, `permissions/`, `plugins/`, `skills/`, `tools/`,
  `session-and-context-storage/`) — one concept per folder, each a
  single `concept.md`. Several of these are truncated/incomplete stubs, not finished notes.
  (`hooks/` has since outgrown this pattern — see below.)
- `claude-md/` — a more developed, numbered series (`00-basic.md` through `08-debugging-playbook.md`)
  that supersedes the old, now-deleted `claude-md-as-system-prompt/` stub. Its reading order is
  listed in the top-level `README.md` — there is no `claude-md/README.md` file. Each numbered file
  ends with a **Verify** section: a hands-on exercise (often built on a shared `/tmp/walk-lab`
  directory tree from `01`) meant to be actually run, not just read. When adding to this series,
  keep that read-then-verify pattern rather than writing prose-only notes.
- `slash-cmd/cmd.md` — reference table of built-in slash commands by category.
- `workflows/` — practical guides (prompt engineering fundamentals, plan-mode prompting, long-session
  best practices, a multi-module study plan), distinct from the `<topic>/concept.md` mechanics notes.
- `claude-code-progress.md` — a saved transcript/log of a past session, not a doc to maintain by hand.

## Working in this repo

- Treat the notes as a draft, not ground truth. A prior self-audit (captured in
  `claude-code-progress.md`) found concrete fabrications in the old `hooks/concept.md` — an invented
  flat `if`/`match` hook schema and an invented `$CLAUDE_TOOL_FILE_PATH` env var, versus the real
  nested `matcher`/`hooks` schema and JSON-on-stdin (`tool_input.file_path`) mechanism. That file has
  since been corrected and renamed to `hooks/basic.md`, but new notes keep getting added (see
  `progress.md`) — when asked to verify or extend a note, check claims against current product
  behavior (e.g. `/hooks`, `/context`) rather than assuming the existing text is correct.
- Cite `file:line` when discussing or correcting claims in the notes, and prefer quoting the exact
  line over paraphrasing, since these files are graded on precision.
- Don't silently "fix" cross-file inconsistencies (like the stale `README.md` status line) as a
  drive-by; either fix them because you were asked to touch that file, or flag them.
