# CLAUDE.md — skh-application

Notes about SKHWC systems I support at work (HRMIS2, HRESS, ...). These rules override the vault-level `CLAUDE.md` for this folder.

## Keep it simple

- Write only the content I give. Don't add extra sections, diagrams, code blocks, or 查證 callouts unless I ask.
- Don't rephrase or summarise away details: keep every number, date, file path, line number and ID.
- Remove chat wording ("我更正上一個答案", "我上次說…") and duplicated text from pasted content.
- No self-test section.

## Format

- Order: frontmatter (`title`, `aliases`, `tags`, `created`, `related`) → `# Title` → `## TL;DR` → numbered `## N.` sections.
- `---` above every `##` heading (except the first `##` right after `# Title`).
- Box-drawing tables from the terminal → markdown tables.
- Inferred or unverified points → `> [!note] 推論，未查證` callout.
- Code identifiers, tables, columns and paths in backticks.

## Folders

- One folder per topic (e.g. `AL/`), each with a `README.md` index. One line per file.
- Link related notes in frontmatter `related` as `[[note-name]]`.
- Don't commit.

## Systems

| Name | Repo | Notes |
|---|---|---|
| HRMIS2 / mbx | `C:\Repos\mbx` (`MsgBox.HR`) | Schedule jobs, e.g. AL job `AlScheduledJobSkh.cs` |
| HRESS | `C:\Users\jthlee\Documents\Jason-codespace\work\MVC-HR` (`HR.Service`) | Staff self-service; leave application and breakdown (`LeaveService.cs`) |

- Staff apply for leave in HRESS, so check leave breakdown logic in MVC-HR first, not mbx.
