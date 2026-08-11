# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this folder is

This is not notes content — it's a reusable **prompt chain** (a sequence of prompt templates) that Jason runs *against* his notes vault to systematically find and fill knowledge gaps in a given domain. Each numbered file is one stage of the pipeline, meant to be pasted as a prompt into a Claude Code (or Claude) conversation in sequence, not read as documentation.

It sits in `prompt-library/`, alongside `prompt-library/summarise-notes/` (a separate, single-prompt tool for producing a "big picture" summary doc from a range of note folders — unrelated pipeline, not part of this one).

## Pipeline stages

Run in order; each stage's output feeds the next:

1. **`1_缺口分析.md`** (gap analysis) — recursively scans `{{VAULT_PATH}}`, inventories every file's depth (STUB / SHALLOW / SOLID), independently derives a canonical concept map for the target domain (proposes 2 candidate decomposition axes and waits for confirmation before expanding one), diffs it against the inventory, and prioritizes every gap (P0/P1/P2) into a dependency-ordered learning path. Writes only to `{{VAULT_PATH}}/gap-analysis.md` — must not touch any other file, and must not write note content at this stage.
2. **`2_設計方案.md`** (design spec) — takes just the P0/P1 list from `gap-analysis.md` (not the file inventory) and produces a note-taking spec: 3–5 note types, a file-naming rule, a frontmatter schema, linking rules, and an atomicity test, plus a per-concept breakdown (files to create, scope, section outline, prerequisites, explicit out-of-scope). Presented in-conversation only — does not create files. Every note template it defines must include the `REFLECTION_SECTIONS` from config, left empty for Jason to fill himself.
3. **`3_生成筆記(分批).md`** (batched generation) — generates notes strictly from the design spec produced in stage 2, one explicit batch of filenames at a time (never the whole set at once, to keep quality consistent). Leaves reflection sections empty, enforces the domain's `EVIDENCE_TYPE` concreteness bar, and marks any uncertain/possibly-stale claim inline as `> [VERIFY]: <what to check>` rather than asserting it. Reports back: files created + word counts, all `[VERIFY]` flags, any overlap between notes in the batch, and what the next batch should be.

`deleted/4_自我檢測.md` (self-test / quiz stage) has been retired from the active pipeline and moved aside — it's a closed-book Q&A prompt (5 questions per concept, scenario-judgment style) that used to follow stage 3. Treat it as reference, not part of the current flow, unless Jason asks to reinstate it.

## Config

`config.yaml` is the blank input template — Jason fills it in and pastes it as `[CONFIG]` wherever a stage says `[貼上 CONFIG]`. Its fields drive every stage:

- `DOMAIN`, `GOAL`, `ACTIVE_DELIVERABLE`, `CURRENT_CONTEXT` — define scope and what counts as P0 vs P1/P2
- `VAULT_PATH`, `NOTE_FORMAT`, `BATCH_SIZE` — where and how notes get written
- `DEPTH_SOLID_CRITERIA`, `EVIDENCE_TYPE` — domain-specific bar for what counts as "actually understood" and what counts as acceptable evidence (these two fields matter most for output quality — they're deliberately domain-specific, e.g. "runnable code + failure modes" for engineering vs. "case citations + exceptions" for law)
- `REFLECTION_SECTIONS` — section headers that Claude must always leave blank across all three stages; this is a hard constraint (see "Note ownership boundary" below), not a suggestion

`config-example/` holds two filled instances (`learn-claude.yaml`, `learn-rag-routes.yaml`) — read one of these to see what a properly filled config looks like before helping Jason write a new one, rather than inventing structure from the blank template alone.

## Note ownership boundary

Every stage enforces the same rule: Claude writes structure, definitions, and references; the reflection sections (why an approach won over alternatives, pitfalls actually hit, open questions) are Jason's alone. Never fill these in "for completeness," even if asked to make a batch look done — leave the `> TODO:` placeholder as specified in stage 3's rules.

## Placeholder and language convention

Templates use `{{UPPER_SNAKE_CASE}}` for values substituted from `config.yaml`, and `[bracketed]` for freeform text the user pastes in per-run (e.g. `[貼上 CONFIG]`, `[列出 {{BATCH_SIZE}} 個檔名]`). Don't collapse this distinction when editing a stage file.

Like `claude-code/claude-md/` at the repo root, this folder's prompt text is written in Traditional Chinese with technical terms (frontmatter, VAULT_PATH, STUB/SHALLOW/SOLID, etc.) deliberately kept in English — match that register if editing or adding stages.
