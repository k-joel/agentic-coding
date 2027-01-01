---
name: audit-skill
description: Audit a skill directory's SKILL.md and supporting files for conflicts, redundancy, dead negatives, frontmatter and trigger quality, variable definitions, broken paths, harness-specific tooling, permission friction, instruction efficiency, safety, and progressive disclosure. Resolve findings with the user in batched question rounds, apply the approved fixes, then run fresh read-only reviewer subagents on the whole skill until clean, automatically fixing decision drift and simple mechanical issues and returning only new substantive findings to the user. Use when asked to audit, review, polish, tighten, or clean up a skill or its SKILL.md, or when invoked by name (for example /audit-skill). Do not use to create a skill from scratch, review application code, or edit ordinary documentation.
---

# Audit Skill

Audit a skill directory (`<skill>/SKILL.md` and supporting files inside `<skill>/`), decide fixes with the user in question rounds, apply the approved edits, and re-review the whole skill until an independent reviewer finds no actionable findings. Keep the audit and question rounds read-only: do not edit any file until fixes are approved or qualify for automatic fixes under Phase 4.

Audit checks, findings format, and the review-loop rules live in [`references/audit-protocol.md`](references/audit-protocol.md). Read that protocol before starting the audit, and dispatch reviewers with the filled [`references/reviewer-prompt.md`](references/reviewer-prompt.md) template. If either reference cannot be read, stop and tell the user the skill installation is incomplete and show `npx skills add k-joel/agentic-coding --skill audit-skill` (or copy `skills/audit-skill/` into the agent's skills directory); do not improvise.

## Variables

- `<skill>` = The target skill directory. The target arrives as the invocation argument: a skill name, a skill directory path, or a path to its `SKILL.md`. Resolve a name against the current repository and installed skill directories; if the argument is a `SKILL.md` file, use its parent directory. Canonicalize candidate paths before comparing so two symlinks to the same directory count as one target, and use `<question>` to choose only when the canonical locations differ. If no target was supplied, ask for it via `<question>`. If `<skill>/SKILL.md` does not exist, report the missing path and stop per Continuous flow.
- `<question>` = Ask the user a question with the built-in question tool. If no interactive question tool exists, present the same question as formatted Markdown; if the tool caps questions per call, split the call across consecutive calls.
- `<reviewer>` = Dispatch one fresh read-only reviewer subagent for the review round, using the filled [`references/reviewer-prompt.md`](references/reviewer-prompt.md) template and following [`references/audit-protocol.md`](references/audit-protocol.md). It inspects the whole current `<skill>` directory and returns its structured report in its reply without modifying files. If no reviewer subagent can be dispatched, follow **Reviewer unavailable**.

## Continuous flow

Run the audit, question rounds, apply, verification, and review loop as one uninterrupted sequence: audit → present fix batches → question rounds → apply accepted fixes → verify → `<reviewer>` → automatic fixes and verification → when new findings exist, new-finding batches, question rounds, apply approved fixes, and verify → `<reviewer>` until clean. Immediately start the next step in the same turn after finishing the current one. After the initial audit, include the first batch of fixes and its questions in that same response. After applying fixes and verifying, or after handling a review report, dispatch the next reviewer as the protocol requires without waiting for a "continue" or "go ahead", or asking whether to proceed.

The only permitted pauses are waiting for answers to the current `<question>` round, resolving a missing or ambiguous target, stopping when `<skill>/SKILL.md` does not exist, choosing a fallback when `<reviewer>` is unavailable, asking the optional `write-evals` question after the audit finishes (see **Eval offer**), or stopping without editing after the initial audit because there are no findings or no accepted fixes. Never pause between batches or review rounds for approval.

## Phase 1: Audit (read-only)

Read [`references/audit-protocol.md`](references/audit-protocol.md) and follow its **Audit procedure** for the inventory, all checks, and the validation and trigger checks. Show the two status lines it requires after the audit, before the first question round or no-findings handoff.

If no findings are found, say so and go to **Eval offer**; otherwise go to **Phase 2**.

## Phase 2: Present fixes and decide (read-only)

Work through findings across multiple rounds, batching roughly 3–5 independent fixes per question round and splitting a round further when a fix depends on an earlier choice. Keep the batches in consequence order.

- Before asking, present each finding in the batch with its `FIN-NN` ID using the protocol's **Findings format**, so the description, `Files`, and `Fixes` options appear once.
- Ask each round's questions with `<question>`.
- Ask one focused question per finding, citing its `FIN-NN` and section location with a 1-line problem summary, and offer its `OPT-n` fixes as choices, plus a "Leave as-is / Skip" option where relevant.
- When a question uses technical terms (e.g., "eval", "expectation", or "JSON"), define them briefly in plain language.
- For any proposed create, move, or delete, state the consequences in the question.
- At the start of each new round, briefly list the decisions locked in from previous rounds.
- Record each decision with its finding ID and chosen option (accepted `OPT-n`, alternative, or skipped).

Finish all question rounds for the current audit, then apply the accepted fixes. If no fixes were accepted in the initial audit, report that and go to **Eval offer**.

## Phase 3: Apply and verify

1. Show a short recap of the accepted fixes and the exact create/modify/move/delete operations approved in Phase 2, then apply only those approved operations inside `<skill>/` (including `<skill>/SKILL.md`). If an accepted fix turns out to conflict with the skill, stop and return it to the user in a question round rather than improvising. Preserve the skill's existing directory name and frontmatter `name`; rename only when the user explicitly approved fixing a `name`/directory mismatch in Phase 2.
2. Re-read every edited or created file and verify: frontmatter still parses (use a YAML parser when available) and required fields remain; encoding stays UTF-8 without an unintended BOM and original CRLF/LF line endings are preserved; every internal reference resolves and no new orphan or out-of-scope link was introduced; every variable used in the skill is defined in its `## Variables` section (or, for reference-template placeholders, that reference's `## Placeholders` section) with no undefined or conflicting definitions, and no empty Variables section was added when the skill uses no variables; affected line and character limits still pass; no stray temp or scratch files were created inside or beside `<skill>/`; and no needed rule, gotcha, or output template was lost compared with the pre-edit content or diff. If verification finds breakage requiring a change beyond the approved or automatic scope, stop further writes, report what was already written, and route the breakage as a new finding under Phase 4 rather than expanding scope.
3. Report what changed concisely, then go to Phase 4.

## Phase 4: Re-review until clean

After accepted fixes are applied and verified, dispatch `<reviewer>` per the protocol. If no fixes were accepted in the initial audit, skip this phase and go to **Eval offer**.

Fill [`references/reviewer-prompt.md`](references/reviewer-prompt.md) for every dispatch and follow [`references/audit-protocol.md`](references/audit-protocol.md) for **Reviewer role and dispatch**, **Review procedure**, **Report format**, **Acting on the report**, and **Re-review loop**.

### Handle the report

Follow the protocol's **Acting on the report** and **Re-review loop** rules. For findings that need a user decision, use the Phase 2 question rounds, starting with a recap of locked decisions and noting any automatic fixes already applied; finish all batches for that review result before applying approved fixes, then verify with the Phase 3 checks. When a round returns **Clean**, write the final summary below.

### Final summary

When a round comes back clean, show a concise diff (a file-level summary plus key hunks for large edits), report before/after line and character counts for every file changed across all rounds (`0 → N` for created files, `N → 0` for deleted files), summarize what changed, and list every decision (including skipped items), every automatic fix with its rationale, and any rejected reviewer findings with their evidence and rationale. Then go to **Eval offer**. If the audit found nothing, all initial findings were skipped, or the run stopped after the reviewer-unavailable question, report that outcome instead.

### Reviewer unavailable

If `<reviewer>` cannot be dispatched, do not claim independent review occurred. Use `<question>` once to ask whether to continue with an explicitly labeled in-session re-audit (read every file fresh and follow [`references/audit-protocol.md`](references/audit-protocol.md) and the same loop) or stop after applying approved and automatic fixes. If the user continues, label every subsequent review result as non-independent.

## Eval offer

After Phase 4 completes, or the audit reports no findings, all initial findings are skipped, or the run stops after the reviewer-unavailable question (never during a question round or review loop), check whether `<skill>/evals/evals.json` exists. If it is missing and the `write-evals` skill is available in the harness, use `<question>` to ask whether they want to create evals for `<skill>`; if the user accepts, load `write-evals` and follow its workflow for `<skill>`. If the user declines or `write-evals` is unavailable, stop without editing.
