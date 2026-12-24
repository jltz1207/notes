---
title: Claude Code — Slash commands quick reference
aliases: [slash commands, slash-cmd]
tags: [claude-code, slash-command, cheatsheet]
created: 2026-08-04
related:
  - "[[1_plugin-essentials]]"
  - "[[6_marketplace-and-lifecycle]]"
  - "[[1_skill-md-frontmatter]]"
---

# Claude Code — Slash commands quick reference

> [!summary] TL;DR
> - Context: `/compact` to free room on the same task, `/clear` to switch tasks, `/cd` to change project without losing the prompt cache.
> - Delegation: `/plan` before big changes, `/branch` / `/fork` to try another direction, `/subtask` for summarized side exploration, `/batch` for codebase-wide migrations in parallel worktrees.
> - Background: `/loop` polls on an interval, `/background` detaches the whole session, `/autofix-pr` babysits CI in the cloud.
> - Your own skills take free text through `$ARGUMENTS`, positional `$N`, or named `arguments:` frontmatter.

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

| Syntax | What it does | When to reach for it | Example |
|---|---|---|---|
| `/compact [instructions]` | Frees context by summarizing the conversation; optional focus instructions steer what survives | Same task, context filling up — you need room but not a reset | `/compact keep the reranker latency numbers and the ChromaDB filter bug we found` |
| `/clear [name]` | Starts a fresh conversation with empty context; a name labels the old one in the `/resume` picker | Switching to an unrelated task, so old context doesn't bleed in | `/clear hybrid-search spike` |
| `/rename [name]` | Renames the session and shows it on the prompt bar; without a name, generates one from history | Running several terminals and losing track of which is which | `/rename adaptive-chunking-cjk-fix` |
| `/export [filename]` | Exports the conversation as plain text; with a filename, writes directly instead of opening a dialog | Archiving a debugging session for your notes or a teammate.<br> The /export slash command relies on interactive local terminal features or desktop-bound export hooks. | `/export ~/notes/rag-eval-session.txt` |
| `/add-dir <path>` | Grants file access to an extra directory for this session; `.claude/` config isn't discovered there, but its skills are | Backend session that needs to read the frontend repo | `/add-dir ../asistai-frontend` |
| `/cd <path>` | Moves the session to a new working directory, preserving the prompt cache by appending the new `CLAUDE.md` rather than rebuilding the system prompt | Changing project without losing the conversation | `/cd ~/projects/asistai/backend` |

---
## Direction and delegation

| Syntax | What it does | When to reach for it | Example |
|---|---|---|---|
| `/plan [description]` | Enters read-only plan mode; a description starts on that task immediately | Before any change large enough that a wrong approach compounds | `/plan add BM25 hybrid retrieval alongside the existing Chroma vector search` |
| `/goal [condition]` | Claude keeps working across turns until the condition is met | Multi-turn work with a crisp definition of done | `/goal pytest tests/retrieval passes and ruff reports no errors` |
| `/btw [question]` | Answers a side question without adding to the conversation | Quick lookup mid-task that shouldn't pollute working context | `/btw does asyncpg pool sizing interact with Celery prefork workers?` |
| `/branch [name]` | Branches the conversation here and switches you into it; the original stays reachable via `/resume` | Trying a different direction yourself, reversibly | `/branch try-pgvector-instead` |
| `/fork [prompt]` | Copies the conversation into an independent background session while you keep working here | Two directions worth pursuing at once | `/fork write the Alembic migration for the document_chunk table changes` |
| `/background [prompt]` | Detaches the whole session to run as a background agent and frees the terminal; monitor with `claude agents` | Long task you want to walk away from | `/background finish the ingestion pipeline tests, then stop` |
| `/subtask` | Hands a side task to a subagent that reports back into this conversation | Exploration you want summarized, not dumped into context | `/subtask find every call site of get_vectorstore()` |
| `/batch <instruction>` | Decomposes a large change into 5–30 independent units, then spawns one background subagent per unit in its own git worktree; each implements, tests, and opens a PR | Codebase-wide migrations and mechanical pattern application | `/batch migrate all sync SQLAlchemy queries in app/ to async` |

---
## Loops and background work

| Syntax | What it does | When to reach for it | Example |
|---|---|---|---|
| `/loop [interval] [prompt]` | Runs a prompt repeatedly while the session stays open; omit the interval and Claude self-paces | Polling something external, or a check you want after every edit | `/loop 10m check if the nightly ingestion job finished and summarize failures` |
| `/autofix-pr [prompt]` | Spawns a cloud session watching the current branch's PR, pushing fixes when CI fails or reviewers comment; a prompt narrows its remit | You've opened the PR and don't want to babysit CI | `/autofix-pr only fix lint and type errors, don't touch test assertions` |

---
## Investigation and generation

| Syntax | What it does | When to reach for it | Example |
|---|---|---|---|
| `/debug [description]` | Turns on debug logging for the session and troubleshoots by reading the log; a description focuses the analysis | Runtime behavior you can't reproduce by reading code | `/debug uvicorn hangs on shutdown under --reload on Windows` |
| `/deep-research <question>` | Fans out web searches, cross-checks sources, synthesizes a cited report in the background | Landscape questions where one search won't do | `/deep-research current tradeoffs between ColBERT-style late interaction and cross-encoder reranking` |
| `/dataviz [request]` | Chart and dashboard design guidance, with colorblind-safety and contrast validation | Turning eval numbers into something readable | `/dataviz chart recall@k across three chunking strategies` |
| `/design-sync [hint]` | Converts your repo's React design system and uploads it to Claude Design; the hint names it | Once per design system, then again when it changes | `/design-sync AsistAi DS` |

---
## Review

| Syntax | What it does | When to reach for it | Example |
|---|---|---|---|
| `/code-review` | Reviews the current diff for correctness bugs and cleanups | Default pre-commit pass | `/code-review` |
| `/code-review [level] [--fix]` | Deeper effort level; `--fix` applies findings to the working tree | Diff you want cleaned, not just annotated | `/code-review high --fix` |
| `/code-review [target]` | Scopes the review to a path | Large diff where only part matters | `/code-review app/retrieval/` |
| `/code-review [level] <pr#> [--comment]` | Multi-agent review of a PR; `--comment` posts findings as inline GitHub comments | Reviewing someone else's PR properly | `/code-review high 412 --comment` |
| `/code-review ultra` | Deep multi-agent review in the cloud | Before shipping something you can't easily roll back | `/code-review ultra` |

---
## Reporting

| Syntax | What it does | When to reach for it | Example |
|---|---|---|---|
| `/bug [report]` | Reports a bug; you choose how much session history to include and confirm on a consent screen | Reproducible misbehavior worth Anthropic seeing | `/bug the /context grid double-counts skill descriptions after compaction` |
| `/feedback [report]` | Sends product feedback through the same dialog and consent step | Feature gaps rather than defects | `/feedback I want /compact to accept a token budget, not just focus instructions` |

---
## Semi-structured (constrained values, not free prose)

| Syntax | What it does | When to reach for it | Example |
|---|---|---|---|
| `/config [key=value]` | Sets a setting directly without opening the Settings UI; `/config --help` lists every key | Flipping one known setting fast | `/config thinking=false` |
| `/model [model]` | Switches model and saves it as your default; `s` in the picker switches for this session only | Matching model to task cost and difficulty | `/model opus` |
| `/advisor [model]` | Consults a second model for guidance at key moments; accepts `opus`, `sonnet`, or a full model ID | Hard architectural calls where a second opinion helps | `/advisor opus` |
| `/mcp reconnect <server>` | Reconnects one disconnected MCP server without opening the dialog | A server dropped mid-session | `/mcp reconnect postgres` |
| `/plugin <subcommand>` | Acts on plugins directly: `list`, `install`, `enable`, `disable` | Installing from a marketplace | `/plugin install skill-creator@claude-plugins-official` |
| `/copy [N]` | Copies the Nth-latest response; with code blocks, opens a picker (`w` writes to a file) | Grabbing one snippet, especially over SSH | `/copy 2` |

---
## Your own skills

Every custom skill takes free text through `$ARGUMENTS`.

| Field | Effect | When to reach for it | Example |
|---|---|---|---|
| `$ARGUMENTS` | Expands to everything typed after the command name; if absent from the body, args are appended as `ARGUMENTS: <value>` | Single free-text input | `/fix-issue 412` → "Fix GitHub issue 412..." |
| `$ARGUMENTS[N]` / `$N` | Positional access, 0-based | Fixed-arity commands | `/migrate-component SearchBar React Vue` → `$0`, `$1`, `$2` |
| `arguments:` frontmatter + `$name` | Names map to positions in order, so placeholders read as prose | Readable skill bodies | `arguments: [component, from, to]` → `$component`, `$from`, `$to` |
| `argument-hint:` | Hint shown during autocomplete | Any skill you'll forget the signature of | `argument-hint: [issue-number]` |

Multi-word values need quoting, since indexed args use shell-style parsing: `/my-skill "hybrid search" retrieval`.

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

`/help`, `/context [all]`, `/diff`, `/init`, `/memory`, `/permissions`, `/hooks`, `/skills`, `/doctor`, `/usage`, `/tasks`, `/status`, `/insights`, `/recap`, `/rewind`, `/resume`, `/teleport`, `/remote-control`, `/simplify`, `/security-review`, `/review`, `/verify`, `/run`, `/focus`, `/vim`, `/exit` — plus the fixed-enum ones (`/effort low|medium|high|xhigh|max|ultracode|auto`, `/color red|blue|…|default`, `/fast on|off`).