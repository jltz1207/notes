# 📘 Claude Code Mastery — Study Plan by Module

---

## Module 1 — Foundation & Setup

_Get oriented and operational_

- Understand what Claude Code is vs. traditional AI coding tools — it's a full coding **agent**, not an autocomplete
- Install Claude Code across all surfaces: CLI, Desktop App, VS Code/JetBrains extension
- Confirm access requirements — Claude Pro/Max subscription or API Console access
- Run your first session on a real codebase
- Learn core slash commands and terminal keybindings

**Milestone:** Claude Code installed, first session completed on a real project.

---

## Module 2 — Project Configuration with CLAUDE.md

_Make Claude Code context-aware of your project_

- Learn what CLAUDE.md is and why it exists — it's your persistent project memory
- Write your first CLAUDE.md: architecture overview, commands, conventions
- Practice the key habit: every time Claude makes a mistake you correct, add a rule so it never repeats
- Keep it tight — around 100 lines; a bloated file burns your context budget before work begins
- Explore settings.json: permissions, deny rules, tool allowlists

**Milestone:** A working CLAUDE.md committed to one of your real repositories.

---

## Module 3 — Prompt Discipline & Plan Mode

_Learn to direct Claude precisely_

- Study prompt structure — scope, file references, constraints, and expected output format
- Master **Plan Mode**: review Claude's full intended approach before it touches any files
- Practice building **feature by feature** rather than in large monolithic prompts
- Learn to read, question, and verify AI output before accepting it

**Milestone:** A non-trivial feature built end-to-end using Plan Mode first.

---

## Module 4 — Context & Session Management

_Never lose progress across long sessions_

- Understand the context window and how Claude Code uses it
- Learn strategies for continuity: summarizing at session end, checkpointing, and resuming cleanly
- Establish Git discipline: always work in a separate branch and commit before large tasks
- Know when to start a fresh session vs. continuing an existing one

**Milestone:** A multi-session task completed without re-explaining the project from scratch.

---

## Module 5 — MCP Servers & Tool Integrations

_Connect Claude Code to your real workflow_

- Understand the Model Context Protocol — how Claude connects to external services
- Set up 2–3 MCP integrations relevant to your stack (GitHub, Slack, Notion, databases)
- Learn that MCP settings apply uniformly across CLI, IDE, and Desktop via the same settings tree
- Practice triggering multi-tool workflows from a single natural language prompt

**Milestone:** An end-to-end workflow spanning Claude Code and an external tool (e.g., auto-open a GitHub PR).

---

## Module 6 — Agents, Sub-Agents & Parallel Workflows

_Work like a team of one_

- Learn how Claude Code spawns sub-agents to handle parallel workstreams
- Practice using Git worktrees to run multiple Claude sessions on the same repo simultaneously
- Study the common failure modes: endless correction loops, phantom file paths, shared module breakage, unrelated test regressions
- Learn safe autonomous operation: isolated environments, containers, read-only branches, no production credentials

**Milestone:** Two parallel Claude Code sessions running on separate feature branches at the same time.

---

## Module 7 — Mastery & Professional Habits

_Solidify everything with a real build_

- Build something complete from scratch using everything from Modules 1–6
- Refine your CLAUDE.md based on accumulated learnings
- Study the changelog to understand the latest additions: hooks, fallback models, deny-rule globs, agent filtering
- Define your permanent workflow: when to use Plan Mode, how often to update CLAUDE.md, when MCP adds value vs. overhead

**Milestone:** A shipped (or PR-ready) piece of real software built primarily through Claude Code.
