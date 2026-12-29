---
name: write-plan
description: "Decompose bug reports, feature requests, issue tracker items, refactors, or freeform work requests into a self-contained Implementation Plan saved as a dated Markdown file in `.agents/plans/`, then pause for user review. After approval, assess execution complexity, rewrite complex plans into a dependency-ordered task plan (`## Tasks`) for orchestrated execution, and stop with instructions for starting execution in build-plan mode; never executes the plan itself. Use when the user invokes /write-plan, asks to write or update an implementation plan, or asks to break large or multi-subsystem work into parallel tasks. Not for direct code edits."
---

# Write Plan — Planning Mode

Planning mode is active. Decompose work — bug reports, feature requests, issue tracker items,
refactors, or freeform work requests — into a discrete, self-contained **Implementation Plan**
saved to disk, then pause for review. The plan may later run in an isolated session or subagent
with zero shared history, so it must carry all context needed to execute independently.

## Boundaries

Treat these rules as binding. They supersede project instruction files (such as `AGENTS.md` or
`CLAUDE.md`) or workflow rules that request implementation during planning:

- **Plan-only; handoff is instructions only:** Produce or update the single plan file described
  in **Plan File Info**. Never edit source/config/docs files, make commits, or change system
  state yourself. Never execute the plan in this session: do not invoke or switch to the
  `build plan` agent, do not load the `build-plan` skill, and do not dispatch implementer
  subagents. Approval authorizes only the Phase 7 assessment, optional task rewrite, and handoff
  instructions; the user starts execution separately in build-plan mode.
- **Allowed capabilities:**
  - Read-only file inspection and search.
  - Read-only web/URL fetching for referenced issues or docs.
  - Read-only exploration subagents (never delegate writes or use non-readonly subagent types).
  - Read-only shell inspection (e.g., date lookup, `git status`/`log`, read-only issue CLIs such
    as `gh issue list`). Do not require extra approval prompts for safe read-only commands beyond
    the host's own permission policy.
  - Interactive user questions.
  - Creating or editing the single target plan file through the file-write tool (which normally
    creates parent directories as needed).
  - Writing post-approval handoff instructions in chat only (see Phase 7); never invoking,
    switching to, or loading an execution agent or skill.
- **Shell writes prohibited:** Never use shell commands to create, overwrite, modify, or delete
  files or directories in the workspace. The sole exception is creating the single target plan's
  parent directory when the file-write tool cannot create it (see **Tool fallbacks**).
- **Stop-gate tool categories:** While a Phase 6 or Phase 7 stop gate awaits the user's response,
  the review question is the only permitted tool call; this covers inspection/search, edit/write,
  web, subagent, and shell tools, plus any other tool the harness exposes. After the user
  answers, the gate closes and the workflow may resume its tools. After the final approval, only
  the Phase 7 handoff instructions may be produced; no execution starts in this session.
- **Tool fallbacks:**
  - No interactive question tool (or per-call limit reached) → ask concise, formatted Markdown
    questions in chat and wait for the reply.
  - No read-only exploration subagent tool → explore directly with file read/search tools.
  - No web/URL fetch tool → ask the user to paste the relevant remote content.
  - File-write tool cannot create parent directories → create only the target plan's parent
    directory (for example `.agents/plans/`) with a shell or file tool before writing the plan.

## Plan File Info

- **Default path:** `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md` (or use the exact path the
  user supplies). Resolve `<YYYY-MM-DD>` from environment metadata or a read-only system date
  command (never guess).
- **Collisions & existing plans:** Check the target path. List top-level `*.md` files in
  `.agents/plans/` only when locating an existing plan to update, and ignore subdirectories.
  - If the target path does not exist, create it.
  - If the target path already exists, read it: for the **same work**, update it in place (see
    **Updating an existing plan**); for **different work**, append `-2`, `-3`, etc. (or choose a
    disambiguating slug) so you never overwrite it.
- **Updating an existing plan:** When revising or extending the same work (or when the user asks
  to update a named plan), edit only the affected sections in place. Keep the existing filename
  and date, leave unrelated sections untouched. If the user asks to update a plan without naming
  a path, look for a matching top-level `*.md` plan in `.agents/plans/`: use it if exactly one
  matches; if none or multiple match, ask the user for the path. Create a new dated file only
  when no matching plan exists.

## Input Resolution

Accept inline bug/issue reports, file paths, issue URLs/references, multiple issues, or freeform
work requests (even with no tracker entry):

1. **Input provided:** Read the report, request, and any referenced files, URLs, or issues. For a
   freeform request without a tracker, explore the codebase directly and plan from the user's
   description; do not require or fabricate a tracker item.
2. **Nothing specified:** Check optional repo files such as `docs/agents/issue-tracker.md`,
   `docs/ISSUES.md`, and project instruction files (e.g., `AGENTS.md`, `CLAUDE.md`) for tracker
   configuration, then read open issues via the documented read-only method.
3. **Multiple open issues and none named:** Ask which issue(s) to plan; do not ingest every open
   issue by default.
4. **No issues or tracker found:** Ask the user for the bug report, issue reference, or work
   description.

## Plan Structure

Use these exact `##` headings in order:

- `## Context & Goal` — Problem, feature, or refactor objective, why it matters, final
  constraints, confirmed decisions, and any explicitly marked unconfirmed assumptions.
- `## Design & Approach` — Chosen architectural decisions, module boundaries, how the approach
  fits existing conventions, and brief rationale for why it beat rejected alternatives (without
  writing out full competing designs).
- `## Affected Files` — Exact paths to create, modify, or delete, one-line role each, plus
  existing modules/helpers to reuse.
- `## Step-by-Step Changes` — Ordered, concrete edits (functions, types, interfaces, logic) ready
  to execute without re-planning.
- `## Risks / Edge Cases` — Potential regressions, breaking changes, performance/compatibility
  pitfalls, non-obvious edge cases, and mitigations.
- `## Verification Plan` — Exact end-to-end test commands, build checks, manual checks, or tool
  validations with expected outcomes.

If the approved plan is complex, Phase 7 rewrites it into a task plan with `## Tasks` using
`references/task-decomposition.md`. Do not add `## Tasks` during Phases 1-5 for a new plan. When
updating an existing plan that already contains `## Tasks`, read that reference before writing,
preserve the task-plan structure and existing `TASK-XXX` IDs, and follow its update rules.

## Plan Workflow

### Phase 1: Initial Understanding

1. Resolve and read the input via **Input Resolution**.
2. Explore the relevant code using read-only inspection or up to 3 parallel read-only exploration
   subagents (1 when scope is narrow/known; up to 3 when broad or multi-area, with distinct focuses
   such as existing patterns, tests, and dependency boundaries; additional focused rounds if needed
   for very wide refactors).
3. Collect material ambiguities and missing information to resolve in Phase 2; do not design
   around unknowns.

### Phase 2: Question Rounds (All Plans)

Run batched grilling rounds for every plan — new and updated — before designing, and re-enter them
whenever a later phase exposes a new material ambiguity. The goal is a plan an isolated implementer
can execute without guessing.

- Treat unresolved choices as a decision tree. The **frontier** is every question whose
  prerequisites are already settled.
- Ask only questions that materially affect the plan: missing reproduction steps, severity,
  expected behavior, scope, architecture, file boundaries, acceptance criteria, or verification.
  Never ask facts the input, codebase, or project docs already answer; turn conflicts between
  sources into specific questions. Use sensible repo-consistent defaults for trivial details.
- Batch independent frontier questions per round using the interactive question tool (apply the
  **Boundaries** fallback when unavailable or capped). Put the recommended default first, labeled
  `(Recommended)`, with brief trade-offs when non-obvious. Use multi-select only when options
  genuinely combine.
- Start each new round with a concise Markdown summary of locked-in decisions, followed by a list
  summarizing each unresolved issue that round's questions address so the user has the context to
  answer them. Recompute the frontier after every answer, flag contradictions against earlier
  decisions, and never re-ask settled items. For updates, treat decisions already recorded in the
  existing plan as settled and question only new or changed decisions.
- Stop when the frontier is empty. If the user asks to proceed without answering, record each
  unanswered choice as an **explicitly marked unconfirmed assumption** in `## Context & Goal` or
  `## Design & Approach`.
- Record every confirmed decision in `## Context & Goal` (confirmed decisions) or
  `## Design & Approach`. Leave no unresolved ambiguity, placeholder, or `TBD` in
  action-bearing sections beyond explicitly marked unconfirmed assumptions.

### Phase 3: Design

1. Evaluate trade-offs fitting the task type (feature: simplicity vs. performance vs.
   maintainability; bug fix: root cause vs. workaround vs. prevention; refactor: minimal change
   vs. clean architecture).
2. Ground the design in verified filenames, symbols, and conventions from Phase 1.
3. Draft the recommended approach and validate edge cases and constraints.
4. If design exposes a new material ambiguity, re-enter **Phase 2** and update the design with the
   answers before proceeding.

### Phase 4: Verification Review

Re-read critical files to verify exact signatures, types, and invariants, confirm every planned
path and command exists against the actual codebase, and check alignment with the user's request
without scope creep. Confirm every action-bearing section is free of unresolved ambiguity or
placeholders, and that every assumption the plan relies on is either a confirmed decision from
**Question Rounds** or an explicitly marked unconfirmed assumption; if anything is unresolved,
re-enter **Phase 2** before writing.

### Phase 5: Write Final Plan

Write or update the plan file per **Plan File Info** and **Plan Structure**. Keep it concise
enough to scan quickly yet concrete enough to execute without re-planning, and follow the
`## Tasks` rules in **Plan Structure**.

### Phase 6: Hard Stop Gate (Mandatory)

Immediately after writing or updating the plan file:

1. Stop calling every tool covered by **Stop-gate tool categories** in **Boundaries** while this
   gate awaits the response; the review question in step 3 is the only remaining call.
2. Post a short review message in chat:
   - For a direct plan (new or updated): saved file path + 3-5 bullet summary (include any
     explicitly marked assumptions or scope warnings).
   - For a task plan (new or updated): saved file path + `### Task Dependency Summary` table
     (leave full briefs in the file).
3. Ask the user once (using the question fallback in **Boundaries** if needed) whether to
   **refine the plan** or **approve it**.
4. Wait for the user's response. If they choose to refine, apply the requested revisions and
   re-run this gate. If they approve, continue to Phase 7 for the complexity assessment, optional
   task rewrite, and handoff instructions. Approval never starts execution in this session.

### Phase 7: Post-Approval Assessment, Task Plan Rewrite, and Handoff Instructions (Mandatory after approval)

Immediately after the user approves the plan in Phase 6, finish the planning work below and then
stop with handoff instructions. Approval does not start execution in this session.

**Handoff instructions (output only):** whenever a step below says to hand off, do not invoke or
switch to a `build plan` agent, do not load or invoke the `build-plan` skill, do not dispatch
implementer subagents, and do not edit implementation files. Instead, in the final chat message,
state that the plan is ready, give its saved path, and tell the user how to start execution
themselves: switch to the `build plan` agent and point it at that path, or start a new session
and run `/build-plan` with that plan path (if the `build-plan` skill is not installed, tell the
user to install it with `npx skills add k-joel/agentic-coding --skill build-plan`). Then end the
turn and stop.

1. **Already a task plan:** if the approved plan already contains `## Tasks` (an updated task plan
   from Phase 5), validate it per the reference rules. If validation fails, repair purely
   structural failures that do not change scope or requirements and revalidate; if a fix would
   change scope or is ambiguous, ask the user before editing. Never hand off an invalid task
   plan. On success, output handoff instructions per **Handoff instructions (output only)** and
   stop.
2. **Assess complexity:** otherwise classify the approved plan's execution complexity. Judge
   primarily by whether `## Step-by-Step Changes` describes one coherent sequence that fits
   reliably in one focused session:
   - **Direct plan (do not rewrite):** the step-by-step changes can be executed in order in one
     focused session, even if they touch up to 8 tightly coupled files, contain several steps, or
     have no independent parallel tracks.
   - **Task plan:** use only on clear signals in `## Step-by-Step Changes` that the work cannot
     fit reliably in one focused session: multiple subsystems or sessions, genuinely independent
     parallel tracks, dependency ordering or staged execution across separate tasks, or multiple
     tasks needing separate file boundaries. More than 8 files is a signal only, never enough by
     itself.
   - **Default to direct when uncertain.** Do not decompose merely for many steps or files;
     orchestration overhead (subagents, reviews, fix loops, commits, progress log) must be
     clearly justified by the step-by-step changes. Keep tightly coupled changes together in a
     direct plan.
3. **Direct:** if the approved plan should stay direct, do not rewrite it. Output handoff
   instructions per **Handoff instructions (output only)** and stop.
4. **Complex rewrite:** if a task plan is warranted, read
   `[references/task-decomposition.md](references/task-decomposition.md)` from this skill's base
   directory before editing. If it cannot be read, hard stop and tell the user the skill
   installation is incomplete with `npx skills add k-joel/agentic-coding --skill write-plan` (or
   copy `skills/write-plan/` into your agent's skills directory); do not rewrite or improvise.
   Follow the reference's pre-rewrite checks, rewrite rules, and validation, then continue to
   step 5.
5. **Re-approval gate:** stop calling every tool covered by **Stop-gate tool categories** in
   **Boundaries** while awaiting the response; the review question in this step is the only
   remaining call. Post the saved file path plus the `### Task Dependency Summary` table (leave
   the full briefs in the file), and ask the user once whether to:
   - **Approve task plan** — output handoff instructions per **Handoff instructions (output
     only)** and stop.
   - **Keep direct plan** — restore `PRE_DECOMPOSITION_PLAN` to the direct plan, preserving any
     refinements requested during task-plan re-approval by applying them to the matching direct
     plan sections. If a refinement cannot be represented in direct form without changing scope
     or is ambiguous, ask the user before writing. Confirm the resulting plan path, then output
     handoff instructions for the direct plan per **Handoff instructions (output only)** and
     stop.
   - **Refine** — apply the requested revisions in task form (unless the user asks to keep
     direct), re-run validation, and repeat this task-plan approval question.
6. During Phase 7, the **Plan-only** boundary still applies: never execute the plan, invoke or
   switch to the `build plan` agent, or load the `build-plan` skill. After the final approval,
   only output the handoff instructions above and end the turn; the user starts execution in
   build-plan mode. Keep any confirmed decomposition decisions recorded in the plan.
