# Claude Code Notes — Index

> Split from a single `claude-concept.md` export into per-topic files.
>
> The source file contained two large blocks of content that were duplicated verbatim (byte-for-byte identical, ~150+ lines each) — the second copy of the prompt-engineering block and the second copy of the tools block were dropped as exact duplicates. It also had a few sections where the original heading was lost in export (the paragraph runs straight into the body); a short title was added to those files (`permissions.md`, `plugins.md`, `claude-md-as-system-prompt.md`, `skills.md`) so they stand on their own — no other content was altered.

## Concepts

Each topic below is its own folder (`<topic>/concept.md`) so new notes on that topic have somewhere to land.

- [permissions/](permissions/0_concept.md) — Permission evaluation logic (deny > ask > allow), the three permission modes (Default, Auto-Accept Edits, Plan Mode), config syntax, and the 5-level precedence tree
- [hooks/](hooks/0_basic.md) — Hook mechanism, exit codes, all lifecycle events (SessionStart/End, PreToolUse/PostToolUse, Stop/SubagentStop, PreCompact/PostCompact, etc.), and practical examples
- [slash-cmd/](slash-cmd/cmd.md) — Slash command reference table by category (context/session, delegation, loops, review, reporting, your own skills)
- [tools/](tools/0_concept.md) — Full built-in tool inventory: file ops, Bash/Glob/Grep, web tools, task management, MCP & permissions
- [skills/](skills/0_concept.md) — What a Skill is and how it's structured
- [plugins/](plugins/0_concept.md) — What a plugin bundles (skills, subagents, slash commands, hooks, output styles, MCP servers) and install scopes
- [session-and-context-storage/](session-and-context-storage/concept.md) — Where chat history and context window data live, what happens on `/resume`, and how to minimize context loss on restart

> **Fixed 2026-08-06**: this list previously linked `slash-cmd/concept.md` (never existed; the real file is `slash-cmd/cmd.md`, already the most complete file in the repo, not a placeholder) and `claude-md-as-system-prompt/concept.md` (that folder was removed at some point — its content was superseded by the `claude-md/` series below, which this index never linked either). Both are corrected now.

## claude-md/ — CLAUDE.md deep-dive series

A more developed, numbered series that supersedes the old `claude-md-as-system-prompt/` stub above. Read in order; each file ends with a hands-on Verify exercise built on a shared `/tmp/walk-lab` directory tree.

- [claude-md/00-basic.md](claude-md/00-basic.md) — The three separate diagnostic questions (what loads / when / is it obeyed), the two memory systems, the mechanism ladder
- [claude-md/01-loading-mode.md](claude-md/01-loading-mode.md) — Eager vs. lazy loading, walk-up resolution, ordering, soft weighting
- [claude-md/02-scopes-and-locations.md](claude-md/02-scopes-and-locations.md) — The four scopes, `/init`, the worktree trap, excluding unwanted files
- [claude-md/03-imports.md](claude-md/03-imports.md) — `@path` import syntax, why imports don't shrink context, `AGENTS.md` bridging
- [claude-md/04-rules.md](claude-md/04-rules.md) — `.claude/rules/`, path-scoped rules, glob syntax traps, rules vs. skills vs. CLAUDE.md
- [claude-md/04b-rules-symlink.md](claude-md/04b-rules-symlink.md) — Sharing rules across projects via symlink
- [claude-md/05-auto-memory.md](claude-md/05-auto-memory.md) — Auto memory: storage, the 200-line rule, subagent isolation
- [claude-md/06-when-to-load.md](claude-md/06-when-to-load.md) — Launch / on-demand / never-loads timing table
- [claude-md/06b-compaction.md](claude-md/06b-compaction.md) — What survives `/compact` and what doesn't
- [claude-md/07-enforcement.md](claude-md/07-enforcement.md) — Guidance vs. enforcement, the four-mechanism cost table
- [claude-md/08-debugging-playbook.md](claude-md/08-debugging-playbook.md) — Ordered debugging checklist, symptom → cause table
- [claude-md/summary/summary.md](claude-md/summary/summary.md) — Two-layer precedence quick reference

## 6_session-branching/ — /branch, /fork and switching sessions

- [6_session-branching/0_branch-vs-fork.md](6_session-branching/0_branch-vs-fork.md) — `/branch` vs `/fork` vs `/subtask` vs `--fork-session` comparison, `/fork` version history, forked subagent details, naming and `/rewind` pitfalls
- [6_session-branching/1_fork-in-practice.md](6_session-branching/1_fork-in-practice.md) — Case study: parallel transcription forks in `video-to-notes`, directive template, CPU contention, troubleshooting
- [6_session-branching/1a_isolation-guards.md](6_session-branching/1a_isolation-guards.md) — Background-session isolation guard, official exceptions, `worktree.bgIsolation` and its risks
- [6_session-branching/2_session-switch.md](6_session-branching/2_session-switch.md) — Agent view peek panel / attach keys, `/resume`, `claude agents`, common mis-operations

## 7_worktree-with-claude/ — `claude --worktree`

- [7_worktree-with-claude/1_concept.md](7_worktree-with-claude/1_concept.md) — What `-w` creates, `worktree.baseRef` fresh vs head, the four isolation checks, what's shared with the main checkout
- [7_worktree-with-claude/2_lifecycle.md](7_worktree-with-claude/2_lifecycle.md) — Exit cleanup decision, `-p` leftovers and manual cleanup, resume, name reuse/reset, sweep
- [7_worktree-with-claude/3_practical-usage.md](7_worktree-with-claude/3_practical-usage.md) — One-time setup, parallel sessions, PR review, `--tmux`, subagent `isolation: worktree`, merging back
- [7_worktree-with-claude/4_pitfalls.md](7_worktree-with-claude/4_pitfalls.md) — Symptom → cause table: missing commits, untracked `CLAUDE.md`, LFS, `Refusing to use`, blocked Bash
## 8_plan-mode/ — Plan mode

- [8_plan-mode/0_concept.md](8_plan-mode/0_concept.md) — Where `plan` sits among permission modes, entering/leaving (`Shift+Tab` cycle, `/plan`, `--permission-mode plan`), the approval options, `Ctrl+G`, when to use it
- [8_plan-mode/1_bash-and-enforcement.md](8_plan-mode/1_bash-and-enforcement.md) — How shell commands are handled during planning (classifier vs prompt vs bypass), where plan mode's blocks are and aren't enforced, protected/critical paths
- [8_plan-mode/2_settings-and-model.md](8_plan-mode/2_settings-and-model.md) — `defaultMode`, `plansDirectory`, `showClearContextOnPlanAccept`, `useAutoModeDuringPlan`, per-interface defaults, the `opusplan` alias, removed `/ultraplan`

## Workflows

- [workflows/0_long-session-best-practices.md](workflows/0_long-session-best-practices.md) — Branch isolation, checkpoint commits, PreCompact auto-backup hook, and using TodoWrite as short-term memory
- [workflows/1_prompt-engineering-fundamentals.md](workflows/1_prompt-engineering-fundamentals.md) — Build Cycle, structure of a good prompt, defining scope, file references, constraints, and expected output format
- [workflows/2_plan-mode-prompting.md](workflows/2_plan-mode-prompting.md) — Why Plan Mode matters, plus a full worked example prompt
- [workflows/3_study-plan.md](workflows/3_study-plan.md) — 7-module Claude Code mastery curriculum, foundation through advanced multi-agent workflows

> **Not yet indexed**: the `hooks/`, `subagents/`, `skills/`, `mcp/`, `plugins/`, `decisions/`, `pitfalls/`, and `context-and-cost/` notes generated from `note-design-spec.md` (see `progress.md` for the full list) aren't listed here yet — out of scope for this pass, flagged for a follow-up index update.
