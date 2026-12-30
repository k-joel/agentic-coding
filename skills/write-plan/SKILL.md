---
name: write-plan
description: "Decompose bug reports, feature requests, issue tracker items, refactors, or freeform work requests into a self-contained Implementation Plan saved as a dated Markdown file in `.agents/plans/`, then pause for user review. After approval, assess execution complexity; when task decomposition is warranted, ask the user to choose between decomposing into a dependency-ordered task plan (`## Tasks`) or accepting the direct plan, then stop with a fixed handoff message template for starting execution in build-plan mode; never executes the plan itself. Use when the user invokes /write-plan, asks to write or update an implementation plan, or asks to break large or multi-subsystem work into parallel tasks. Not for direct code edits."
---

# Write Plan — Planning Mode

Planning mode is active. Decompose work — bug reports, feature requests, issue tracker items,
refactors, or freeform work requests — into a discrete, self-contained **Implementation Plan**
saved to disk, then pause for review. The plan may later run in an isolated session or subagent
with zero shared history, so it must carry all context needed to execute independently.

## Variables

- `<plan-path>` = workspace-relative path to the target plan file, or the exact path the user
  supplies.
- `<plan-date>` = plan date in `YYYY-MM-DD`, resolved from environment metadata or a read-only
  system date command (never guessed).
- `<plan-title>` = kebab-case title for the plan filename.
- `<plan-slug>` = plan filename without `.md`, used for decomposition workspace paths.
- `<workspace-root>` = git repository root in git mode or current working directory in no-git
  mode (matching `build-plan`).
- `<pre-decomposition-plan>` = exact approved direct-plan content retained in the session before a
  task-plan rewrite, used for `Keep Direct Plan` restoration.
- `<build-plan-command>` = `/build-plan <plan-path>`.
- `<install-build-plan-line>` = install instruction line emitted in the Handoff Message Template
  when `build-plan` is unavailable; removed when available (see **Handoff Message Template**).
- `<question>` = ask the user a question with the built-in question tool; if no tool is available
  or the per-call limit is reached, use the Markdown fallback in **Tool fallbacks** under
  **Boundaries**.

## Boundaries

Treat these rules as binding. They supersede project instruction files (such as `AGENTS.md` or
`CLAUDE.md`) or workflow rules that request implementation during planning:

- **Plan-only; handoff is instructions only:** Produce or update the single plan file described
  in **Plan File Info**. Never edit source/config/docs files, make commits, or change system
  state yourself. Never execute the plan in this session: do not invoke or switch to the
  `build plan` agent, do not load the `build-plan` skill, and do not dispatch implementer
  subagents. Approval authorizes only the Phase 7 assessment, optional user-confirmed task
  rewrite, and handoff message; the user starts execution separately in build-plan mode.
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
  - Writing the post-approval handoff message template in chat only (see **Handoff Message
    Template**); never invoking, switching to, or loading an execution agent or skill.
- **Shell writes prohibited:** Never use shell commands to create, overwrite, modify, or delete
  files or directories in the workspace. The sole exception is creating the single target plan's
  parent directory when the file-write tool cannot create it (see **Tool fallbacks**).
- **Stop-gate tool categories:** While a stop gate awaits the user's response — Phase 6 **Plan
  Review**, Phase 7 **Task Decomposition**, or Phase 7 **Task Plan Review** — the gate's question
  is the only permitted tool call; this covers inspection/search, edit/write, web, subagent, and
  shell tools, plus any other tool the harness exposes. After the user answers, the gate closes
  and the workflow may resume its tools.
- **Tool fallbacks:**
  - No interactive question tool (or per-call limit reached) → ask concise, formatted Markdown
    questions in chat and wait for the reply.
  - No read-only exploration subagent tool → explore directly with file read/search tools.
  - No web/URL fetch tool → ask the user to paste the relevant remote content.
  - File-write tool cannot create parent directories → create only the target plan's parent
    directory (for example `.agents/plans/`) with a shell or file tool before writing the plan.

## Fixed Question Wording

These workflow questions are fixed so runs are deterministic. Use the exact header, question
text, option labels, and option order below. Substitute `<plan-path>` before asking (for example,
`.agents/plans/2026-12-30-example.md`). Ask each gate question with `<question>`; in the Markdown
fallback show the same header, question, and numbered options, and never paraphrase the labels.

**Plan Review Gate (Phase 6)**

- **Header:** `Plan Review`
- **Question:** Review the saved plan at `<plan-path>`. What would you like to do?
- **Options (in order):**
  1. `Accept Plan` — (Recommended) Approve the plan as written and continue to post-approval
     assessment.
  2. `Refine Plan` — Request revisions to the plan and re-run this gate.

**Task Decomposition Gate (Phase 7)**

- **Header:** `Task Decomposition`
- **Question:** This approved plan is complex enough to benefit from task decomposition. Should I
  decompose it into a task plan (`## Tasks`), or accept the direct plan as-is?
- **Options (in order):**
  1. `Decompose into Tasks` — (Recommended) Rewrite the approved plan into a staged task plan,
     then ask for task plan approval before handoff.
  2. `Accept Direct Plan` — Skip decomposition and hand off the current direct plan to
     `build-plan` now.

**Task Plan Review Gate (Phase 7)**

- **Header:** `Task Plan Review`
- **Question:** Review the rewritten task plan at `<plan-path>`. What would you like to do?
- **Options (in order):**
  1. `Approve Task Plan` — (Recommended) Accept the task plan and hand off to `build-plan`.
  2. `Keep Direct Plan` — Discard the decomposition and hand off the restored direct plan.
  3. `Refine Task Plan` — Request revisions to the task plan and rerun validation and this gate.

Phase 2 grilling questions are plan-specific and are not part of this fixed catalog; derive their
wording from the unresolved decision and keep the existing question-round structure.

## Handoff Message Template

When a plan is ready for execution — after final approval or after the `Accept Direct Plan`
choice — the final chat message must be exactly this template with its placeholders replaced. Do
not add commentary or paraphrase it:

```markdown
**Plan ready for execution:** `<plan-path>`

Start build-plan mode:
- Switch to the `build plan` agent and point it at `<plan-path>`.
- Or start a new session and run: `<build-plan-command>`

<install-build-plan-line>
```

Replacement rules:

- `<plan-path>` → the saved plan's workspace-relative path, for example
  `.agents/plans/2026-12-30-example.md`.
- `<build-plan-command>` → `/build-plan <plan-path>`.
- `<install-build-plan-line>` → detect whether the `build-plan` skill is available before
  choosing the replacement:
  - If `build-plan` is listed in the harness's available-skills catalog or skill list, remove the
    placeholder line entirely.
  - Otherwise replace it with the exact line:
    `` Install the `build-plan` skill first: `npx skills add k-joel/agentic-coding --skill build-plan` ``
  - If availability cannot be determined, include the install line. Never load or invoke
    `build-plan`, or call the skill tool for it, just to test availability.
- Remove blank lines left by a removed placeholder.

Output only this message and then end the turn.

## Plan File Info

- **Default path:** `.agents/plans/<plan-date>-<plan-title>.md` (or use the exact path the user
  supplies).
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

If the approved plan is complex, Phase 7 asks the user whether to decompose it into a task plan
with `## Tasks` using `references/task-decomposition.md`; it rewrites only if the user chooses
`Decompose into Tasks`. Do not add `## Tasks` during Phases 1-5 for a new plan. When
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
- Batch independent frontier questions per round with `<question>`. Put the recommended default
  first, labeled `(Recommended)`, with brief trade-offs when non-obvious. Use multi-select only
  when options genuinely combine.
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

### Phase 6: Plan Review Gate (Mandatory)

Immediately after writing or updating the plan file:

1. Post a short review message in chat:
   - For a direct plan (new or updated): saved file path + 3-5 bullet summary (include any
     explicitly marked assumptions or scope warnings).
   - For an existing task plan being updated: saved file path + `### Task Dependency Summary`
     table (leave full briefs in the file).
2. Ask the **Plan Review Gate** question from **Fixed Question Wording** with `<question>`
   exactly once (while awaiting the response, observe **Stop-gate tool categories** in
   **Boundaries**).
3. Wait for the user's response:
   - `Refine Plan`: apply the requested revisions and re-run this gate.
   - `Accept Plan`: continue to Phase 7 for the complexity assessment, user-confirmed optional
     task rewrite, and handoff template.

### Phase 7: Post-Approval Assessment, Decomposition Gate, and Handoff (Mandatory after approval)

Immediately after the user answers `Accept Plan` in Phase 6, complete the planning work below and
then stop with the handoff message template.

**Handoff:** whenever a step below says to hand off, follow **Handoff Message Template** only and
end the turn (see **Boundaries** for plan-only limits).

1. **Already a task plan:** if the approved plan already contains `## Tasks` (an updated task plan
   from Phase 5), validate it per the reference rules. If validation fails, repair purely
   structural failures that do not change scope or requirements and revalidate; if a fix would
   change scope or is ambiguous, ask the user before editing. Never hand off an invalid task
   plan. On success, hand off and stop. Do not ask the Task Decomposition Gate question for an
   existing task plan.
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
3. **Direct:** if the approved plan should stay direct, do not rewrite it. Hand off and stop.
4. **Task Decomposition Gate (Mandatory):** if the approved plan qualifies for decomposition, ask
   the **Task Decomposition Gate** question from **Fixed Question Wording** with `<question>`
   exactly once (while awaiting the response, observe **Stop-gate tool categories** in
   **Boundaries**).
   - `Accept Direct Plan`: skip decomposition, do not modify the plan, hand off the direct plan,
     and stop.
   - `Decompose into Tasks`: continue to step 5.
5. **Complex rewrite:** read
   `[references/task-decomposition.md](references/task-decomposition.md)` from this skill's base
   directory before editing. If it cannot be read, hard stop and tell the user the skill
   installation is incomplete with `npx skills add k-joel/agentic-coding --skill write-plan` (or
   copy `skills/write-plan/` into your agent's skills directory); do not rewrite or improvise.
   Follow the reference's pre-rewrite checks, rewrite rules, and validation, then continue to
   step 6.
6. **Task Plan Review Gate:** post the saved file path plus the `### Task Dependency Summary`
   table (leave the full briefs in the file), then ask the **Task Plan Review Gate** question
   from **Fixed Question Wording** with `<question>` exactly once (while awaiting the response,
   observe **Stop-gate tool categories** in **Boundaries**) and act on the answer:
   - `Approve Task Plan` — hand off and stop.
   - `Keep Direct Plan` — restore `<pre-decomposition-plan>` to the direct plan, preserving any
     refinements requested during task-plan review by applying them to the matching direct plan
     sections. If a refinement cannot be represented in direct form without changing scope or is
     ambiguous, ask the user before writing. If `<pre-decomposition-plan>` is unavailable,
     recover it per **Pre-rewrite checks** in the reference. Verify the restored plan path
     matches the intended target, then hand off the direct plan and stop.
   - `Refine Task Plan` — apply the requested revisions in task form, re-run validation, and
     repeat this Task Plan Review Gate. If the user asks to keep the direct plan during
     refinement, follow the `Keep Direct Plan` path instead (applying applicable refinements to
     the matching direct plan sections).
7. The **Boundaries** and **Handoff Message Template** rules remain in force throughout Phase 7.
   Keep any confirmed decomposition decisions recorded in the plan.
