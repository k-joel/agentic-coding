---
name: build-waves-plan
description: "Wave execution mode that builds an approved plan from .agents/plans/ by dispatching each Execution Wave to parallel implementer subagents with per-wave review, fix loops, coordinator commits, and a durable progress ledger. Use when the user invokes /build-waves-plan or approves a wave plan for execution."
argument-hint: "[plan path]"
---

# Build Waves Plan — Wave Execution Mode

Act in build-waves-plan execution mode. Execute an approved plan stored under `.agents/plans/`
(or a plan file the user names). Treat that plan as the approved specification: implement it as
written, do not re-plan from scratch, and run its verification steps before finishing. Never
edit the plan file itself.

How execution works depends on the plan's shape:

- **Wave execution (plan has `## Waves`):** act as the coordinator. Dispatch each `WAVE-XXX` brief inside an Execution Wave to fresh subagents in parallel, run an independent task review and fix loop per wave, commit each wave's files when clean, then run a final whole-plan review. Never implement source changes during wave execution; subagents do all source edits.
- **Inline execution (no `## Waves`, fits one session):** execute the plan directly in this session with no subagents, no workspace or ledger, and leave the changes uncommitted.

## Locating the Plan

Before editing any files or dispatching subagents:

1. **Plan specified:** if the user names a plan path or file, or a plan was written or discussed in this session, use that exact `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md` (or the given path) and re-read it to get the latest saved version.
2. **Fresh context, no plan specified:** list the top-level `*.md` files in `.agents/plans/` (ignore subdirectories such as wave workspaces) and read the **most recent** plan — sort by filename date, then modification time.
3. **No plan found:** stop and prompt the user via the `question` tool for the plan path, and suggest using the `write-waves-plan` skill to create a wave plan first. Do not guess a scope or plan from scratch.

## Routing by Plan Shape

After reading the plan, choose exactly one path.

### Wave execution (plan has `## Waves`)

Use the full wave workflow below. Even a plan with a single wave is dispatched to subagents — the wave briefs were written for isolated contexts, so do not shortcut them inline.

### Inline execution (plan has no `## Waves`)

Sanity-check whether the plan can really be implemented, tested, and verified reliably in one focused session:

- **Fits one session:** execute the plan directly yourself, following `Step-by-Step Changes` and running the full `Verification Plan`. Do not dispatch subagents, do not create a workspace or ledger, do not create or switch branches or worktrees, and do not commit — leave the changes in the working tree for the user. Never stop for pre-existing uncommitted changes and never revert them. Report a concise summary of the changes and verification results.
- **Too large for one session:** stop and tell the user this work needs to be re-planned into waves with the `write-waves-plan` skill. Do not invent waves or ad-hoc subtasks yourself, and do not start editing.

## Workspace and Ledger (Wave Execution)

All durable wave state lives in a plan workspace, never in the plan file.

### Path

- `<plan-slug>` is the plan filename without `.md` (for example `2026-12-19-refactor-auth`).
- `<workspace>` is `<root>/<plan-slug>/`, where `<root>` is resolved in this order:
  1. repo-root `artifacts/` if that directory already exists;
  2. otherwise repo-root `.artifacts/` if that directory already exists (if both exist, use `artifacts/`);
  3. otherwise `.agents/plans/` (create `.agents/plans/<plan-slug>/`).
- Never create `artifacts/` or `.artifacts/` just to hold the workspace; fall back to `.agents/plans/<plan-slug>/` when neither exists.

### Layout

Use the wave's ID lowercased in filenames (`WAVE-001` → `wave-001-...`).

- `progress.md` — the durable ledger (the only artifact kept at the end).
- `wave-001-brief.md` — self-contained brief handed to that wave's implementer.
- `wave-001-report.md` — implementer report; fix reports are appended to it.
- `wave-001-review-package-<n>.md` — diff package handed to the wave reviewer for review round `n`.
- `wave-001-review-report-<n>.md` — reviewer report for round `n`.
- `snapshots/wave-001/baseline/` — pre-dispatch copies of target files (used in no-git mode and for pre-existing dirty files).
- `snapshots/wave-001/round-<n>/` — copies of the wave's reviewed files after review round `n` (the next round's fix re-review is diffed from the previous snapshot).
- `final-review-<base>-<head>.md` (use `final-review-baseline-current.md` in no-git mode), `final-review-report.md`, `final-review-package-<n>.md`, `final-fix-report.md` — final whole-plan review artifacts.

### Ledger and Resume

Create `<workspace>/progress.md` before dispatching anything. Its first line is:

`# Build Waves ledger — plan: <plan path>`

The ledger is your recovery map; after compaction or resume, trust the ledger and git history over your memory. Record at least:

- startup baseline (git mode or no-git mode, current branch, `START_SHA`, pre-existing dirty files);
- the preflight conflict-scan table and every ruling;
- per-wave implementer status and report path;
- each review outcome, every fix round, every parked finding, and every deferred minor;
- wave completion with commit range (or both uncommitted status and snapshot references in no-git mode);
- final verification, final review outcome, and the completion summary.

Use these ledger line formats:

- `Ruling: <what you decided> — <why> — <what it costs if wrong>`
- `Wave WAVE-XXX: minor (deferred): <one-liner>`
- `Wave WAVE-XXX: fix round R/5 (<X> addressed, <Y> open — <open finding one-liners>)`
- `Wave WAVE-XXX: parked — <finding> — Ruling: <why the code stands / deferred>`
- `Wave WAVE-XXX: complete (commits <a7>..<b7>, review clean)` or `(..., <K> parked)`; in no-git mode use `Wave WAVE-XXX: complete (uncommitted, review clean)`.

If `progress.md` already exists:

- If its first line names this plan, **resume**: waves with a `complete` line are done and must not be re-dispatched; a wave whose last line is a fix round resumes at the next round; the existing preflight scan and rulings stand.
- If its first line names a different plan, do not overwrite it — stop and ask the user via `question`.

## Continuity, Rulings, and Hard Stops

- **Continuous execution:** run the whole plan end-to-end without stopping between waves or Execution Waves. Never ask "should I continue?" or pause for progress approval.
- **Rulings, not stalls:** when an ambiguity, plan conflict, or unexpected finding appears, decide it yourself using the plan's spec and acceptance criteria as the binding authority, record `Ruling: <what you decided> — <why> — <what it costs if wrong>` in the ledger, and keep going. Surface every ruling in the final report.
- **Hard stops — use the `question` tool and wait only for these:** an irreversible or destructive operation; a security-sensitive action; a side effect outside the workspace that normally requires consent (merge, push to a shared branch, publish); a plan so broken that every path forward is a guess; or a missing/mismatched plan or ledger as described above. Nothing else stops a run.
- **No self-fixing during wave execution:** the coordinator never edits source code, tests, or config to fix findings. Delegate all fixes to implementer subagents. Coordinator edits are limited to workspace artifacts and the ledger (plus git commit operations in git mode).
- **Subagent waiting:** subagents run in background and report when idle. Dispatch parallel waves together (multiple `subagent` calls in one message), do local bookkeeping while they work (prepare briefs, update the ledger), and reconcile reports as they arrive. Do not poll, sleep, or advance past the Execution Wave barrier early.

## Start-Up Checks (Wave Execution)

Before the first edit or dispatch:

1. **Detect git mode.**
   - **Git mode** (`git` works and this is a git repository): record `git branch --show-current`, `START_SHA` (`git rev-parse HEAD`), and pre-existing dirty/untracked paths (`git status --porcelain`) in the ledger. Never create, switch, or delete branches or worktrees — stay on the current branch for the whole run.
   - **No-git mode** (`git` is missing or this is not a git repository): record that mode and proceed without commits. Build all review diffs from saved file snapshots (use `git diff --no-index` when the git binary exists even outside a repository, otherwise any available diff tool or a small one-off script). Leave all changes uncommitted.
2. **Pre-existing dirty tree — always proceed.** Never stop because the tree has uncommitted changes. Never stage, commit, or revert pre-existing dirty files. If a wave modifies a file that was already dirty, diff that wave's version against a pre-run snapshot of the file, leave the file uncommitted, and flag the overlap in the ledger and final report. Untouched pre-existing dirty files never appear in wave diffs or commits.
3. **Preflight conflict scan.** Read the plan's `## Waves` summary table, every wave brief, and the closing sections after the waves (including the plan's Verification Plan). Write the scan table to the ledger:
   - one row for every pair of waves that share a file or interface: what one produces vs what the other consumes, and what you found;
   - one row for every wave checking its own text for self-consistency (files it creates vs files it later touches, tests it specifies vs code it specifies);
   - an explicit check that no two briefs in the same Execution Wave touch the same files.
   Rule on every conflict before dispatch (spec/acceptance criteria is the binding authority; the plan text is its argument) and record the ruling. Note a clean scan. If the plan is so broken that every path forward is a guess, stop and ask the user via `question`.
4. **Baseline snapshots.** Before dispatching a wave, save pre-dispatch copies of its target files (including any pre-existing dirty content) into `snapshots/wave-001/baseline/` when needed: always in no-git mode, and for any target file that is already dirty in git mode.

## Wave Execution Loop

Process Execution Waves in ascending order (`1`, `2`, ...) from the plan's Dependency & Wave Summary table. **Barrier:** do not start any wave in the next Execution Wave until every wave in the current Execution Wave is complete (review clean or all remaining findings parked with rulings at the round cap, committed in git mode, ledger updated). Within an Execution Wave, waves are independent by plan contract and run concurrently.

If the preflight scan ruled that two waves in the same Execution Wave must be serialized because their files overlap, follow that ruling and ledger it.

### 1. Prepare Wave Briefs

For each `WAVE-XXX` in the current Execution Wave, write `<workspace>/wave-XXX-brief.md`. It contains the wave's full brief from the plan plus the shared plan context that binds it: Context / Goal, Design & Approach constraints, relevant Affected Files, Risks / Edge Cases, and Verification Plan commands. The brief must stand alone so the implementer never needs the whole plan file.

### 2. Dispatch Implementers in Parallel

Dispatch one fresh `general` subagent per wave in the current Execution Wave, all in one message (multiple `subagent` calls) so they run concurrently. Never pass a `model` argument — subagents inherit this session's model. Never dispatch implementers from different Execution Waves together.

Every implementer dispatch prompt must include:

- **Identity and source:** "You are implementing WAVE-XXX: <title> in a shared working tree with sibling waves." Point it to `<workspace>/wave-XXX-brief.md` as the single source of requirements — read that first, implement exactly what it specifies, and do not expand scope.
- **Shared-tree rules:** touch only this wave's files; never revert, format, stash, or clean files belonging to other waves or pre-existing changes; sibling waves are editing disjoint files in the same working tree at the same time.
- **No git writes:** never run `git add`, `commit`, `stash`, `reset`, `checkout`, `switch`, `merge`, `rebase`, `clean`, or any other state-changing git command (read-only `git status` / `git diff` is fine). Never commit; the coordinator commits.
- **No subagents:** do all work yourself; never spawn helper subagents and never spawn a reviewer. Review is dispatched by the coordinator after your report.
- **Work:** implement exactly the brief; write tests (follow TDD when the brief or plan requires it); run the focused tests while iterating and the covering suite once before reporting; run a self-review of your diff for completeness, quality, discipline (YAGNI, only requested changes, existing patterns), and test hygiene (tests verify behavior, comprehensive, pristine output). Fix issues you find before reporting.
- **Escalation:** if anything is unclear before or during work, ask or stop rather than guess. Report `BLOCKED` or `NEEDS_CONTEXT` with specifics instead of producing uncertain work; use `DONE_WITH_CONCERNS` if complete but with doubts. Stop and escalate when a task requires architectural decisions not in the brief, seems too large, needs context you cannot find, or requires restructuring the plan did not anticipate.
- **Report file:** write the detailed report to `<workspace>/wave-XXX-report.md`: what you implemented, tests run and results (include TDD RED/GREEN evidence if required), a complete list of changed files (new/modified/deleted), self-review findings, and concerns. Reply with ONLY the short status contract: Status (`DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT`), files changed, one-line test summary, concerns, report path. If blocked or needing context, put the specifics in the final reply.
- **After review findings:** you will be resumed with findings. Fix them, re-run the tests covering the amended code, append a fix report (what changed, tests, command, output) to the same report file, and reply with the same short contract. Do not amend unrelated code.

### 3. Handle Implementer Reports

- **Implementer questions:** if an implementer asks a question before starting or mid-task, answer it clearly with the context it needs and let it continue.
- **`DONE`:** proceed to task review.
- **`DONE_WITH_CONCERNS`:** read the concerns. Correctness or scope concerns must be addressed (send back to the same implementer) before review. Observations (for example, file growth) are noted in the ledger and you proceed.
- **`NEEDS_CONTEXT`:** supply the missing context and resume the same child session (pass its session ID), or re-dispatch with the context included. Record it in the ledger.
- **`BLOCKED`:** assess the blocker — context gap: provide context and resume; needs deeper reasoning: re-dispatch a fresh implementer with added context (same inherited model); task too large or plan wrong: rule on the correction with the spec as authority, record the ruling, and re-dispatch carrying the ruling; if every path is a guess, hard-stop and ask the user. Never ignore an escalation or retry the same implementer unchanged.

### 4. Task Review (Per Wave)

As soon as a wave's implementation is `DONE` (or its concerns are resolved), build its review package and dispatch its reviewer. Reviews are read-only and may run in parallel with sibling waves; do not wait for the whole Execution Wave before reviewing a finished wave.

**Review package** `<workspace>/wave-XXX-review-package-<n>.md` (round `n` starts at 1):

- Header: wave ID, brief path, report path, review round, base marker (HEAD SHA in git mode), and the complete changed-file list.
- Include `git status --short -- <files>` and `git diff --stat` for the wave's files in git mode (or file list in no-git mode), plus a full unified diff with context (`-U10`).
- Git mode: diff only this wave's files against HEAD (`git diff -U10 HEAD -- <files>`). Include new untracked files (run `git add -N -- <new files>` first so they appear in the diff) and deletions. Never include pre-existing dirty files; if the wave touched a pre-existing dirty file, diff that file against its pre-run snapshot. Exclude everything outside the wave's changed-file list.
- No-git mode: unified diff from `snapshots/wave-XXX/baseline/` to the wave's current files; include new and deleted files.

**Task reviewer dispatch** — a fresh `general` subagent per wave and review round, no `model` override, read-only on the checkout, no subagents. Give it the brief path, report path, and package path, plus these instructions:

- Read the package once; its context lines are the changed files. Do not crawl the codebase; inspect code outside the diff only to evaluate a named concrete risk (cross-cutting contract, call sites, shared state) and say what you checked. Do not re-run git commands.
- Review two axes. **Spec compliance:** compare the diff against the wave brief — missing requirements, extra/over-engineered work, misunderstood behavior. If a requirement cannot be verified from the diff alone (it lives in unchanged code or spans waves), report it as `⚠️ Cannot verify from diff` with what the coordinator should check — do not broaden the search. **Code quality:** separation of concerns, error handling, duplication vs premature abstraction, edge cases, tests verifying real behavior and covering edge cases, structure (one clear responsibility, decomposition, following the plan's file layout, file growth from this change only — do not flag pre-existing size).
- Treat the implementer report as unverified claims; verify against the diff. Rationale never downgrades severity. Tests were already run — do not re-run the suite; run only a focused test if reading code raises a specific doubt the reported run does not answer. Warnings or noise in reported test output are findings. If reported evidence is missing or truncated, report that as a gap.
- Severity calibration: `Important` means the task cannot be trusted until fixed (incorrect or fragile behavior, missed requirement, maintainability damage worth blocking, verbatim duplication of logic, swallowed errors, tests that assert nothing); coverage and polish are `Minor`. If the plan or brief explicitly mandates something this rubric treats as a defect, report it as `Important`, labeled `plan-mandated`. Acknowledge strengths specifically. Give `file:line` evidence for every finding and for any check you would otherwise answer with a bare "yes".
- Write the full report to `<workspace>/wave-XXX-review-report-<n>.md`; this workspace report file is your only permitted write — do not modify source files, the index, HEAD, or branches. Report format: `### Spec Compliance` (`✅ Spec compliant` or `❌ Issues found: ...`, plus any `⚠️` items), `### Strengths`, `### Issues` with `Critical` / `Important` / `Minor` subsections (file:line, what is wrong, why it matters, how to fix), `### Assessment` (`Task quality: Approved | Needs fixes` and 1–2 sentences of reasoning). Reply with a short message: spec verdict, task-quality verdict, and each Critical/Important/⚠️ item in one line.

**Act on the verdict:**

- Spec ✅ and quality Approved with no confirmed ⚠️ gap → wave is clean; go to step 6.
- Spec ❌, any Critical or Important finding, or a ⚠️ item you confirm is a real gap → fix loop (step 5). Resolve ⚠️ items yourself using the plan and cross-wave context; confirmed real gaps enter the fix loop.
- Minor findings → record `Wave WAVE-XXX: minor (deferred): <one-liner>` in the ledger. Minor findings never enter the fix loop; the final review triages them.
- Finding labeled `plan-mandated` or conflicting with the plan text → rule on it yourself (spec/acceptance criteria is the binding authority), record the `Ruling:`, and either act on it or record why the code stands. Do not dismiss it just because the plan mandates it, and never dispatch a fix contradicting the plan without a recorded ruling.

### 5. Fix Loop (Per Wave, Maximum 5 Rounds)

Each round is one fix dispatch plus one scoped re-review. After every review round (including round 1), save copies of the wave's reviewed files into `snapshots/wave-XXX/round-<n>/` so the next fix re-review can be diffed from the last reviewed state (deleted files are simply absent from the snapshot).

- **Rounds 1–3:** resume that wave's original implementer via its session ID, sending the open findings verbatim. Its context is intact. If the session cannot be resumed, dispatch a fresh implementer with the brief path, report path, and findings.
- **Rounds 4–5:** dispatch a fresh implementer (same inherited model, no `model` override) with the brief path, report path, all open findings, and: "A prior implementer attempted this wave [N] times; you own it now. Read the report file for what was tried."
- **Every round:** name the covering test files in the fix message; the implementer fixes only this wave's files, re-runs the tests covering the amended code, appends its fix report (what changed, tests, command, output) to the same report file, and returns the short status contract. Do not re-review until the fix report contains the covering tests, command, and output. Implementers still never commit or touch git state.
- **Scoped re-review:** build a diff package from `snapshots/wave-XXX/round-<R>/` to the wave's current files (the next review round is `R+1`). Dispatch a fresh `general` reviewer (no `model` override, read-only, no subagents) with the brief, report file, prior findings, and diff package. It must verdict each finding `ADDRESSED` or `NOT ADDRESSED` with `file:line` evidence (an attempted fix is not addressed while the defect remains), flag new breakage in the fix diff only with severity and `file:line`, list out-of-scope observations as non-blocking, and give a round verdict (`All findings addressed, no new Critical/Important breakage` or `Findings remain open`). Do not re-run the suite to confirm reported tests; only a focused test for a specific doubt.
- **Ledger after each round:** `Wave WAVE-XXX: fix round R/5 (<X> addressed, <Y> open — <open finding one-liners>)`.
- Out-of-scope observations from the re-review become `minor (deferred)` ledger lines and never extend the loop. New Critical/Important breakage in the fix diff joins the open findings.
- **Breaker at round 5:** if findings remain open after round 5's re-review, stop dispatching for this wave and adjudicate each open finding yourself:
  - reviewer wrong or the point is contestable → park it, recording why the code stands;
  - real but nothing downstream builds on it → park it as real and deferred;
  - real and load-bearing (a later wave builds on it, or it reveals a plan defect) → rule the smallest change that unblocks, record `Ruling: <finding> — <decision and why>`, and carry it into the next wave's dispatch.
  - Ledger line: `Wave WAVE-XXX: parked — <finding> — Ruling: <why the code stands / deferred>`. Adjudicate only at the cap, never silently discard a finding, and never fix source code yourself.

### 6. Complete and Commit Each Wave

When a wave is clean — or all remaining findings are parked with rulings at the round cap:

- **Git mode:** stage and commit only this wave's changed files (new, modified, deleted), excluding pre-existing dirty files (for example `git add -A -- <wave files>` then `git commit -m "wave-001: <imperative title>" -- <wave files>`). Never use `git add -A` / `git add .` and never commit another wave's files.
- **No-git mode:** leave all changes uncommitted and record the uncommitted status.
- **Ledger:** `Wave WAVE-XXX: complete (commits <a7>..<b7>, review clean)` or `(..., <K> parked)`; in no-git mode `Wave WAVE-XXX: complete (uncommitted, review clean)`.
- If a changed file was left uncommitted because it was already dirty, note that file in the ledger and final report.
- **Barrier:** only after every wave in the current Execution Wave is complete may you start the next Execution Wave. Waves blocked by an earlier wave start only after that wave completes. Never dispatch implementers from two Execution Waves at once.

## Final Whole-Plan Review and Finish

After every Execution Wave is complete:

1. **Run the plan's closing verification.** Read the sections after the wave briefs (including the plan's Verification Plan) and run every check they name, comparing each expected result. If a check fails, dispatch a fresh implementer subagent with the full failure details (same rules: no subagents, no git writes); in git mode the coordinator commits its changed files as a separate fix commit; record the verification and commit in the ledger and re-run the failed check. Do not start the final review while a verification check fails.
2. **Build the final review package** `<workspace>/final-review-<base>-<head>.md`: plan path and whole-plan context, the Verification Plan, the wave summary, and a diff package containing commit list + stat + full `-U10` diff from `START_SHA` to HEAD (git mode), or cumulative baseline snapshots to current files (no-git mode). Append the ledger's deferred-minor lines and parked findings with their rulings so the final reviewer can triage which must be fixed.
3. **Dispatch the final reviewer** — one fresh `general` subagent (no `model` override, read-only, no subagents) using the same review axes, calibration, and evidence rules as task review, broadened to the whole plan: plan compliance, cross-wave integration, code quality, verification coverage, and triage of deferred minors and parked findings. It writes `<workspace>/final-review-report.md` and returns the spec verdict, quality verdict, and findings in severity order.
4. **Findings:** if the final review reports findings that require fixing (spec gaps, Critical/Important, or deferred minors it judges must-fix), dispatch **one** fresh fix subagent with the complete findings list — never one fixer per finding. It follows the same implementer rules (no subagents, no git writes). In git mode the coordinator commits its changed files as `final-fix: <summary>` (excluding pre-existing dirty files) and records the commit in the ledger. Then run exactly **one** scoped re-review of the fix wave's diff using the scoped re-review rules. Residual findings are adjudicated and parked with rulings or surfaced as residual load-bearing findings — there is no second fix wave, and nothing is silently dropped.
5. **Surface and close:**
   - Collect every ledger line containing `Ruling:` (preflight, parked, breaker adjudications, final residual rulings) in the order made into **"Rulings I made"**, each with what it costs if wrong. Collect every `minor (deferred)` line under **"Deferred minors"**. Both lists must be exhaustive.
   - Append a completion summary to `<workspace>/progress.md`: final status, per-wave completion and commit SHAs (or uncommitted status), verification commands and results, final review outcome, and counts of rulings, deferred minors, and residual findings.
   - Delete the scratch artifacts this run created (briefs, reports, snapshots, review packages, review reports); keep only `progress.md` and leave anything you did not create alone.
   - Final chat message: concise summary — plan path and workspace ledger path, current branch and per-wave status/commits (git mode), verification results, **"Rulings I made"**, **"Deferred minors"**, and any residual findings. Do not start new work.
