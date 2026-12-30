# Task Orchestration Reference

This reference extends the `build-plan` skill's `SKILL.md` and applies only when the approved
plan contains a `## Tasks` section. The main skill's continuity, decision, and stop-condition
rules apply in addition to the orchestration-specific rules below; this reference governs staged
execution.

All durable task state lives in a plan workspace, never in the plan file.

## Contents

- [Workspace and progress log](#workspace-and-progress-log)
  - [Path](#path)
  - [Layout](#layout)
  - [Progress log and resume](#progress-log-and-resume)
- [Orchestration rules](#orchestration-rules)
- [Capability fallbacks (orchestrated execution)](#capability-fallbacks-orchestrated-execution)
- [Start-up checks (orchestrated execution)](#start-up-checks-orchestrated-execution)
- [Task orchestration loop](#task-orchestration-loop)
  - [1. Prepare task briefs](#1-prepare-task-briefs)
  - [2. Dispatch implementers in parallel](#2-dispatch-implementers-in-parallel)
  - [3. Handle implementer reports](#3-handle-implementer-reports)
  - [4. Task review (per task)](#4-task-review-per-task)
  - [5. Fix loop (per task, maximum 5 fix rounds)](#5-fix-loop-per-task-maximum-5-fix-rounds)
  - [6. Complete and commit each task](#6-complete-and-commit-each-task)
- [Final whole-plan review and finish](#final-whole-plan-review-and-finish)

## Workspace and progress log

### Path

- `<plan-slug>` is the plan filename without `.md` (for example `2026-12-19-refactor-auth`).
- `<root>` is the workspace root: the git repository root in git mode and the current working
  directory in no-git mode. Resolve the paths below relative to it.
- Before creating a workspace, check `<root>/artifacts/<plan-slug>/`,
  `<root>/.artifacts/<plan-slug>/`, and `<root>/<plan-folder>/<plan-slug>/` for an existing
  workspace or progress log. Resume a unique match even when another root has higher
  new-workspace precedence. If multiple matches exist, stop and ask the user to archive, rename,
  or remove all but the intended workspace before proceeding; do not proceed while matches are
  ambiguous.
- If no workspace exists, `<workspace>` is `<workspace-root>/<plan-slug>/`, where
  `<workspace-root>` is resolved in this order:
  1. `<root>/artifacts/` if that directory already exists;
  2. otherwise `<root>/.artifacts/` if that directory already exists (if both exist, use
     `artifacts/`);
  3. otherwise `<root>/<plan-folder>/` (create `<plan-folder>/<plan-slug>/`).
- Never create `artifacts/` or `.artifacts/` just to hold the workspace. Fall back to
  `<plan-folder>/<plan-slug>/` when neither exists.

### Layout

Use the task's ID lowercased in filenames (`TASK-001` → `task-001-...`).

- `progress.md`: the durable progress log and the only artifact kept at the end.
- `task-001-brief.md`: the self-contained brief handed to that task's implementer.
- `task-001-report.md`: the implementer report, with fix reports appended to it.
- `task-001-review-package-<n>.md`: the diff package handed to the task reviewer for review
  round `n`.
- `task-001-review-report-<n>.md`: the reviewer report for review round `n`.
- `snapshots/pre-run/`: startup copies of every pre-existing dirty file, used as the pre-run
  snapshots for dirty-file diffs in final-phase packages and final review.
- `snapshots/task-001/baseline/`: pre-dispatch copies of target files used in no-git mode and
  for pre-existing dirty files.
- `snapshots/task-001/round-<n>/`: copies of the task's reviewed files after review round `n`.
  The next fix round's re-review is diffed from the previous snapshot.
- `snapshots/verification-fix/baseline/`: pre-fix copies of files the verification fixer may
  touch, used to build no-git diffs for verification-fix changes.
- `snapshots/final-fix/baseline/`: pre-final-fix copies of files the final fixer may touch, used
  in no-git mode and for touched pre-existing dirty files in git mode.
- `final-review-<base>-<head>.md` (use `final-review-baseline-current.md` in no-git mode):
  initial whole-plan review package.
- `final-review-report.md`: initial final reviewer report.
- `final-review-fix-package.md`: scoped re-review package for the final fix.
- `final-review-report-2.md`: scoped re-review report for the final fix.
- `final-fix-report.md`: final fixer report.
- `verification-fix-report.md`: final-verification fixer report.

### Progress log and resume

Create `<workspace>/progress.md` before dispatching anything. Its first line is:

`# Build progress — plan: <plan path>`

Record a deterministic content hash of the plan, including the algorithm and value, immediately
after the first line. Recompute that hash before resuming. If the plan path or hash differs, stop
and ask the user which recovery to apply, without overwriting the progress log or any task
artifacts: restore the plan to the recorded path and content hash and resume; archive, rename, or
remove the existing workspace and start a fresh run against the current plan; or point to a
different plan path. Do not continue until the user chooses one.

The progress log is the recovery map. After compaction or resume, trust the progress log and
git history over memory. Record at least:

- startup baseline (git mode or no-git mode, current branch, `START_SHA`, pre-existing dirty
  files (modified, staged, or untracked), and pre-run snapshot location);
- the preflight conflict-scan table and every decision;
- per-task implementer status and report path;
- each review outcome, every fix round, every deferred finding, every deferred minor, and every
  residual finding;
- task completion with commit range (or both uncommitted status and snapshot references in
  no-git mode);
- final verification, final review outcome, and the completion summary.

Use these progress-log line formats:

- `Decision: <decision> | <why>[ | <what it costs if wrong>]`
- `Task TASK-XXX: minor (deferred): <one-liner>`
- `Task TASK-XXX: fix round <n>/5 (<X> addressed, <Y> open; <open finding one-liners>)`
- `Task TASK-XXX: deferred finding - <finding> - Decision: <decision> | <why>[ | <what it costs if wrong>]`
- `Residual finding: <finding> - Decision: <decision> | <why>[ | <what it costs if wrong>]`
- `Task TASK-XXX: state <state> (round <n>, session <id>, artifacts <paths>)`

Record an explicit state entry in that format after every per-task transition: `pending`,
`implementing`, `implementer_reported`, `blocked`, `needs_context`, `reviewing`, `fixing`,
`re_reviewing`, `ready_to_complete`, or `complete`. Record `blocked` or `needs_context` when the
implementer reports that status, and record `implementing` again when context is supplied or a
fresh implementer is dispatched. Use `-` for absent fields and include the active review or fix
round (whichever applies), relevant artifact paths, and the child session ID when available. The
step 6 completion line is the canonical `complete` entry; it uses the step 6 format
`Task TASK-XXX: complete (...)` rather than the generic state line.

If `progress.md` already exists, its first line names this plan, and its recorded content hash
matches, resume it:

- If the progress log already records the completion summary and final status, treat the plan
  as complete: do not re-run final verification or final review and do not append a duplicate
  summary; report the recorded outcome and stop.
- Treat tasks with a step 6 `complete` entry as done and never re-dispatch them. Existing
  preflight scans and decisions stand.
- Use the newest state entry for each task, not the progress log's physical last line.
  Reconcile an active child session before dispatching anything for that task, then continue
  from the recorded stage and round.
- Preserve baseline snapshots, earlier reports, and review packages. Never overwrite them to
  restart a stage.
- If a child session cannot be resumed, use the documented fresh-implementer or fresh-reviewer
  fallback with the recorded context. If the progress log and artifacts do not identify a safe
  next action, stop and ask the user.

## Orchestration rules

- **No self-fixing during orchestrated execution:** the orchestrator never edits source code,
  tests, or config to fix findings. Delegate all fixes to implementer subagents. Orchestrator
  edits are limited to workspace artifacts and the progress log, plus git index and commit
  operations in git mode (such as `git add -N`, staging task files, and committing).
- **Subagent waiting:** use background completion reports when the host supports them. Dispatch
  parallel work together up to the host's capability limit, do local bookkeeping while subagents
  work, and reconcile reports as they arrive. Do not poll, sleep, or advance past the Stage
  barrier early.
- **Shared-tree concurrency:** parallel implementers and reviewers share one working tree.
  Implementers keep git access read-only. Keep orchestrator git index operations path-scoped,
  avoid them while an implementer is mid-write when practical, and retry transient index-lock
  failures. Scope test commands to the task where possible, and serialize tasks whose test/build
  commands share mutable resources (build outputs, caches, databases, ports, snapshots).

## Capability fallbacks (orchestrated execution)

- **Questions:** follow the main skill's question-tool fallback.
- **Subagent roles:** use an available implementation-capable role for implementers and a
  read-only review-capable role for reviewers. If no dedicated read-only reviewer role exists,
  dispatch any capable general or implementation-capable subagent with the reviewer prompt plus
  explicit read-only constraints (its report file is the only permitted persistent write, aside
  from the focused-test exception in task review). Use the host's default model inheritance
  rather than selecting a model. If no implementation-capable subagent is available, stop
  orchestrated execution before editing or creating workspace artifacts and explain that
  orchestrated execution requires subagents.
- **Dispatch limits:** dispatch all implementers in the current Stage together when supported.
  If the host caps parallel calls or running subagents, dispatch the largest permitted
  concurrent subsets and reconcile each subset before filling the next slot. Apply the same
  limit to independent reviewers.
- **Resume support:** pass a child session ID when resuming is supported. Otherwise, dispatch a
  fresh subagent with the brief, report, findings, and round context.

## Start-up checks (orchestrated execution)

**Expected task-plan layout:** a `## Tasks` section with a `### Task Dependency Summary` table
(task ID, Stage, Depends On for each task), one self-contained brief per task carrying Stage and
Depends On metadata, and closing sections after the briefs including the Verification Plan; the
plan also carries the shared context (Context & Goal, Design & Approach, Affected Files,
Risks / Edge Cases). If a `## Tasks` plan does not match this layout — for example, it lacks the
dependency summary table, brief Stage/Depends On metadata, or goal/design/verification context —
stop and ask the user how to proceed instead of guessing stages or editing files.

Before the first edit or dispatch:

1. **Detect git mode.**
   - **Git mode** (`git` works and this is a git repository): record `git branch --show-current`,
     `START_SHA` (`git rev-parse HEAD`), and pre-existing dirty files (modified, staged, or
     untracked) from `git status --porcelain` in the progress log. Never create, switch, or
     delete branches or worktrees. Stay on the current branch for the whole run.
   - **No-git mode** (`git` is missing or this is not a git repository): record that mode and
     proceed without commits. Build all review diffs from saved file snapshots (use
     `git diff --no-index` when the git binary exists even outside a repository, otherwise any
     available diff tool or a small one-off script). Leave all changes uncommitted.
2. **Pre-existing dirty files, always proceed:** never stop because the working tree contains
   pre-existing dirty files. A **pre-existing dirty file** is a file that is modified, staged, or
   untracked before the run. Never stage, commit, or revert pre-existing dirty files. If a task
   modifies a file that was already dirty, diff that task's version against its task baseline
   snapshot, leave the file uncommitted, and flag the overlap in the progress log and final
   report. Untouched pre-existing dirty files never appear in task diffs or commits.
3. **Preflight validation and conflict scan:** read the plan's `## Tasks` summary table, every
   task brief, and the closing sections after the tasks, including the plan's Verification Plan.
   Validate that task IDs are unique, every dependency reference exists, the dependency graph is
   acyclic, every dependency belongs to a strictly earlier Stage, and each brief's Stage and
   Depends On metadata matches the summary table. Write the conflict-scan table to the progress
   log:
   - one row for every pair of tasks that share a file or interface: what one produces versus
     what the other consumes, and the finding;
   - one row for every task checking its own text for self-consistency (files it creates versus
     files it later touches, tests it specifies versus code it specifies);
   - an explicit check that no two briefs in the same Stage touch the same files or rely on
     task-level test/build commands that share mutable resources (build outputs, caches,
     databases, ports, snapshots). Do not treat the shared read-only Verification Plan context
     copied into every brief as a per-task command; only each task's own acceptance checks and
     covering tests count for this check.
   Decide every discrepancy or conflict before dispatch, using the plan's approved goal, design
   constraints, and acceptance criteria as the binding authority and the plan text as their
   argument. Record the decision or a clean scan. Stop and ask the user if no unique safe
   execution order exists or every path forward is a guess.
4. **Baseline snapshots:** before any edits or dispatch, save startup copies of every
   pre-existing dirty file into `snapshots/pre-run/`; these are the pre-run snapshots used in
   final-phase and final-review diffs. Before dispatching a task, save pre-dispatch copies of its
   target files, including any pre-existing dirty content, into `snapshots/task-xxx/baseline/`
   when needed: always in no-git mode, and for any target file that is already a pre-existing
   dirty file in git mode. Preserve existing snapshots when resuming.

## Task orchestration loop

Process Stages in ascending order (`1`, `2`, ...) from the plan's
`### Task Dependency Summary` table.
**Barrier:** do not start any task in the next Stage until every task in the current Stage is
complete (review clean or all remaining findings deferred with decisions at the round cap,
committed in git mode, progress log updated). Within a Stage, tasks are independent by plan
contract and run concurrently, subject to host capability limits.

If the preflight scan ruled that two tasks in the same Stage must be serialized because their
files or mutable test/build resources overlap, follow that decision and record it.

### 1. Prepare task briefs

For each `TASK-XXX` in the current Stage, write `<workspace>/task-xxx-brief.md`. It contains the
task's full brief from the plan plus the shared plan context that binds it: Context / Goal,
Design & Approach constraints, relevant Affected Files, Risks / Edge Cases, and the Verification
Plan as read-only context. Make explicit that the implementer runs only the task's own acceptance
checks and covering tests; the orchestrator runs the full plan Verification Plan after all
Stages. The brief must stand alone so the implementer never needs the whole plan file.

### 2. Dispatch implementers in parallel

Dispatch one fresh implementation-capable subagent per task in the current Stage, following
**Capability fallbacks**. Never dispatch implementers from different Stages together.

Every implementer dispatch prompt must include:

- **Identity and source:** "Implement TASK-XXX: <title> in a shared working tree with sibling
  tasks." Point it to `<workspace>/task-xxx-brief.md` as the single source of requirements. Read
  that first, implement exactly what it specifies, and do not expand scope.
- **Shared-tree rules:** touch only this task's files; never revert, format, stash, or clean
  files belonging to other tasks or pre-existing dirty files; sibling tasks may edit disjoint
  files in the same working tree at the same time.
- **No git writes:** never run `git add`, `commit`, `stash`, `reset`, `checkout`, `switch`,
  `merge`, `rebase`, `clean`, or any other state-changing git command (read-only `git status` /
  `git diff` is fine). Never commit; the orchestrator commits.
- **No subagents:** do all work directly; never spawn helper subagents and never spawn a
  reviewer. Review is dispatched by the orchestrator after the report.
- **Work:** implement exactly the brief. Write the tests required by the brief or plan, follow
  TDD when the brief or plan requires it, run focused tests while iterating, and run the task's
  acceptance checks and covering suite once before reporting. Do not run the plan's full
  Verification Plan unless the brief explicitly requires a command as part of this task; the
  orchestrator runs the full plan Verification Plan after all Stages. Run a self-review of the
  complete diff for spec compliance against the plan, correctness/quality (error handling, edge
  cases, YAGNI, scope discipline, existing patterns), and test hygiene (tests verify behavior,
  coverage is sufficient, output is pristine). Include new and deleted files, and fix any issues
  found before reporting.
- **Escalation:** if anything is unclear before or during work, ask or stop rather than guess.
  Report `BLOCKED` or `NEEDS_CONTEXT` with specifics instead of producing uncertain work; use
  `DONE_WITH_CONCERNS` if complete but with doubts. Stop and escalate when a task requires
  architectural decisions not in the brief, seems too large, needs context that cannot be found,
  or requires restructuring the plan did not anticipate.
- **Report file:** write the detailed report to `<workspace>/task-xxx-report.md`: what was
  implemented, tests run and results (include TDD RED/GREEN evidence if required), a complete
  list of changed files (new/modified/deleted), self-review findings, and concerns. Reply with
  ONLY the short status contract: Status (`DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT`),
  files changed, one-line test summary, concerns, report path. If blocked or needing context, put
  the specifics in the final reply.
- **Later findings:** review findings arrive later from the orchestrator with their own fix
  instructions; follow them and reply with the same short contract.

### 3. Handle implementer reports

- **Implementer questions:** if an implementer asks a question before starting or mid-task,
  answer it clearly with the context it needs and let it continue.
- **`DONE`:** proceed to task review.
- **`DONE_WITH_CONCERNS`:** read the concerns. Correctness or scope concerns must be addressed
  (send back to the same implementer) before review. Observations (for example, file growth) are
  noted in the progress log and execution proceeds.
- **`NEEDS_CONTEXT`:** supply the missing context and resume the same child session when
  supported, or re-dispatch with the context included. Record it in the progress log.
- **`BLOCKED`:** assess the blocker. For a context gap, provide context and resume. For deeper
  reasoning, re-dispatch a fresh implementer with added context. For a task that is too large
  or a wrong plan, decide the correction with the plan's approved goal, design constraints, and
  acceptance criteria as the authority, record the decision, and re-dispatch carrying it. If
  every path is a guess, stop and ask the user. Never ignore an escalation or retry the same
  implementer unchanged.

### 4. Task review (per task)

As soon as a task's implementation is `DONE` (or its concerns are resolved), build its review
package and dispatch its reviewer. Reviews are read-only and may run in parallel with sibling
tasks. Do not wait for the whole Stage before reviewing a finished task.

**Review package** `<workspace>/task-xxx-review-package-<n>.md` (review round `n` starts at 1):

- Header: task ID, brief path, report path, review round, base marker (HEAD SHA in git mode), and
  the complete changed-file list.
- Include `git status --short -- <files>` and `git diff --stat` for the task's files in git mode
  (or file list in no-git mode), plus a full unified diff with context (`-U10`).
- Git mode: diff only this task's files against HEAD (`git diff -U10 HEAD -- <files>`). Include
  new files the task created (run `git add -N -- <new files>` first so they appear in the diff)
  and deletions. Never include pre-existing dirty content; if the task touched a pre-existing
  dirty file, diff that file against its task baseline snapshot. Exclude everything outside the
  task's changed-file list.
- No-git mode: unified diff from `snapshots/task-xxx/baseline/` to the task's current files;
  include new and deleted files.

**Task reviewer dispatch:** use a fresh read-only review-capable subagent per task and review
round, following **Capability fallbacks**. Give it the brief path, report path, and package path,
plus these instructions (the focused-test exception below is the sole read-only exception):

- Read the package once; its context lines are the changed files. Do not crawl the codebase;
  inspect code outside the diff only to evaluate a named concrete risk (cross-cutting contract,
  call sites, shared state) and state what was checked. Do not re-run git commands.
- Review two axes. **Spec compliance:** compare the diff against the task brief for missing
  requirements, extra or over-engineered work, and misunderstood behavior. If a requirement
  cannot be verified from the diff alone (it lives in unchanged code or spans tasks), report it
  as `⚠️ Cannot verify from diff` with what the orchestrator should check. Do not broaden the
  search. **Code quality:** separation of concerns, error handling, duplication versus premature
  abstraction, edge cases, tests verifying real behavior and covering edge cases, structure (one
  clear responsibility, decomposition, following the plan's file layout, file growth from this
  change only). Do not flag pre-existing size.
- Treat the implementer report as unverified claims; verify against the diff. Rationale never
  downgrades severity. Tests were already run, so do not re-run the suite. Running a single
  focused test is the only exception to read-only: do it only if reading code raises a specific
  doubt the reported run does not answer, and do not intentionally modify tracked files. Warnings
  or noise in reported test output are findings. If reported evidence is missing or truncated,
  report that as a gap.
- Severity calibration: `Critical` means a security exposure, data loss, or a defect that makes
  the plan unusable. `Important` means the task cannot be trusted until fixed (incorrect or
  fragile behavior, missed requirement, maintainability damage worth blocking, verbatim
  duplication of logic, swallowed errors, tests that assert nothing). Coverage and polish are
  `Minor`. If the plan or brief explicitly mandates something this rubric treats as a defect,
  report it as `Important`, labeled `plan-mandated`. Acknowledge strengths specifically. Give
  `file:line` evidence for every finding and for any check that would otherwise receive a bare
  "yes".
- Write the full report to `<workspace>/task-xxx-review-report-<n>.md`; this workspace report
  file is the only permitted persistent write (aside from incidental artifacts from the
  focused-test exception, which must not modify tracked files). Do not modify source files, the
  index, HEAD, or branches.
  Report format: `### Spec Compliance` (`✅ Spec compliant` or `❌ Issues found: ...`, plus any
  `⚠️` items), `### Strengths`, `### Issues` with `Critical` / `Important` / `Minor` subsections
  (file:line, what is wrong, why it matters, how to fix), `### Assessment` (`Task quality:
  Approved | Needs fixes` — use `Needs fixes` only when at least one Critical/Important finding
  or a spec issue exists; Minor-only findings use `Approved` — plus 1-2 sentences of reasoning).
  Reply with a short message: spec verdict, task-quality verdict, and each
  Critical/Important/⚠️ item in one line.

**Act on the verdict:**

- Spec ✅ and quality Approved are clean only after the orchestrator has checked every ⚠️ item
  and either dismissed it with evidence or converted it into a finding and resolved it. Then go
  to step 6.
- Spec ❌, any Critical or Important finding, or a ⚠️ item confirmed as a real gap enters the
  fix loop (step 5). Resolve ⚠️ items directly using the plan and cross-task context. Never
  mark a task clean while a ⚠️ item remains unchecked.
- Minor findings: record each one with the deferred-minor format from **Progress log and
  resume**. Minor findings never enter the fix loop; the final review triages them.
- Finding labeled `plan-mandated` or conflicting with the plan text: decide on it directly (the
  plan's approved goal, design constraints, and acceptance criteria are the binding authority),
  record the `Decision:`, and either act on it or record why the code stands. Do not dismiss it
  just because the plan mandates it, and never dispatch a fix contradicting the plan without a
  recorded decision.

### 5. Fix loop (per task, maximum 5 fix rounds)

Each fix round is one fix dispatch plus one scoped re-review. After every review round (including
review round 1), save copies of the task's reviewed files into
`snapshots/task-xxx/round-<n>/` so the next fix round's re-review can be diffed from the last
reviewed state. Deleted files are absent from the snapshot.

- **Fix rounds 1-3:** resume that task's original implementer via its session ID when supported,
  sending the open findings verbatim. Its context is intact. If the session cannot be resumed,
  dispatch a fresh implementer with the brief path, report path, and findings.
- **Fix rounds 4-5:** dispatch a fresh implementer with the brief path, report path, all open
  findings, and: "A prior implementer attempted this task through fix rounds 1-3; take ownership
  now. Read the report file for what was tried."
- **Every fix round:** name the covering test files in the fix message; the implementer fixes
  only this task's files, re-runs the tests covering the amended code, appends its fix report
  (what changed, tests, command, output) to the same report file, and returns the short status
  contract. Do not re-review until the fix report contains the covering tests, command, and
  output. Implementers still never commit or touch git state.
- **Scoped re-review:** build a diff package from `snapshots/task-xxx/round-<n>/` to the task's
  current files, where `<n>` is the fix-round number; this re-review is review round `<n+1>`.
  Dispatch a fresh read-only review-capable subagent with the brief, report file, prior findings,
  diff package, and report path `<workspace>/task-xxx-review-report-<n+1>.md` (the only permitted
  persistent write, subject to the focused-test exception). It must verdict each finding
  `ADDRESSED` or `NOT ADDRESSED` with `file:line` evidence (an attempted fix is not addressed
  while the defect remains), flag new breakage in the fix diff only with severity and
  `file:line`, list out-of-scope observations as non-blocking, and give a round verdict (`All
  findings addressed, no new Critical/Important breakage` or `Findings remain open`). Follow the
  same test-run limits as task review. Go to step 6 when the round verdict is clean.
- **Progress log after each fix round:** record the addressed and open counts plus open finding
  summaries using the fix-round format from **Progress log and resume**.
- Out-of-scope observations from the re-review become `minor (deferred)` progress-log lines and
  never extend the loop. New Critical/Important breakage in the fix diff joins the open findings.
- **Fix-round limit at fix round 5:** if findings remain open after fix round 5's re-review
  (review round 6), stop dispatching for this task and adjudicate each open finding directly:
  - reviewer wrong or the point is contestable → defer the finding, recording why the code
    stands;
  - real but nothing downstream builds on it → defer it as real and deferred;
  - real and load-bearing (a later task builds on it, or it reveals a plan defect) → decide the
    smallest change that unblocks and carry it into the next dependent task's dispatch; when
    there is no next dependent task, record it as a residual finding using the residual-finding
    format from **Progress log and resume** for final-review triage.
  - Progress log: record each deferred finding with the deferred-finding format from **Progress
    log and resume**. Adjudicate only at the cap and never silently discard a finding.

### 6. Complete and commit each task

When a task is clean, or all remaining findings are deferred with decisions at the round cap:

- **Git mode:** stage and commit only this task's changed files (new, modified, deleted),
  excluding pre-existing dirty files (for example `git add -A -- <task files>` then
  `git commit -m "task-xxx: <imperative title>" -- <task files>`). Never run unscoped
  `git add -A` or `git add .`; always pass the task's pathspec, and never commit another task's
  files.
- **No-git mode:** leave all changes uncommitted and record the uncommitted status.
- **Progress log:** use `Task TASK-XXX: complete (commits <a7>..<b7>, review clean)` or
  `Task TASK-XXX: complete (commits <a7>..<b7>, <K> deferred)`. In no-git mode, use
  `Task TASK-XXX: complete (uncommitted, review clean)` or
  `Task TASK-XXX: complete (uncommitted, <K> deferred)`.
- If a changed file was left uncommitted because it was already a pre-existing dirty file, note
  that file and its baseline snapshot in the progress log and final report.

## Final whole-plan review and finish

After every Stage is complete:

1. **Run the plan's final verification.** Read the sections after the task briefs (including the
   plan's Verification Plan) and run every check they name, comparing every result with its
   expected outcome. If a check fails, dispatch a fresh implementation-capable subagent with the
   full failure details and the same implementer rules, directing its report to
   `<workspace>/verification-fix-report.md` (append on later attempts). Before dispatch in no-git
   mode, save pre-fix copies of the target files it may touch to
   `snapshots/verification-fix/baseline/` (preserve existing snapshots). In git mode the
   orchestrator commits its changed files as a separate fix commit, excluding pre-existing dirty
   files; any touched pre-existing dirty file stays uncommitted and is diffed against its pre-run
   snapshot in `snapshots/pre-run/`. Record the verification and commit in the progress log and
   re-run the failed check. Allow up to 3 final-verification fix rounds. If a check still fails
   after the third round, append the failure and attempts to `progress.md` with a
   blocking-failure status, skip the final review and scratch-artifact cleanup (keep artifacts for
   diagnosis), report every recorded decision plus the blocking failure in the final message, and
   stop.
2. **Build the final review package** `<workspace>/final-review-<base>-<head>.md`: plan path and
   whole-plan context, the Verification Plan, the task summary, and a diff package containing
   the commit list, stat, and full `-U10` diff from `START_SHA` to HEAD in git mode. Append
   snapshot diffs for every task- or verification-fix-owned change left uncommitted, diffing each
   touched pre-existing dirty file against its pre-run snapshot in `snapshots/pre-run/` so
   unrelated pre-existing content is excluded. In no-git mode, diff each task-touched file from
   its earliest baseline snapshot across all tasks to its current state, and diff every other
   file changed by a verification fix from `snapshots/verification-fix/baseline/` to its current
   state, including new and deleted files. Append the progress log's deferred-minor lines and
   deferred findings with their decisions so the final reviewer can triage which must be fixed.
3. **Dispatch the final reviewer:** use one fresh read-only review-capable subagent following
   **Capability fallbacks**, with the same review axes, calibration, evidence, and focused-test
   rules as task review, broadened to the whole plan: plan compliance, cross-task integration,
   code quality, verification coverage, and triage of deferred minors and deferred findings. It
   writes `<workspace>/final-review-report.md` and returns the spec verdict, quality verdict, and
   findings in severity order.
4. **Findings:** if the final review reports findings that require fixing (spec gaps,
   Critical/Important, or deferred minors it judges must-fix), dispatch **one** fresh
   implementation-capable subagent with the complete findings list, never one fixer per finding.
   It follows the same implementer rules, except it writes its report to
   `<workspace>/final-fix-report.md`. Before dispatch, record the pre-fix state: in git mode
   record `FIX_BASE` (`git rev-parse HEAD`) and save copies of any pre-existing dirty files the
   final fixer may touch to `snapshots/final-fix/baseline/`; in no-git mode save copies of the
   files it may touch to `snapshots/final-fix/baseline/`. In git mode the orchestrator commits
   its changed files as `final-fix: <summary>` (excluding pre-existing dirty files) and records
   the commit in the progress log. Then build the single scoped re-review package
   `<workspace>/final-review-fix-package.md` with a `-U10` diff from `FIX_BASE` to HEAD in git
   mode (excluding pre-existing dirty files, except diffing any touched pre-existing dirty file
   against its pre-fix copy in `snapshots/final-fix/baseline/`) or from
   `snapshots/final-fix/baseline/` to the current files in no-git mode, including new and
   deleted files, and append the commit list and stat. Dispatch exactly **one** fresh read-only
   review-capable subagent with the plan path, complete findings list, `final-fix-report.md`, and
   that package. It writes `<workspace>/final-review-report-2.md` and uses the scoped re-review
   rules (verdict each finding, flag new breakage in the fix diff, round verdict), reading the
   plan instead of a task brief. For every residual finding (anything not addressed or new
   breakage that remains), record
   `Residual finding: <finding> - Decision: <decision> | <why>[ | <what it costs if wrong>]` in
   the progress log and surface it in the final report. There is no second fix stage, and
   nothing is silently dropped.
5. **Surface and close:**
   - Collect every progress-log line containing `Decision:` (preflight, deferred findings,
     round-limit adjudications, residual decisions) in the order made into
     **"Decisions I made"**. Include the recorded cost-if-wrong when present. Collect every
     `minor (deferred)` line under **"Follow Ups"**. Collect every `deferred finding` line under
     **"Deferred findings"**. Collect every `Residual finding:` line under **"Residual
     findings"**. All lists must be exhaustive.
   - Append a completion summary to `<workspace>/progress.md`: final status, per-task completion
     and commit SHAs (or uncommitted status), verification commands and results, final review
     outcome, and counts of decisions, Follow Ups, deferred findings, and residual findings.
   - Delete the scratch artifacts created by this plan's execution, including earlier resumed
     attempts (briefs, reports, snapshots, review packages, review reports). Keep only
     `progress.md` and leave anything not created by this plan's execution alone.
   - Final chat message: concise summary with the plan path and workspace progress-log path,
     current branch and per-task status/commits (git mode), verification results,
     **"Decisions I made"**, **"Follow Ups"**, **"Deferred findings"**, and **"Residual
     findings"**. Do not start unrelated work.
