# Claude Code Notes — Index

> Split from a single `claude-concept.md` export into per-topic files.
>
> The source file contained two large blocks of content that were duplicated verbatim (byte-for-byte identical, ~150+ lines each) — the second copy of the prompt-engineering block and the second copy of the tools block were dropped as exact duplicates. It also had a few sections where the original heading was lost in export (the paragraph runs straight into the body); a short title was added to those files (`permissions.md`, `plugins.md`, `claude-md-as-system-prompt.md`, `skills.md`) so they stand on their own — no other content was altered.

## Concepts

Each topic below is its own folder (`<topic>/concept.md`) so new notes on that topic have somewhere to land.

- [permissions/](permissions/concept.md) — Permission evaluation logic (deny > ask > allow), the three permission modes (Default, Auto-Accept Edits, Plan Mode), config syntax, and the 5-level precedence tree
- [hooks/](hooks/concept.md) — Hook mechanism, exit codes, all lifecycle events (SessionStart/End, PreToolUse/PostToolUse, Stop/SubagentStop, PreCompact/PostCompact, etc.), and practical examples
- [slash-cmd/](slash-cmd/concept.md) — Slash command basics *(placeholder — not yet documented)*
- [tools/](tools/concept.md) — Full built-in tool inventory: file ops, Bash/Glob/Grep, web tools, task management, MCP & permissions
- [skills/](skills/concept.md) — What a Skill is and how it's structured
- [plugins/](plugins/concept.md) — What a plugin bundles (skills, subagents, slash commands, hooks, output styles, MCP servers) and install scopes
- [claude-md-as-system-prompt/](claude-md-as-system-prompt/concept.md) — How `CLAUDE.md` + hooks + settings substitute for a single system prompt
- [session-and-context-storage/](session-and-context-storage/concept.md) — Where chat history and context window data live, what happens on `/resume`, and how to minimize context loss on restart

## Workflows

- [workflows/long-session-best-practices.md](workflows/long-session-best-practices.md) — Branch isolation, checkpoint commits, PreCompact auto-backup hook, and using TodoWrite as short-term memory
- [workflows/prompt-engineering-fundamentals.md](workflows/prompt-engineering-fundamentals.md) — Build Cycle, structure of a good prompt, defining scope, file references, constraints, and expected output format
- [workflows/plan-mode-prompting.md](workflows/plan-mode-prompting.md) — Why Plan Mode matters, plus a full worked example prompt
- [workflows/study-plan.md](workflows/study-plan.md) — 7-module Claude Code mastery curriculum, foundation through advanced multi-agent workflows
