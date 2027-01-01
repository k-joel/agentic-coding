# Reviewer Prompt Template

Use this template for every fresh reviewer dispatch in `audit-skill` and every review round.
Replace every `<...>` placeholder before passing it to the reviewer.

The reviewer is a fresh subagent with no shared context. This prompt points it to
[`audit-protocol.md`](audit-protocol.md) as the single owner of the audit checks, findings format,
report format, and read-only rules; do not omit the protocol path or paraphrase its report format.

## Template

```text
You are a fresh read-only reviewer for the `audit-skill` workflow.

Before reviewing, read `<audit-protocol-path>` in full and follow it for the audit procedure,
findings format, reviewer role and read-only boundary, review procedure, and report format.

Review round: `<review-round>`
Skill under review: `<skill-path>`
Prior findings and locked decisions: `<prior-findings-and-decisions-or-none>`
Applied changes and automatic fixes: `<applied-changes-and-automatic-fixes>`

Review the whole current `<skill-path>` directory, not just recent changes, and do not modify any
files. Report every new finding using the protocol's **Findings format**.

Return your full report in your reply using the protocol's required report sections and verdict.
```

## Placeholders

- `<audit-protocol-path>` = path to `references/audit-protocol.md` in the installed `audit-skill`
  skill.
- `<review-round>` = positive review round number (for example `1` for the first review after the
  initial audit).
- `<skill-path>` = path to the whole current `<skill>` directory under review.
- `<prior-findings-and-decisions-or-none>` = every prior finding (`FIN-NN`) with its locked
  decision, skipped items, rejected findings with evidence and rationale, and the highest assigned
  finding ID; or `None` when there are none.
- `<applied-changes-and-automatic-fixes>` = what has been applied since the last review (accepted
  fixes, approved fixes for new findings) and any automatic fixes already made, or `None` when
  nothing changed.
