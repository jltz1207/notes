# Claude Code Notes — Index

> Originally split from a single `claude-concept.md` export, since reorganized into numbered topic folders (`0_`–`8_`) plus a few un-numbered folders. Status of each batch lives in [progress.md](progress.md) (P0–P2 generated notes) and [plan.md](plan.md) (current gap list).

---
## 0_summary/ — Cross-topic quick references

- [0_summary/loading-method-compare.md](0_summary/loading-method-compare.md) — When and how CLAUDE.md, rules, skills, subagents, plugins, MCP and hooks get loaded, side by side
- [0_summary/slash-cmd.md](0_summary/slash-cmd.md) — Slash command reference table by category (context/session, delegation, loops, review, reporting, your own skills)

---
## 1_basic/ — Basic terms, tools and workflows

- [1_basic/basic-term-explanation.md](1_basic/basic-term-explanation.md) — Basic terms: harness, stdin, and similar vocabulary used across the notes
- [1_basic/session-and-context-storage.md](1_basic/session-and-context-storage.md) — Where chat history lives, what happens on `/resume`, minimizing context loss on restart

---
### tools/

- [1_basic/tools/00-concept.md](1_basic/tools/00-concept.md) — Built-in tools grouped by capability
- [1_basic/tools/01-all-tools.md](1_basic/tools/01-all-tools.md) — Every built-in tool explained one by one
- [1_basic/tools/02-ToolName-format.md](1_basic/tools/02-ToolName-format.md) — The `ToolName(specifier)` format across permissions, hooks, skills and agents

---
### workflows/

- [1_basic/workflows/00-long-session-best-practices.md](1_basic/workflows/00-long-session-best-practices.md) — Branch isolation, checkpoint commits, PreCompact backup hook, TodoWrite as short-term memory
- [1_basic/workflows/01-prompt-engineering-fundamentals.md](1_basic/workflows/01-prompt-engineering-fundamentals.md) — Build Cycle, prompt structure, scope, file references, constraints, output format
- [1_basic/workflows/02-plan-mode-prompting.md](1_basic/workflows/02-plan-mode-prompting.md) — Why Plan Mode matters, plus a full worked example prompt
- `workflows/3_study-plan.md` — 7-module Claude Code mastery curriculum (⚠️ file no longer exists in this folder)

---
## 2_context-and-cost/ — Context window, cache and CLAUDE.md

- [2_context-and-cost/00-prompt-cache-invalidation.md](2_context-and-cost/00-prompt-cache-invalidation.md) — What invalidates the prompt cache (draft, mostly inference)
- [2_context-and-cost/01-compaction-threshold.md](2_context-and-cost/01-compaction-threshold.md) — Compaction trigger threshold and what survives compaction

---
### claude-md/ — CLAUDE.md deep-dive series

Read in order; each file ends with a hands-on Verify exercise built on a shared `/tmp/walk-lab` directory tree.

- [01-loading-mode.md](2_context-and-cost/claude-md/01-loading-mode.md) — Eager vs. lazy loading, walk-up resolution, ordering, soft weighting
- [02-scopes-and-locations.md](2_context-and-cost/claude-md/02-scopes-and-locations.md) — The four scopes, `/init`, the worktree trap, excluding unwanted files
- [03-imports.md](2_context-and-cost/claude-md/03-imports.md) — `@path` import syntax, why imports don't shrink context, `AGENTS.md` bridging
- [04-rules.md](2_context-and-cost/claude-md/04-rules.md) — `.claude/rules/`, path-scoped rules, glob syntax traps, rules vs. skills vs. CLAUDE.md
- [04b-rules-symlink.md](2_context-and-cost/claude-md/04b-rules-symlink.md) — Sharing rules across projects via symlink
- [05-auto-memory.md](2_context-and-cost/claude-md/05-auto-memory.md) — Auto memory: storage, the 200-line rule, subagent isolation
- [06-when-to-load.md](2_context-and-cost/claude-md/06-when-to-load.md) — Launch / on-demand / never-loads timing table
- [06b-compaction.md](2_context-and-cost/claude-md/06b-compaction.md) — What survives `/compact` and what doesn't
- [07-enforcement.md](2_context-and-cost/claude-md/07-enforcement.md) — Guidance vs. enforcement, the four-mechanism cost table
- [08-debugging-playbook.md](2_context-and-cost/claude-md/08-debugging-playbook.md) — Ordered debugging checklist, symptom → cause table

---
## 3_hooks/ — Hooks

- [3_hooks/00-basic.md](3_hooks/00-basic.md) — Hook mechanism, where hooks are written, exit codes, lifecycle events, examples
- [3_hooks/01-hook-config-schema.md](3_hooks/01-hook-config-schema.md) — The nested `matcher` / `hooks` config structure in `settings.json`
- [3_hooks/02-exit-code-vs-json-decision-channel.md](3_hooks/02-exit-code-vs-json-decision-channel.md) — Exit code vs. JSON stdout as the two decision channels (P0 draft; partly superseded by `4_`)
- [3_hooks/03a-session-start-reload-skills.md](3_hooks/03a-session-start-reload-skills.md) — `SessionStart` has no blocking control; `reloadSkills` and other special output fields
- [3_hooks/03b-session-start-columns.md](3_hooks/03b-session-start-columns.md) — `SessionStart` input fields and output shape
- [3_hooks/04-event-decision-matrix.md](3_hooks/04-event-decision-matrix.md) — Exit code × JSON semantics per event, checked against official docs
- [3_hooks/05-usecases.md](3_hooks/05-usecases.md) — Use cases: auto-format on `PostToolUse`, sensitive-file guard on `PreToolUse`, etc.
- [3_hooks/06-only-subfolder.md](3_hooks/06-only-subfolder.md) — Making a `SessionStart` hook fire only when working in one subfolder

---
## 4_skills/ — Skills

- [4_skills/00-concept.md](4_skills/00-concept.md) — What a Skill is, progressive disclosure, structure
- [4_skills/00b-loading-method.md](4_skills/00b-loading-method.md) — Which locations are scanned, and when / what gets loaded
- [4_skills/01-skill-md-frontmatter.md](4_skills/01-skill-md-frontmatter.md) — `SKILL.md` frontmatter fields
- [4_skills/02-auto-invocation.md](4_skills/02-auto-invocation.md) — How Claude decides to auto-invoke a skill
- [4_skills/03-example-with-flow.md](4_skills/03-example-with-flow.md) — A worked skill example with its folder structure and flow
- [4_skills/04-more-examples.md](4_skills/04-more-examples.md) — More use cases, including Anthropic's pre-built skills
- [4_skills/05-claude-code-asist.md](4_skills/05-claude-code-asist.md) — Checklist of what to provide when asking Claude Code to write a skill

---
## 5_plugins/ — Plugins

- [5_plugins/00-concept.md](5_plugins/00-concept.md) — What a plugin is, installation scopes, and when it takes effect
- [5_plugins/01-plugin-essentials.md](5_plugins/01-plugin-essentials.md) — The essentials: marketplace/plugin structure, settings keys, commands, `plugin.json`, context cost
- [5_plugins/02-install-step-by-step.md](5_plugins/02-install-step-by-step.md) — Step by step: installing plugins one at a time from `jason-plugins`, installing a single skill, avoiding duplicates
- [5_plugins/03-auto-update.md](5_plugins/03-auto-update.md) — Does a push auto-update installed plugins? The three conditions, the flow, and a troubleshooting checklist
- [5_plugins/04-settings-keys.md](5_plugins/04-settings-keys.md) — `settings.json` plugin keys: `extraKnownMarketplaces` (source types, `autoUpdate`), `enabledPlugins` (precedence, user vs project auto-install), other plugin-related and managed-only keys
- [5_plugins/05-context-cost.md](5_plugins/05-context-cost.md) — Always-on vs. on-invoke cost per component, why MCP is the largest, where to view it, and the "Not used recently" rules
- [5_plugins/06-marketplace-and-lifecycle.md](5_plugins/06-marketplace-and-lifecycle.md) — `marketplace.json` format, plugin source types, entry name vs. manifest name, `renames`, `details` vs. `validate`, the `/plugin` panel, and when to reload
- [5_plugins/07-plugin-manifest.md](5_plugins/07-plugin-manifest.md) — `plugin.json` fields, version strategies, `defaultEnabled` precedence, validation (and why `--strict` fails without `version`), `dependencies`
- [5_plugins/progress.md](5_plugins/progress.md) — Learning map: plugin sub-topics, where each is covered, and what is not written yet

---
## 6_session-branching/ — /branch, /fork and /subtask

- [6_session-branching/01-branch-vs-fork-vs-subtask.md](6_session-branching/01-branch-vs-fork-vs-subtask.md) — `/branch` vs `/fork` vs `/subtask` vs `--fork-session` comparison, `/fork` version history, naming and `/rewind` pitfalls
- [6_session-branching/02-isolation-guards.md](6_session-branching/02-isolation-guards.md) — Background-session isolation guard, official exceptions, `worktree.bgIsolation` and its risks
- [6_session-branching/03-agent-view.md](6_session-branching/03-agent-view.md) — Agent view basics: listing, peeking and attaching to sessions
- [6_session-branching/fork/01-fork-in-practice.md](6_session-branching/fork/01-fork-in-practice.md) — Case study: parallel transcription forks in `video-to-notes`, directive template, CPU contention, troubleshooting
- [6_session-branching/fork/02-operation.md](6_session-branching/fork/02-operation.md) — Screenshots: switching between forked sessions in agent view

---
## 7_worktree-with-claude/ — `claude --worktree`

See [7_worktree-with-claude/README.md](7_worktree-with-claude/README.md) for its own index.

- [7_worktree-with-claude/01-concept.md](7_worktree-with-claude/01-concept.md) — What `-w` creates, `worktree.baseRef` fresh vs head, the four isolation checks, what's shared with the main checkout
- [7_worktree-with-claude/02-lifecycle.md](7_worktree-with-claude/02-lifecycle.md) — Exit cleanup decision, `-p` leftovers and manual cleanup, resume, name reuse/reset, sweep
- [7_worktree-with-claude/03-practical-usage.md](7_worktree-with-claude/03-practical-usage.md) — One-time setup, parallel sessions, PR review, `--tmux`, subagent `isolation: worktree`, merging back
- [7_worktree-with-claude/04-pitfalls.md](7_worktree-with-claude/04-pitfalls.md) — Symptom → cause table: missing commits, untracked `CLAUDE.md`, LFS, `Refusing to use`, blocked Bash
- [7_worktree-with-claude/self-notes/discovery.md](7_worktree-with-claude/self-notes/discovery.md) — Self-notes: recovering a stopped worktree session; worktree vs session storage
- [7_worktree-with-claude/self-notes/merge.md](7_worktree-with-claude/self-notes/merge.md) — Self-notes: merging worktree work back to main and cleaning up
- [7_worktree-with-claude/self-notes/operation-guide.md](7_worktree-with-claude/self-notes/operation-guide.md) — Self-notes: opening, listing and force-deleting `claude -w` worktrees

---
## 8_plan-mode/ — Plan mode

- [8_plan-mode/00-concept.md](8_plan-mode/00-concept.md) — Where `plan` sits among permission modes, entering/leaving (`Shift+Tab` cycle, `/plan`, `--permission-mode plan`), the approval options, `Ctrl+G`, when to use it
- [8_plan-mode/01-bash-and-enforcement.md](8_plan-mode/01-bash-and-enforcement.md) — How shell commands are handled during planning, where plan mode's blocks are and aren't enforced, protected/critical paths
- [8_plan-mode/02-settings-and-model.md](8_plan-mode/02-settings-and-model.md) — `defaultMode`, `plansDirectory`, `showClearContextOnPlanAccept`, `useAutoModeDuringPlan`, per-interface defaults, the `opusplan` alias, removed `/ultraplan`
- [8_plan-mode/03-use-cases.md](8_plan-mode/03-use-cases.md) — Six practical uses of plan mode beyond read-only

---
## 9_background-session/ — Background sessions, agent view and /resume

Status and open items: [9_background-session/progress.md](9_background-session/progress.md). Agent view basics live in `6_session-branching/03-agent-view.md`.

- [9_background-session/00-resume-vs-agent-view.md](9_background-session/00-resume-vs-agent-view.md) — `/resume` vs `←` / `claude attach`, which sessions the list shows, finding sessions again after `stop` / `rm`
- [9_background-session/01-session-states.md](9_background-session/01-session-states.md) — State values (`done` / `blocked` / `failed`), why an idle session lands in Completed, `~/.claude/jobs/<id>/` contents
- [9_background-session/02-bg-vs-normal-session.md](9_background-session/02-bg-vs-normal-session.md) — Terminal-bound vs daemon-managed sessions, who decides to background, in-session background work vs `/tasks`
- [9_background-session/03-when-and-how.md](9_background-session/03-when-and-how.md) — When backgrounding pays off, plus the attach / detach / logs / stop / rm commands

---
## 10_environment/ — Environment

- [10_environment/concept.md](10_environment/concept.md) — Desktop Code tab environments: Local / Cloud / SSH / WSL, where to pick and create them, and how they affect Remote Control

---
## 11_remote-control/ — Remote Control

- [11_remote-control/concept.md](11_remote-control/concept.md) — Driving a local session from claude.ai/code or the phone: what runs where, the three ways to start it, `claude remote-control` server mode (`--spawn`, `--capacity`, `-c`), limits
- [11_remote-control/usecases.md](11_remote-control/usecases.md) — Seven use cases: continuing from the phone, local DB / VPN, your own MCP and hooks, an always-on home server, reattaching with `-c`, push notifications, and when not to use it
- [11_remote-control/network-and-offline.md](11_remote-control/network-and-offline.md) — How traffic flows (both sides outbound only, relayed by Anthropic, no inbound port), what passes through Anthropic, and what happens when the app is closed or the PC sleeps

---
## 12_cloud/ — Cloud sessions

- [12_cloud/concept.md](12_cloud/concept.md) — Sessions on Anthropic's cloud: vs. Remote Control, when to pick which, `--cloud` / `--environment` / `--teleport`, Continue in → Cloud (summary only)
- [12_cloud/usecases.md](12_cloud/usecases.md) — Eight use cases: overnight long tasks, repos you haven't cloned, parallel attempts, `/autofix-pr`, `ultrareview`, scheduled routines, cloud → local via `--teleport`, and when not to use cloud

---
## Un-numbered topic folders

### permissions/

- [permissions/00-concept.md](permissions/00-concept.md) — Permission evaluation (deny > ask > allow), permission modes, rule syntax, precedence tree (truncated export — incomplete)
- [permissions/01-sandbox-and-dangerous-skip.md](permissions/01-sandbox-and-dangerous-skip.md) — Sandbox vs. `--dangerously-skip-permissions`: two different risk boundaries

---
### memory/

- [memory/00-concept.md](memory/00-concept.md) — Where per-project memory lives, the path-encoding rule, why memory follows the git repo (not cwd), when `MEMORY.md` loads
- [memory/01-dotfiles-junction.md](memory/01-dotfiles-junction.md) — Worked example: junctioning `memory/` into a dotfiles repo with `setup.py`, sandbox tests for writes and safe removal

---
### claude2.0/

What video creators call "Claude 2.0": recent desktop Code-tab features. Status and open items: [claude2.0/progress.md](claude2.0/progress.md).

- [claude2.0/00-overview.md](claude2.0/00-overview.md) — What "Claude 2.0" means, feature table by source, remote control / cloud Projects / Cowork in brief
- [claude2.0/01-nested-sessions.md](claude2.0/01-nested-sessions.md) — A main session dispatching and reading other sessions, vs. subagents; sidebar pin / rename / groups
- [claude2.0/02-side-chat-and-split-view.md](claude2.0/02-side-chat-and-split-view.md) — `/btw` side chat that leaves the main context alone (stored as its own session), split view shortcuts
- [claude2.0/03-context-and-cost.md](claude2.0/03-context-and-cost.md) — Context card and `/context`, `/advisor` model escalation, `/insights`
- [claude2.0/04-slash-commands-and-mods.md](claude2.0/04-slash-commands-and-mods.md) — Output style, `/doctor` vs `claude doctor`, `/skill-doctor`, mods and their version requirements
- [claude2.0/05-artifacts.md](claude2.0/05-artifacts.md) — Artifact types per the video vs. the 7 types this account has, AI-powered artifacts, plans

---
### session/

Read in order; complements [1_basic/session-and-context-storage.md](1_basic/session-and-context-storage.md).

- [session/00-cli-vs-desktop.md](session/00-cli-vs-desktop.md) — What CLI and desktop each write for a session: shared transcript vs. per-account sidebar metadata, `entrypoint` counts
- [session/01-transcript.md](session/01-transcript.md) — `.jsonl` location, event types, `entrypoint`, and the `session-owner` account record inside transcripts
- [session/02-desktop-metadata.md](session/02-desktop-metadata.md) — `local_*.json` fields, how it points at the transcript, no account field, telling the current account
- [session/03-account-switching.md](session/03-account-switching.md) — Why switching Claude accounts hides old sessions in the desktop sidebar, plus a dry-run of the fix
- [session/04-sync-scenarios.md](session/04-sync-scenarios.md) — Which sync method fits: account switch, WSL ↔ Windows, other Windows user, other machine

---
### subagents/

- [subagents/00-context-isolation.md](subagents/00-context-isolation.md) — A subagent inherits zero conversation memory
- [subagents/01-custom-agent-frontmatter.md](subagents/01-custom-agent-frontmatter.md) — Custom agent frontmatter fields (draft, several [VERIFY])
- [subagents/02-foreground-vs-background.md](subagents/02-foreground-vs-background.md) — Foreground vs. background execution of the three delegation commands

---
### mcp/

- [mcp/00-transport-and-config-location.md](mcp/00-transport-and-config-location.md) — MCP transports and where server config lives (draft, mostly [VERIFY])
- [mcp/01-permission-namespacing.md](mcp/01-permission-namespacing.md) — `mcp__<server>__<tool>` permission namespacing

---
### decisions/

- [decisions/00-mcp-trust-boundary.md](decisions/00-mcp-trust-boundary.md) — What to ask before installing a new MCP server
- [decisions/01-plan-mode-vs-tight-claude-md.md](decisions/01-plan-mode-vs-tight-claude-md.md) — Plan mode vs. a strict CLAUDE.md: they prevent different errors
- [decisions/02-skill-vs-claude-md.md](decisions/02-skill-vs-claude-md.md) — Whether a rule belongs in a skill or in CLAUDE.md
- [decisions/03-skill-vs-plugin-distribution.md](decisions/03-skill-vs-plugin-distribution.md) — Solo skill vs. plugin packaging for team distribution
- [decisions/04-subagent-vs-solo.md](decisions/04-subagent-vs-solo.md) — When delegating to a subagent pays off

---
### pitfalls/

- [pitfalls/00-permissions-deny-bypass.md](pitfalls/00-permissions-deny-bypass.md) — Literal-match bypasses of `permissions.deny`
- [pitfalls/01-subagent-correction-loop.md](pitfalls/01-subagent-correction-loop.md) — Three common failure modes when delegating to subagents
- [pitfalls/02-worktree-definition-corrected.md](pitfalls/02-worktree-definition-corrected.md) — Correction record for a wrong worktree definition elsewhere in the vault

---
### _questions/

- [_questions/consist-conversation.md](_questions/consist-conversation.md) — Keeping Claude Code context and settings consistent across machines

---
## Video / audio notes

- [7_worktree-with-claude/utube_parallel-claude-code.md](7_worktree-with-claude/utube_parallel-claude-code.md) — Parallel Claude Code + git worktrees playbook: five pillars, port/DB/token/PR-pileup problems
- `videoplayback.md` — Treating Claude Code as an AI employee: seven systems + 7-day setup (⚠️ file no longer exists in this folder)

---
## Planning and status

- [plan.md](plan.md) — Current gap list and priority order (2026-09-29)
- [gap-analysis.md](gap-analysis.md) — Earlier gap analysis that produced the P0–P2 note batches
- [progress.md](progress.md) — Generation status of the P0–P2 notes
- [study-progress.md](study-progress.md) — Personal list of finished topics
