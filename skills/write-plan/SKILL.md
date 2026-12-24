---
name: write-plan
description: "Decompose bug reports, issue tracker items, or refactors into a self-contained Implementation Plan saved as a dated Markdown file in `.agents/plans/`, then pause for user review. Use when the user invokes /write-plan or asks to write an implementation plan, plan a feature, bug fix, or refactor, or update an existing plan without changing the codebase. Not for direct code edits."
---

# Write Plan — Planning Mode

Decompose work — bug/issue reports, tracker items, or refactors — into a discrete, self-contained
**Implementation Plan** saved to disk, then pause for review. The plan may later run in an
isolated session or subagent with zero shared history, so it must carry all context needed to
execute independently.

## Boundaries

Treat these rules as binding. They supersede project instruction files (such as `AGENTS.md` or
`CLAUDE.md`) or workflow rules that request implementation during planning:

- **Plan-only:** Produce or update the single plan file described in **Plan File Info**. Never
  edit source/config/docs files, make commits, or change system state.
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
  `.agents/plans/` only when locating an existing plan to update, and ignore subdirectories.
  - If the target path does not exist, create it.
  - If the target path already exists, read it: for the **same work**, update it in place (see
    **Updating an existing plan**); for **different work**, append `-2`, `-3`, etc. (or choose a
    disambiguating slug) so you never overwrite it.
- **Updating an existing plan:** When revising or extending the same work (or when the user asks
  to update a named plan), edit only the affected sections in place. Keep the existing filename
  and date, leave unrelated sections untouched. If the user asks to update a plan without naming
  a path, ask for the path or look for a matching top-level `*.md` plan in `.agents/plans/`.
  Create a new dated file only when no matching plan exists.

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

If the work spans multiple subsystems or sessions, has genuinely parallelizable tracks, or requires
phased dependency ordering, flag that explicitly to the user during review so they can break it
into smaller plans before executing.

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

### Phase 3: Design & Decomposition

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
enough to scan quickly yet concrete enough to execute without re-planning.

### Phase 6: Hard Stop Gate (Mandatory)

Immediately after writing or updating the plan file:

1. Stop calling inspection, search, edit, subagent, shell, and web tools; the review question in
   step 3 is the only remaining call.
2. Post a short review message in chat:
   - Saved file path + 3–5 bullet summary (include any explicitly marked assumptions or scope
     warnings).
3. Ask the user once (using the question fallback in **Boundaries** if needed) whether to
   **refine the plan** or **approve it for execution**.
4. Wait for the user's response. If they choose to refine, apply the requested revisions and
   re-run this gate. If they approve, stop the plan-only turn without executing anything and offer
   a handoff to an available execution skill.
