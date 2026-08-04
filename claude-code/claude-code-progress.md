╭─── Claude Code v2.1.220 ─────────────────────────────────────────────────────╮
│                                                    │ Tips for getting        │
│               Welcome back Jason Ltz!              │ started                 │
│                                                    │ Run /init to create a … │
│                       ▐▛███▜▌                      │ ─────────────────────── │
│                      ▝▜█████▛▘                     │ What's new              │
│                        ▘▘ ▝▝                       │ Bug fixes and reliabil… │
│ Sonnet 5 · Claude Pro · lee.jasonhk2@outlook.com's │ Added Claude Opus 5 (`… │
│ Organization                                       │ Added `sandbox.network… │
│   c:\Users\jthlee\Documents\Jason-storage\notes    │ /release-notes for more │
╰──────────────────────────────────────────────────────────────────────────────╯

   Tackle your toughest work with Opus 5. Switch anytime with /model.

❯ # Concept Mastery Audit                                                       
                                                                                
  ## Goal                                                                       
  I want to learn and master: **[Claude Code]**                                 
  My end goal for this concept: [e.g. use it in production RAG at work]         
  My current level: [beginner / know the basics / can use it but don't          
  understand internals]                                                         
                                                                                
  ## Task                                                                       
  1. Read **every** file under `[/claude-code]` before responding. Do not skim, 
     do not sample. List the files you read and a one-line summary of each.     
  2. Build a reference outline of what a genuine expert-level understanding of  
     [Claude Code] covers — fundamentals, mechanics/internals, tradeoffs,       
  failure                                                                       
     modes, evaluation, and how it connects to adjacent concepts.               
  3. Diff my notes against that outline.                                        
                                                                                
  ## Report back in these sections                                              
                                                                                
  ### A. What I already have solid                                              
  Brief. Just so I know what to stop re-reading.                                
                                                                                
  ### B. Present but shallow or wrong                                           
  For each: quote the line (`file.md:42`), say what's incomplete or incorrect,  
  and what the correct/fuller version is. Flag misconceptions loudly — these    
  matter more than gaps.                                                        
                                                                                
  ### C. Missing entirely                                                       
  Grouped by theme. For each: what it is in 2-3 sentences, and *why it matters* 
  for my stated goal. Skip anything that is real but irrelevant to me.          
                                                                                
  ### D. What to learn deeply — ranked                                          
  Give a prioritized list (highest leverage first). For each item:              
  - Why it's high priority for my goal                                          
  - What "understanding it deeply" actually means (what should I be able to     
    explain or build afterward)                                                 
  - A concrete way to learn it: a specific paper/doc/repo, plus a small         
    hands-on exercise or experiment I can run myself                            
  - Roughly how long it should take                                             
                                                                                
  ### E. Questions that would expose whether I really understand this           
  5-8 questions I should be able to answer cold. Include at least two that      
  require reasoning about tradeoffs, not recall.                                
                                                                                
  ## Rules                                                                      
  - Be blunt. Do not soften gaps or pad section A to be encouraging.            
  - Cite `file:line` for every claim about my notes. If you can't cite it,      
    don't claim it.                                                             
  - Do not modify my notes. Read-only unless I ask.                             
  - Don't write implementation code in this response — this is an audit.        
  - If my notes reveal a wrong mental model of the whole concept (not just a    
    detail), say that first, before anything else.                              

● I'll start by enumerating and reading every file under claude-code/.

  Searched for 1 pattern, read 13 files (ctrl+o to expand)

● I read all 13 files under claude-code/. Here they are with one-line summaries:

  1. claude-code/README.md — Index explaining the notes were split from one
  export; documents what was deduplicated/truncated.
  2. claude-code/workflows/long-session-best-practices.md — Branch isolation,
  PreCompact auto-checkpoint hook, TodoWrite as short-term memory (in Chinese).
  3. claude-code/workflows/plan-mode-prompting.md — Why Plan Mode matters + one
  worked example prompt.
  4. claude-code/workflows/prompt-engineering-fundamentals.md — Build Cycle,
  prompt structure, scope/constraints/output-format discipline.
  5. claude-code/workflows/study-plan.md — 7-module curriculum, foundation →
  multi-agent mastery.
  6. claude-code/hooks/concept.md — Hook mechanism, exit codes, lifecycle
  events, config examples.
  7. claude-code/tools/concept.md — Built-in tool inventory across
  file/exec/web/task/MCP categories.
  8. claude-code/permissions/concept.md — Deny>Ask>Allow logic, 3 permission
  modes, config syntax, precedence tree (truncated).
  9. claude-code/plugins/concept.md — What a plugin bundles, install scopes
  (truncated).
  10. claude-code/skills/concept.md — Skill definition (truncated almost
  immediately).
  11. claude-code/session-and-context-storage/concept.md — Where
  transcripts/memory live, context window volatility, resume mechanics.
  12. claude-code/claude-md-as-system-prompt/concept.md — CLAUDE.md as
  distributed system prompt (truncated).
  13. claude-code/slash-cmd/cmd.md — Dense reference table of built-in slash
  commands by category.

  Note: your goal/level fields in the template were left as the bracketed
  placeholders ([e.g. use it in production RAG at work], [beginner / ...]) — I
  audited against "professional day-to-day use of Claude Code for real software
  engineering work," which is what the rest of your notes are oriented toward.
  Flag if your actual goal is narrower (e.g., building on the Agent SDK) since
  that would reprioritize Section D.

  No wrong whole-concept mental model — your README and tools file correctly
  frame Claude Code as an agentic reasoning-loop (read → plan → tool call →
  observe), not autocomplete, and the CLAUDE.md/hooks/permissions/session pieces
  are correctly identified as the load-bearing mechanisms. The most
  consequential problem isn't conceptual, it's one syntax-level fabrication in 
  the hooks config that would silently fail if you pasted it into a real
  settings.json — that's flagged first in Section B.

  A. What I already have solid

  - Permission mode behavior (Default/Auto-Accept/Plan) and Deny>Ask>Allow
  within one level — claude-code/permissions/concept.md:9-17
  (claude-code/permissions/concept.md#L9-L17), :41-69
  (claude-code/permissions/concept.md#L41-L69).
  - Build Cycle / prompt structure discipline (specify → plan → implement → test
  → fix → confirm) —
  claude-code/workflows/prompt-engineering-fundamentals.md:5-12
  (claude-code/workflows/prompt-engineering-fundamentals.md#L5-L12).
  - Session storage location and volatility of the in-context window vs. on-disk
  transcripts, plus the "write to progress.md, don't rely on memory" habit —
  claude-code/session-and-context-storage/concept.md:9-52
  (claude-code/session-and-context-storage/concept.md#L9-L52).
  - The tool inventory categories (file ops, exec/search, web, task/flow) —
  claude-code/tools/concept.md:7-44 (claude-code/tools/concept.md#L7-L44).
  - Slash command taxonomy (context/session, delegation, loops, review,
  reporting) is genuinely strong, near-expert reference material —
  claude-code/slash-cmd/cmd.md:15-94 (claude-code/slash-cmd/cmd.md#L15-L94).

  Stop re-reading these; they're accurate as far as they go.

  B. Present but shallow or wrong

  Highest risk — hook config schema is likely fabricated syntax.
  claude-code/hooks/concept.md:13-14 (claude-code/hooks/concept.md#L13-L14)
  claims hooks use if (pattern-match on the bash command) and match (restrict by
  tool name) as flat properties, and the JSON example at :18-45
  (claude-code/hooks/concept.md#L18-L45) puts "command" and "match"/"if"
  directly inside each hook object. The schema I know (and which has been stable
  across Claude Code releases) nests one level deeper:
  "PreToolUse": [
    { "matcher": "Write|Edit",
      "hooks": [ { "type": "command", "command": "..." } ] }
  ]
  i.e., matcher (not match), no if field, and the array holds {matcher, hooks: 
  [...]} objects, not bare command objects. If you paste the notes' version into
  settings.json, it will likely parse but do nothing (or match nothing), which
  is worse than an obvious error because it fails silently. Verify with /hooks
  before trusting either version — I can't rule out a newer schema post-dating
  my knowledge, but the specific fields if/match don't match anything I've seen
  documented.

  Hook exit-code semantics are oversimplified/possibly wrong for code 1.
  claude-code/hooks/concept.md:56-57 (claude-code/hooks/concept.md#L56-L57)
  states exit code 1 = "allowed, but shown to Claude as a warning." My
  understanding is exit code 1 (any non-0, non-2 code) is a generic non-blocking
  error whose stderr is shown to the user in the transcript, not necessarily
  injected into Claude's context. The mechanism that actually talks to Claude
  mid-run is exit code 2 (blocks + feeds stderr to Claude for blockable events
  like PreToolUse, or for PostToolUse/Stop/SubagentStop where blocking isn't
  possible but stderr still reaches Claude as feedback) — plus a separate, 
  richer channel: structured JSON on stdout with fields like permissionDecision,
  decision, reason, additionalContext. That JSON path is not mentioned anywhere
  in your hooks notes and is more expressive than exit codes alone (see Section
  C).

  "Worktrees" line is garbled.
  claude-code/workflows/long-session-best-practices.md:8
  (claude-code/workflows/long-session-best-practices.md#L8) says "Worktrees:
  each commit stores feature changed by Claude" — that doesn't describe what a
  worktree is. A git worktree is a second working directory checked out to a
  different branch from the same repo, used so you can run parallel Claude
  sessions on different branches without them stepping on each other's file
  state. Nothing about "each commit."

  PostToolUse file-path env var is likely invented.
  claude-code/hooks/concept.md:32 (claude-code/hooks/concept.md#L32) uses
  $CLAUDE_TOOL_FILE_PATH as an env var. Hooks receive tool data as JSON on stdin
  (e.g. tool_input.file_path), not via a dedicated env var — the correct
  pattern is something like jq -r '.tool_input.file_path' reading stdin, not a
  bash variable expansion in the command string.

  Unverified "2026年5月新增" (added May 2026) claims for SessionEnd and 
  MessageDisplay. claude-code/hooks/concept.md:73
  (claude-code/hooks/concept.md#L73) and :83 (claude-code/hooks/concept.md#L83).
  SessionEnd is plausible and I have moderate confidence it's real.
  MessageDisplay as a hook event name I don't recognize at all from anything
  through my cutoff — it may be a genuinely new event (your notes' date is after
  my knowledge cutoff) or it may be confused with something else (e.g. output
  styles, or a hallucinated symmetry with SessionStart). Don't build automation
  on MessageDisplay without confirming it exists via /hooks or current docs
  first.

  Boris Cherny "80% of sessions" stat is a bare, unsourced number.
  claude-code/workflows/plan-mode-prompting.md:11
  (claude-code/workflows/plan-mode-prompting.md#L11) — the underlying advice
  (default to Plan Mode for anything beyond a single-file change) is sound and
  matches how the modes are designed, but treat the specific "80%" figure as an
  anecdote, not a spec.

  README's slash-cmd status contradicts the actual file next to it.
  claude-code/README.md:13 (claude-code/README.md#L13) says slash-cmd is
  "placeholder — not yet documented," but claude-code/slash-cmd/cmd.md is
  actually the most complete, most expert-level file in the whole set. This is
  just a stale index (consistent with your git status showing cmd.md as a new
  untracked file and the old concept.md added-then-deleted) — worth a one-line
  fix, not a knowledge gap.

  C. Missing entirely

  Hooks: structured JSON stdout output. Beyond exit codes, hooks can print JSON
  to stdout with per-event fields — permissionDecision: "allow"|"deny"|"ask" for
  PreToolUse, additionalContext for UserPromptSubmit/SessionStart/Stop,
  decision/reason for blocking. This is the mechanism that lets a hook inject 
  context or make a nuanced allow/deny/ask call, not just binary allow/block.
  Matters because most non-trivial hook use cases (auto-injecting a secrets
  policy, conditionally asking vs denying) need this, not just exit codes.

  Permissions: the rest of the precedence tree. Your notes cut off after item 1
  (user settings) at claude-code/permissions/concept.md:96-98
  (claude-code/permissions/concept.md#L96-L98). Missing: enterprise managed
  policy (highest, admin-controlled, can't be overridden by the user),
  CLI-flag-level overrides, and the split between shared project settings
  (.claude/settings.json, committed) vs. local project settings
  (.claude/settings.local.json, gitignored, personal overrides layered on top of
  the shared file). This matters for team settings — knowing which file is safe
  to commit vs. which is your personal escape hatch is a real day-to-day
  decision.

  Skills: essentially the entire mechanism. claude-code/skills/concept.md is 11
  lines and stops before describing anything. Missing: SKILL.md frontmatter
  (name, description, allowed-tools, argument-hint, arguments), how a Skill gets
  invoked (either explicit /name or description-based auto-matching — the
  disable-model-invocation: true flag you'd use to force explicit-only, visible
  in claude-code/slash-cmd/cmd.md:99 (claude-code/slash-cmd/cmd.md#L99) but
  never explained), personal (~/.claude/skills/) vs. project (.claude/skills/)
  scope, progressive disclosure (a skill's body loads only when triggered,
  keeping it cheap relative to CLAUDE.md which always loads), and bundled
  scripts/resources a skill can ship alongside its prompt. This matters directly
  for your "master Claude Code" goal because the skill-vs-CLAUDE.md
  context-budget tradeoff is one of the highest-leverage practical decisions
  you'll make.

  Plugins: marketplace + manifest + versioning. claude-code/plugins/concept.md
  cuts off after "project-level" at line 27. Missing: plugin.json manifest
  format, marketplace registration/discovery (/plugin marketplace add, /plugin 
  install foo@marketplace — visible in passing at
  claude-code/slash-cmd/cmd.md:80 (claude-code/slash-cmd/cmd.md#L80) but not
  explained conceptually), version pinning, and enable/disable lifecycle.
  Matters if you ever want to distribute your own skills/hooks to a team rather
  than keep them local.

  CLAUDE.md: everything past the user-global layer.
  claude-code/claude-md-as-system-prompt/concept.md:14
  (claude-code/claude-md-as-system-prompt/concept.md#L14) cuts off right as it
  starts the project layer. Missing: project-root CLAUDE.md (committed, shared),
  CLAUDE.local.md (gitignored personal layer), subdirectory-level CLAUDE.md
  files (loaded contextually when Claude works in that subtree), and
  @path/to/file import syntax for pulling in other docs by reference. The
  concatenation order across these layers is exactly the kind of thing that
  determines "why is Claude ignoring my rule" — high-value gap.

  MCP (Model Context Protocol) — almost entirely absent. Only a single line in
  claude-code/tools/concept.md:47 (claude-code/tools/concept.md#L47) and a
  shallow pass in claude-code/workflows/study-plan.md:59-68
  (claude-code/workflows/study-plan.md#L59-L68). Missing: transport types (stdio
  vs SSE/HTTP), where server definitions live (.mcp.json / settings), the
  mcp__<server>__<tool> permission namespacing (mentioned only in the
  permissions file, not connected back to MCP itself), and — importantly — that
  an MCP server is arbitrary code you're granting tool-call access to, which is
  a real trust/security boundary decision, not just a config step. You
  explicitly want to "connect Claude Code to your real workflow" per your study
  plan; this is the mechanism that does that and it's currently a black box in
  your notes.

  Subagent/Task tool mechanics. Your notes mention Task exists
  (claude-code/tools/concept.md:37 (claude-code/tools/concept.md#L37)) and that
  subagents inherit permissions, but nothing on: a subagent starts with zero 
  conversation memory — it only knows what's in the prompt you hand it (this is
  stated explicitly in your own system prompt/tool descriptions this session);
  foreground vs. background execution; that Plan Mode restricts Task to
  read-only variants; git-worktree-isolated subagents (isolation: "worktree")
  for /batch-style parallel work. This is the mechanism behind Module 6 of your
  study plan, which currently describes the outcome (parallel workflows) without
  the mechanism.

  Context/compaction internals. Your session-storage file covers
  resume/transcripts well but never explains the actual trigger: auto-compaction
  fires at a token threshold (roughly ~92% of window in most current configs),
  /compact [instructions] lets you steer what survives, and /context shows live
  usage. None of this is in your notes despite being referenced adjacently in
  claude-code/slash-cmd/cmd.md:19 (claude-code/slash-cmd/cmd.md#L19).

  Failure modes as a first-class topic. claude-code/workflows/study-plan.md:78
  (claude-code/workflows/study-plan.md#L78) names failure modes (endless
  correction loops, phantom paths, shared-module breakage) but nothing explains
  why they happen or how to recognize one starting. Given your goal is
  production use, "how do I tell I'm in a correction loop before I've burned 10
  turns" is more valuable than the taxonomy alone.

  D. What to learn deeply — ranked

  1. Hooks: real schema + JSON output channel. Highest priority because your
  current notes contain an actionable error (Section B) that will silently no-op
  if used, and hooks are your only deterministic (non-prompt-based) enforcement
  mechanism. Understanding it deeply means: you can write a PreToolUse hook
  that blocks a dangerous Bash pattern and explain why exit-2 vs. JSON
  permissionDecision are different tools for different jobs. Learn via: run
  /hooks in an actual session to see the live schema, then write one real hook
  (e.g., block git push --force to any branch matching main|master) and
  deliberately trigger it three ways (exit 0, exit 2, JSON deny) to observe the
  difference. ~1-2 hours.
  2. MCP end-to-end. Highest leverage for your stated "connect to real workflow"
  goal, and currently your biggest raw gap. Deeply understanding it means you
  can explain the trust boundary (an MCP server is code with tool-call access)
  and set up one server yourself end to end. Learn via: official MCP docs + wire
  up one real server (e.g., a GitHub or filesystem MCP server) locally, then
  inspect the resulting permission entries it creates in settings.json. ~2-3
  hours.
  3. Skills, written from scratch, not just read about. Priority because it's
  the mechanism that resolves your own CLAUDE.md-size-vs-context-budget tension
  (raised in your own study plan, claude-code/workflows/study-plan.md:26
  (claude-code/workflows/study-plan.md#L26)) — a Skill is the answer to "I have
  a rule that's rarely needed but expensive to keep in always-loaded context."
  Deeply understanding it means you can write a SKILL.md with correct
  frontmatter and explain when Claude will/won't auto-invoke it. Learn via:
  convert one section of your own CLAUDE.md into a Skill, test that it triggers
  only when relevant. ~1 hour.
  4. CLAUDE.md layering + subagent context isolation, together. These are two
  sides of the same problem (what does Claude actually "know" at the start of a
  given unit of work) and your notes are shallow on both independently.
  Understanding it deeply means: given a bug report, you can predict exactly
  what context a fresh subagent vs. a fresh top-level session vs. a /resumed
  session would have. Learn via: deliberately spawn a subagent for a task, then
  interrogate it about something only discussed in the parent conversation —
  watch it fail — to internalize that subagents don't inherit conversation
  memory. ~30-45 min, mostly experiential.
  5. Permission precedence tree, filled in fully. Lower urgency than the above
  because it's rarely a day-to-day blocker solo, but becomes important the
  moment you work in a team repo with enterprise policy or shared settings.json.
  Understanding it deeply means: given two conflicting rules at different
  levels, you can say which wins without checking docs. Learn via: read the
  settings precedence doc once, then deliberately create a conflict between
  .claude/settings.json and .claude/settings.local.json and observe which wins.
  ~20 min.

  E. Questions that would expose whether I really understand this

  1. Walk through exactly what Claude sees, mechanically, when a PreToolUse hook
  exits with code 2 vs. code 1 vs. writes {"hookSpecificOutput": 
  {"permissionDecision": "deny"}} to stdout with exit 0.
  2. A Bash(rm -rf *) deny pattern is in your settings.json. Give a command that
  accomplishes the same destructive result but would not be caught by that
  pattern, and explain why.
  3. Enterprise policy, a CLI flag, .claude/settings.json, and
  .claude/settings.local.json all define conflicting rules for the same tool.
  Which wins, and why does that ordering make sense given who controls each
  layer?
  4. You have a 300-line CLAUDE.md and one rule you need only twice a month.
  Explain, in terms of the actual loading mechanism (not just "it's cleaner"),
  why that rule belongs in a Skill instead.
  5. Tradeoff: when would spawning a subagent to research something cost you
  more net effort than just doing it inline yourself? Reason from the
  cold-start/context-reconstruction cost, not just "subagents are slower."
  6. Tradeoff: you're about to do a 40-file mechanical rename. Make the case for
  Plan Mode first vs. just running in Auto-Accept Edits mode with your
  CLAUDE.md constraints already tight — what does each actually protect against
  here, and does Plan Mode add anything beyond what a tight CLAUDE.md already
  covers?
  7. After auto-compaction fires mid-session, what specifically survives to your
  next turn, what's discarded, and what's the one disk-based habit that
  recovers what compaction throws away?
  8. What's the actual structural difference between a Plugin and a Skill, such
  that a Skill needs a Plugin wrapper to distribute to a team, but not to use
  solo?