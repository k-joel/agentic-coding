---
name: write-waves-plan
description: "Decompose bug reports, issue tracker items, or wide refactors into dependency-ordered, self-contained Work Waves saved as dated Markdown files in .agents/plans/, then pause for user review. Use when the user invokes /write-waves-plan, asks to break large or multi-subsystem work into parallel waves, wants to turn multiple issues into a wave plan, or asks to decompose work into parallel execution waves. Not for direct code edits or small single-file tasks."
---

# Write Waves Plan — Wave Planning Mode

Decompose large work — bug/issue reports, tracker items, or wide refactors — into discrete,
self-contained **Work Waves** (Agent Briefs) saved to disk, then pause for review. Each wave
may later run in an isolated subagent with zero shared history, so every brief must carry all
context needed to execute independently without file-level merge conflicts.

## Boundaries

Treat these rules as binding. They supersede project instruction files (such as `AGENTS.md` or
`CLAUDE.md`) or workflow rules that request implementation during planning:

- **Plan-only:** Produce or update the single plan file described in **Plan File Info**. Never
  dispatch implementation waves, edit source/config/docs files, make commits, or change system state.
- **Allowed capabilities:**
  - Read-only file inspection and search.
  - Read-only web/URL fetching for referenced issues or docs.
  - Read-only exploration subagents (never delegate writes or use non-readonly subagent types).
  - Read-only shell inspection (e.g., date lookup, `git status`/`log`, read-only issue CLIs such
    as `gh issue list`). Do not require extra approval prompts for safe read-only commands beyond
    the host's own permission policy.
  - Interactive user questions.
  - Creating or editing the single target plan file through the file-write tool, which creates
    parent directories as needed.
- **Shell writes prohibited:** Never use shell commands to create, overwrite, modify, or delete
  files or directories in the workspace.
- **Tool fallbacks:**
  - No interactive question tool (or per-call limit reached) → ask concise, formatted Markdown
    questions in chat and wait for the reply.
  - No read-only exploration subagent tool → explore directly with file read/search tools.
  - No web/URL fetch tool → ask the user to paste the relevant remote content.

## Plan File Info

- **Default path:** `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md` (or use the exact path the
  user supplies). Resolve `<YYYY-MM-DD>` from environment metadata or a read-only system date
  command (never guess).
- **Collisions & existing plans:** Check the target path. List top-level `*.md` files in
  `.agents/plans/` only when locating an existing plan to update, and ignore subdirectories such
  as wave workspaces.
  - If the target path does not exist, create it.
  - If the target path already exists, read it: for the **same work**, update it in place (see
    **Updating an existing plan**); for **different work**, append `-2`, `-3`, etc. (or choose a
    disambiguating slug) so you never overwrite it.
  - If a wave ledger (`progress.md`) exists for `<plan-slug>` (the plan filename without `.md`)
    under `artifacts/<plan-slug>/`, `.artifacts/<plan-slug>/`, or `.agents/plans/<plan-slug>/`:
    treat a completed ledger as historical and proceed; if the ledger is in progress or its
    status is ambiguous, ask the user before editing the plan file.
- **Updating an existing plan:** When revising or extending the same work (or when the user asks
  to update a named plan), edit only the affected sections and waves in place. Keep the existing
  filename and date, leave unrelated sections untouched, and preserve existing `WAVE-XXX` IDs
  (append new IDs for added waves rather than renumbering). If the user asks to update a plan
  without naming a path, ask for the path or look for a matching top-level `*.md` plan in
  `.agents/plans/`. Create a new dated file only when no matching plan exists.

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

## Complexity Assessment

After reading the input and exploring the relevant code, classify the work:

- **Simple:** Fits reliably in a single focused session (even if it touches 2–4 tightly coupled
  files). Use the base plan sections only and omit `## Waves`.
- **Complex:** Spans multiple subsystems or sessions, has genuinely parallelizable tracks, or
  requires phased dependency ordering. Use the base plan sections plus `## Waves`.

Default to **Complex** whenever uncertain about single-session fit.

## Plan Structure

Use these exact `##` headings in order:

- `## Context & Goal` — Problem, feature, or refactor objective, why it matters, final
  constraints, confirmed decisions, and any explicitly marked unconfirmed assumptions.
- `## Design & Approach` — Chosen architectural decisions, module boundaries, how the approach
  fits existing conventions, and brief rationale for why it beat rejected alternatives (without
  writing out full competing designs).
- `## Affected Files` — Exact paths to create, modify, or delete, one-line role each, plus
  existing modules/helpers to reuse.
- `## Step-by-Step Changes` —
  - *Simple:* Ordered, concrete edits (functions, types, interfaces, logic) ready to execute
    without re-planning.
  - *Complex:* High-level Execution Wave sequence referencing `WAVE-XXX` IDs (keep detailed
    per-wave edit instructions inside `## Waves` only to avoid duplication and drift).
- `## Waves` *(Complex only; insert before `## Risks / Edge Cases`)* — Two parts, in order:
  1. `### Dependency & Wave Summary` table:

     ```markdown
     | Wave ID | Title | Severity | Size | Execution Wave | Blocked By | Touched Files/Subsystems |
     |---------|-------|----------|------|----------------|------------|--------------------------|
     | WAVE-001 | ... | High | S | 1 | None | `path/to/file` (Module) |
     ```

     - **Severity:** `Critical | High | Medium | Low`. Map any tracker/report label to one of
       these four levels (keep the original label in the title or context only if useful).
     - **Size:** `XS | S | M` (target one focused session; note exceptions such as mechanical renames).
     - **Execution Wave:** `1` = safe to run in parallel now; `2` = depends on Wave 1; etc.
     - **Blocked By:** `None` or comma-separated blocking `WAVE-XXX` ID(s).

  2. **Wave briefs** — one per wave, using this template:

     ```markdown
     ### [WAVE-XXX] <Concise Imperative Title>
     - **Wave:** <1 | 2 | ...> | **Blocked By:** <None | WAVE-XXX, ...>
     - **Severity:** <Critical | High | Medium | Low> | **Size:** <XS | S | M>
     - **Target Subsystem / Files:** `<path/to/file1>`, `<path/to/file2> (new)`
     - **Problem Context:** <1–3 sentences summarizing the task, bug, or refactor goal and key context — do not assume the agent has seen the full request or report.>
     - **Scope & Instructions:**
       - <Specific change 1>
       - <Specific change 2>
     - **Out of Scope (Guardrails):** <What the agent must NOT touch or refactor>
     - **Acceptance Criteria (Definition of Done):**
       - [ ] <Verifiable behavior or edge case>
       - [ ] <Exact runnable test or verification command, or manual check with expected result>
     ```

- `## Risks / Edge Cases` — Potential regressions, breaking changes, performance/compatibility
  pitfalls, non-obvious edge cases, and mitigations.
- `## Verification Plan` — Exact end-to-end test commands, build checks, manual checks, or tool
  validations with expected outcomes.

## Wave Decomposition Rules

1. **Deduplicate & Group by Root Cause / File Boundary:** Merge duplicate symptoms into one wave.
   Group changes touching the same core module or files into one sequential wave to prevent merge
   conflicts.
2. **Isolation & Right Sizing:** Keep tightly coupled changes together. Aim for 1–5 files
   (`XS–M`) per wave and one concern per wave and title; split oversized or multi-concern waves
   unless the change is a single-concern mechanical refactor or rename. Waves in the same Execution
   Wave must touch disjoint files; keep shared registries, barrel exports, routers, and
   package/config files isolated to one wave or serialized rather than edited across parallel
   waves.
3. **Dependency Mapping:** Build foundations first and map blockers bottom-up. Define shared API
   contracts in an earlier wave before parallelizing dependents. Prefer vertical slices (complete,
   testable paths) over horizontal layers. Sequence high-risk waves early so each wave leaves the
   system working, treating each Execution Wave boundary as a verification checkpoint.
4. **Verify Before Briefing:** Confirm exact file paths, symbols, existing tests, and runnable
   commands (from project docs, instruction files like `AGENTS.md`/`CLAUDE.md`, and package
   manifests) before finalizing. Never invent paths or commands.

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

Run batched grilling rounds for every plan — Simple (inline) and Complex (wave), new and updated —
before designing, and re-enter them whenever a later phase exposes a new material ambiguity. The
goal is a plan an isolated implementer can execute without guessing.

- Treat unresolved choices as a decision tree. The **frontier** is every question whose
  prerequisites are already settled.
- Ask only questions that materially affect the plan: missing reproduction steps, severity,
  expected behavior, scope, architecture, file boundaries, wave dependencies, acceptance
  criteria, or verification. Never ask facts the input, codebase, or project docs already answer;
  turn conflicts between sources into specific questions. Use sensible repo-consistent defaults
  for trivial details.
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

### Phase 3: Design & Decomposition

1. Evaluate trade-offs fitting the task type (feature: simplicity vs. performance vs.
   maintainability; bug fix: root cause vs. workaround vs. prevention; refactor: minimal change
   vs. clean architecture).
2. Ground the design in verified filenames, symbols, and conventions from Phase 1.
3. Draft the recommended approach and validate edge cases and constraints.
4. If design or wave decomposition exposes a new material ambiguity, re-enter **Phase 2** and
   update the design with the answers before proceeding.
5. If **Complex**, apply **Wave Decomposition Rules** to produce the summary table and
   self-contained wave briefs.

### Phase 4: Verification Review

Re-read critical files to verify exact signatures, types, and invariants, confirm every planned
path and command exists against the actual codebase, and check alignment with the user's request
without scope creep. Confirm every action-bearing section is free of unresolved ambiguity or
placeholders, and that every assumption the plan relies on is either a confirmed decision from
**Question Rounds** or an explicitly marked unconfirmed assumption; if anything is unresolved,
re-enter **Phase 2** before writing. For Complex plans, also confirm the plan satisfies the **Wave
Decomposition Rules** and **Plan Structure** brief template, including:

- The dependency graph is acyclic, and every `Blocked By` ID exists in
  `### Dependency & Wave Summary`.
- Each wave's `Execution Wave` number is strictly greater than all of its blockers' wave numbers.
- Every wave brief follows the template, carries all context needed to execute independently, and
  contains no unconfirmed assumptions beyond those explicitly marked.

### Phase 5: Write Final Plan

Write or update the plan file per **Plan File Info** and **Plan Structure**. Keep it concise
enough to scan quickly yet concrete enough to execute without re-planning.

### Phase 6: Hard Stop Gate (Mandatory)

Immediately after writing or updating the plan file:

1. Stop calling inspection, search, edit, subagent, shell, and web tools; the review question in
   step 3 is the only remaining call.
2. Post a short review message in chat:
   - *Simple:* saved file path + 3–5 bullet summary (include any explicitly marked assumptions or
     scope warnings).
   - *Complex:* saved file path + the `### Dependency & Wave Summary` table (leave full briefs in
     the file).
3. Ask the user once (using the question fallback in **Boundaries** if needed) whether to
   **refine the plan** or **approve it for execution**.
4. Wait for the user's response. If they choose to refine, apply the requested revisions and
   re-run this gate. If they approve, stop the plan-only turn without executing anything and offer
   a handoff to an available execution skill.
