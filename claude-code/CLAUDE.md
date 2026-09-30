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

- `README.md` — top-level index of every note, grouped by folder. Add a line there for every new file.
- Numbered topic folders, read roughly in order: `0_summary/` (cross-topic quick refs, incl.
  `slash-cmd.md`), `1_basic-term-explanation/`, `2_context-and-cost/` (prompt cache, compaction,
  and the `claude-md/` series), `3_hooks/`, `4_skills/`, `5_plugins/`, `6_session-branching/`,
  `7_worktree-with-claude/` (has its own `README.md`), `8_plan-mode/`.
- Un-numbered folders: `permissions/`, `subagents/`, `mcp/`, `tools/`, `decisions/`, `pitfalls/`,
  `session-and-context-storage/`, `workflows/`. Files inside use an `N_` prefix for reading order.
- `2_context-and-cost/claude-md/` — numbered series (`01-loading-mode.md` through
  `08-debugging-playbook.md`). Each file ends with a **Verify** section: a hands-on exercise (often
  built on a shared `/tmp/walk-lab` directory tree from `01`) meant to be actually run. When adding
  to this series, keep that read-then-verify pattern.
- Two frontmatter schemas coexist: the P0–P2 generated notes (`subagents/`, `mcp/`, `decisions/`,
  `pitfalls/`, parts of `3_hooks/`) use `type` / `status` / `prerequisites` / `last_reviewed`;
  `6_`–`8_` use `title` / `aliases` / `tags` / `created` / `related`. Older notes have none.
- `progress.md` (P0–P2 generation status), `plan.md` (current gap list), `gap-analysis.md`
  (historical snapshot with pre-renumbering paths — don't update its paths).
- `videoplayback.md`, `parallel-claude-code.md` — notes from a video / audio source.

## Working in this repo

- Treat the notes as a draft, not ground truth. A prior self-audit found concrete fabrications in the old `hooks/concept.md` — an invented
  flat `if`/`match` hook schema and an invented `$CLAUDE_TOOL_FILE_PATH` env var, versus the real
  nested `matcher`/`hooks` schema and JSON-on-stdin (`tool_input.file_path`) mechanism. That file has
  since been corrected and renamed to `3_hooks/0_basic.md`, but new notes keep getting added (see
  `progress.md`) — when asked to verify or extend a note, check claims against current product
  behavior (e.g. `/hooks`, `/context`) rather than assuming the existing text is correct.
- Cite `file:line` when discussing or correcting claims in the notes, and prefer quoting the exact
  line over paraphrasing, since these files are graded on precision.
- Don't silently "fix" cross-file inconsistencies (like the stale `README.md` status line) as a
  drive-by; either fix them because you were asked to touch that file, or flag them.
