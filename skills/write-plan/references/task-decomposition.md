# Task Decomposition Reference

This reference is loaded from `write-plan/SKILL.md` Phase 7 when an approved direct plan is
judged complex, or in Phase 5 when updating an existing plan that already contains `## Tasks`.
The main skill's plan-only boundaries, question-round rules, and decision recording still apply.
This reference defines the task plan contract consumed by `build-plan`.

## Pre-rewrite checks

1. Re-read the approved plan file and retain its exact approved direct content in the session as
   `PRE_DECOMPOSITION_PLAN` as the baseline for `Keep direct plan` restoration.
2. Check for an existing progress log before editing. For `<plan-slug>` (the plan filename
   without `.md`), define `<root>` as the workspace root: the git repository root in git mode or
   the current working directory in no-git mode (matching build-plan). Check
   `<root>/artifacts/<plan-slug>/`, `<root>/.artifacts/<plan-slug>/`, and
   `<root>/.agents/plans/<plan-slug>/` for `progress.md`; if multiple matches exist, stop and ask
   the user which workspace to inspect. A completed progress log is one that records the
   completion summary and final status; it is historical and may proceed, while an in-progress or
   ambiguous log requires asking the user before editing the plan file. Before editing a plan
   whose workspace has a completed progress log, tell the user the plan content hash will no
   longer match and require archiving, renaming, or removing the old workspace (or explicit
   confirmation to proceed and resolve the mismatch during execution). Never overwrite the
   progress log.
3. If decomposition exposes a material ambiguity (shared-file ownership, task ordering, split
   boundary, or a path/command that cannot be verified), ask a short question round with the
   interactive question tool (or the skill's question fallback) before writing. Record confirmed
   answers in `## Context & Goal` or `## Design & Approach`.

## Task plan structure

Keep the standard plan headings `## Context & Goal`, `## Design & Approach`, `## Affected Files`,
`## Step-by-Step Changes`, `## Risks / Edge Cases`, and `## Verification Plan` in order. Insert
`## Tasks` between `## Step-by-Step Changes` and `## Risks / Edge Cases`.

- `## Step-by-Step Changes` becomes a high-level ordered Stage sequence referencing `TASK-XXX`
  IDs (for example, `1. **Stage 1** - TASK-001 (setup guide) and TASK-003 (vendor tools and
  assets) run in parallel.`). Keep detailed per-task edit instructions only inside `## Tasks` to
  avoid duplication and drift.
- `## Tasks` has two parts in order: the `### Task Dependency Summary` table, then one brief per
  task.

### Task Dependency Summary

Use this table:

```markdown
| Task ID | Title | Severity | Size | Stage | Depends On | Files/Subsystems |
|---------|-------|----------|------|-------|------------|------------------|
| TASK-001 | ... | High | S | 1 | None | `path/to/file` (Module) |
```

- **Task ID:** unique zero-padded `TASK-XXX` identifier.
- **Severity:** `Critical | High | Medium | Low` task priority (distinct from review finding
  severity). Map any tracker/report label to one of these four levels (keep the original label
  in the title or context only if useful).
- **Size:** `XS | S | M` (target one focused session; note exceptions such as mechanical
  renames).
- **Stage:** `1` = safe to run in parallel now (disjoint files and non-conflicting test/build
  resources); `2` = depends on Stage 1; etc.
- **Depends On:** `None` or comma-separated blocking `TASK-XXX` ID(s).

Following the summary table, write one brief per task directly under `## Tasks` using this exact
template:

```markdown
### [TASK-XXX] <Concise Imperative Title>
- **Stage:** <1 | 2 | ...> | **Depends On:** <None | TASK-XXX, ...>
- **Severity:** <Critical | High | Medium | Low> | **Size:** <XS | S | M>
- **Files/Subsystems:** `<path/to/file1>`, `<path/to/file2> (new)`
- **Problem Context:** <1-3 sentences summarizing the task, bug, or refactor goal and key context - do not assume the agent has seen the full request or report.>
- **Scope & Instructions:**
  - <Specific change 1>
  - <Specific change 2>
- **Out of Scope (Guardrails):** <What the agent must NOT touch or refactor>
- **Acceptance Criteria (Definition of Done):**
  - [ ] <Verifiable behavior or edge case>
  - [ ] <Exact runnable test or verification command, or manual check with expected result>
```

### Rewrite rules

- Move every approved concrete edit, requirement, edge case, and verification command from
  `Step-by-Step Changes` into the task briefs. Do not drop or compress away requirements.
- Preserve `Context & Goal`, `Design & Approach`, `Affected Files`, `Risks / Edge Cases`, and
  `Verification Plan`.
- **Verified paths and commands:** use only exact file paths, symbols, tests, and runnable
  commands already in the approved plan or confirmed against project docs, instruction files
  (such as `AGENTS.md` or `CLAUDE.md`), package manifests, or the codebase. Never invent a path,
  symbol, test, or command.
- Each brief must stand alone so an isolated implementer never needs the whole plan file.

## Task decomposition rules

1. **Deduplicate and group by root cause / file boundary:** merge duplicate symptoms into one
   task. Group changes touching the same core module or files into one sequential task to
   prevent merge conflicts.
2. **Isolation and right sizing:** keep tightly coupled changes together. Aim for 1-5 files
   (`XS-M`) per task and one concern per task and title; split oversized or multi-concern tasks
   unless the change is a single-concern mechanical refactor or rename. Tasks in the same Stage
   must touch disjoint files and avoid test/build commands that share mutable resources (build
   outputs, caches, databases, ports, snapshots); keep shared registries, barrel exports,
   routers, and package/config files isolated to one task or serialized rather than edited
   across parallel tasks. If unavoidable resource conflicts remain, expect build-plan preflight
   to serialize those tasks.
3. **Dependency mapping:** build foundations first and map dependencies bottom-up. Define shared
   API contracts in an earlier task before parallelizing dependents. Prefer vertical slices
   (complete, testable paths) over horizontal layers. Sequence high-risk tasks early so each
   task leaves the system working; each task's acceptance criteria and covering tests must pass
   before its Stage can complete, while build-plan runs the full Verification Plan after all
   Stages.
4. **Verify before briefing:** confirm exact file paths, symbols, existing tests, and runnable
   commands before finalizing, following **Verified paths and commands** in **Rewrite rules**.

## Validation before re-approval

Before presenting the rewritten task plan for re-approval, confirm:

- Every `TASK-XXX` ID is unique and every `Depends On` ID exists in the summary table.
- The dependency graph is acyclic, and every dependency's Stage number is strictly less than
  the task's Stage number.
- The Stage sequence in `## Step-by-Step Changes` references the same Stages and `TASK-XXX` IDs
  as the summary table, with no missing, extra, or cross-Stage task references.
- Every summary-table task has exactly one matching brief and no orphan briefs exist; each
  brief's ID, title, `Severity`, `Size`, `Stage`, `Depends On`, and file/subsystem values match
  its summary row.
- No two tasks in the same Stage touch the same files or rely on test/build commands that share
  mutable resources.
- Every brief follows the template, carries all context needed to execute independently, and
  contains no unconfirmed assumptions beyond explicitly marked ones.
- The exact heading `## Tasks` exists between `## Step-by-Step Changes` and
  `## Risks / Edge Cases`; all standard plan headings are preserved.
- Every approved requirement and verification command is represented; paths and commands
  satisfy **Verified paths and commands** in **Rewrite rules**.
- Any confirmed decomposition decisions from a question round are recorded in the plan.

After validation, return to the `write-plan` Phase 7 re-approval gate.

## Updating an existing task plan

If the target plan already has `## Tasks`, preserve the task-plan structure and existing
`TASK-XXX` IDs. Never renumber existing IDs or reuse IDs left by removed tasks; append new IDs
using the next zero-padded sequential number after the highest existing ID (for example,
`TASK-004` → new `TASK-005`). Before editing, perform the progress-log check and stale-log
handling in **Pre-rewrite checks** step 2. Update the summary table, briefs, Stage sequence, and
revalidate. Preserve the existing filename, date, and unrelated sections. If `write-plan` Phase 5
encounters an existing task plan, it must read this reference before writing; Phase 7 validates
it after approval instead of converting it.
