---
name: build-plan
description: "Execute an approved implementation plan stored in `.agents/plans/` or at a user-supplied path. Plans with a `## Tasks` section run through staged task orchestration: parallel implementer subagents, per-task spec and quality reviews, fix loops, orchestrator commits, and a resumable progress log. Plans without `## Tasks` execute directly in one focused session. Use when the user invokes /build-plan, approves a plan for execution, or asks to execute, implement, or build an approved plan or task plan. Not for writing or revising plans or choosing a new implementation scope."
---

# Build Plan — Execution Mode

Build plan execution mode is active. Execute an approved implementation plan stored under
`.agents/plans/` (or a plan file the user names). Treat that plan as the approved specification:
implement it as written, do not re-plan from scratch, and run its verification steps before
finishing. Never edit the plan file itself.

How execution works depends on the plan's shape:

- **Task orchestration:** a plan with a `## Tasks` section runs through staged task orchestration.
- **Direct execution:** a plan without `## Tasks` runs directly in this session with no subagents,
  no workspace or progress log, and uncommitted changes.

## Locating the plan

Before editing any files or dispatching subagents:

1. **Plan specified:** if the user names a plan path or file, or a plan was written or discussed
   in this session, use that plan's exact path (typically
   `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md`) and re-read it to get the latest saved
   version.
2. **Fresh context, no plan specified:** list the top-level `*.md` files in `.agents/plans/`,
   ignoring subdirectories, and read the **most recent** plan, sorting by filename date and then
   modification time.
3. **No plan found:** stop and ask the user for the plan path. Suggest using the `write-plan`
   skill to create one first when it is available. Do not guess a scope or plan from scratch.

## Routing by plan shape

After reading the plan, choose exactly one path.

### Task orchestration (plan has `## Tasks`)

Before any edit or dispatch, read
`[references/task-orchestration.md](references/task-orchestration.md)` from this skill's base
directory. If the reference cannot be read, stop and tell the user the skill installation is
incomplete and show `npx skills add k-joel/agentic-coding --skill build-plan` (or copy
`skills/build-plan/` into your agent's skills directory); do not fall back to direct execution or
improvise. Use the full task-orchestration workflow in that reference. Even a plan with a single
task is dispatched to subagents because the task briefs were written for isolated contexts. Do
not shortcut them into direct execution.

### Direct execution (plan has no `## Tasks`)

Use the shared **Direct execution** workflow below.

## Direct execution

Sanity-check whether the plan can really be implemented, tested, and verified reliably in one
focused session:

- **Fits one focused session:** execute the plan directly in this session following the steps
  below.
- **Too large for one focused session:** stop and tell the user this work needs to be re-planned
  into tasks using the `write-plan` skill when it is available. Do not invent tasks or ad-hoc
  subtasks, and do not start editing.

### Preflight checks

Before the first edit:

1. Read the plan's `Context & Goal`, `Design & Approach`, `Affected Files`,
   `Step-by-Step Changes`, `Risks / Edge Cases`, and `Verification Plan` (or nearest equivalent
   headings). Check the planned steps and files for contradictions, missing requirements, and
   disagreement with the approved goal. Map equivalent sections and rule on minor gaps; if the
   goal, steps, or verification are missing, treat the plan as unusable for direct execution and
   ask the user how to proceed.
2. Confirm that the plan's steps, tests, and verification are actionable.
3. Inspect the current working tree. A **pre-existing dirty file** is a file that is modified,
   staged, or untracked before the run. Never stop because the working tree contains pre-existing
   dirty files, and never revert, stash, clean, or discard them. Before editing a file that is
   already dirty, record its baseline content and, when available, its diff (or a snapshot) in
   the session so the self-review can distinguish the plan's changes from user work; flag any
   overlap with pre-existing changes in the final report.

### Execution boundaries

- Implement, test, review, and verify directly in this session without subagents.
- Do not create a workspace or progress log.
- Follow `Step-by-Step Changes` without expanding scope or modifying unrelated files.
- Do not create, switch, or delete branches or worktrees.
- Do not stage or commit changes. Leave all changes uncommitted in the working tree for the user.

### Implementation and self-review

1. Implement the plan step by step. Write the tests required by the plan, follow TDD when the
   plan requires it, run focused tests while iterating, and run the covering suite once before
   self-review.
2. Run a self-review of the complete diff (including new and deleted files, excluding unrelated
   pre-existing changes using the recorded baselines) for spec compliance against the plan,
   correctness/quality (error handling, edge cases, YAGNI, scope discipline, existing patterns),
   and test hygiene (tests verify behavior, coverage is sufficient, output is pristine). Fix any
   issues found before reporting.
3. Resolve every confirmed spec gap, correctness defect, and test gap before finishing. Dismiss
   a review concern only with evidence or convert it into a fix; apply the decision rules when a
   finding conflicts with the plan, and leave no review concern unchecked or requirement
   unverified.
4. Run the full `Verification Plan`, comparing every result with its expected outcome. If a
   check fails, fix the failure in-session within the approved scope and re-run the affected
   checks; if a check still fails at the end, report the exact failing check and output as
   unresolved rather than claiming success.

### Final report

Report the plan path, changed files, verification commands and results, and any overlap with
pre-existing changes. Include an exhaustive **"Decisions I made"** list with each decision,
rationale, and cost-if-wrong when present, plus any residual concerns (verified out-of-scope
observations or concerns dismissed with evidence). Do not start unrelated work.

## Continuity, decisions, and stop conditions

- **Continuous execution:** run the whole plan end-to-end without stopping between steps or
  tasks. Never ask "should I continue?" or pause for progress approval.
- **Decisions, not stalls:** when an ambiguity, plan conflict, or unexpected finding appears,
  decide it using the plan's approved goal, design constraints, and acceptance criteria as the
  binding authority. Record `Decision: <decision> | <why>[ | <what it costs if wrong>]` in the
  session (and in the progress log during task orchestration) and keep going. Surface every
  decision in the final report.
- **Stop conditions:** stop and ask the user (or stop and report, where noted) only for: an
  irreversible or destructive operation; a security-sensitive action; a side effect outside the
  workspace that normally requires consent (merge, push to a shared branch, publish); a missing
  plan; a direct plan too large for one focused session or unusable because its goal, steps, or
  verification are missing; a missing or unreadable orchestration reference; a changed or
  mismatched plan/progress log; ambiguous workspace matches; no unique safe execution order; a
  resume state with no safe next action; no implementation-capable subagent for orchestrated
  execution; or a verification check still failing after the allowed fix rounds. These
  conditions, together with the preflight and verification rules in this skill and the
  orchestration reference, are the only reasons to halt a run.

## Capability fallbacks

- **Questions:** use an interactive question tool when available. Otherwise, ask concise,
  formatted Markdown questions in chat and wait for the reply.
