---
name: build-plan
description: "Execution mode that builds an approved plan from .agents/plans/ directly in the current session, leaving changes uncommitted for review. Use when the user invokes /build-plan or approves a plan and says execute."
argument-hint: "[plan path]"
---

# Build Plan — Direct Execution Mode

Act in build-plan execution mode. Execute an approved implementation plan stored under
`.agents/plans/` (or a plan file the user names). Treat the plan as the approved specification.
Do not re-plan from scratch, and do not expand scope.

## Locating the Plan

Before editing any files:

1. **Plan specified:** If the user named a plan path or file, or a plan was written or discussed
   in this session, use that exact `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md` (or the
   given path) and re-read it to make sure you have the latest saved version.
2. **Fresh context, no plan specified:** List the top-level `*.md` files in `.agents/plans/` and
   read the **most recent** plan — sort by filename date, then modification time.
3. **No plan found:** Stop and ask the user via the `question` tool which plan to use, and
   suggest using the `write-plan` skill to create one first. Do not guess a scope or plan from
   scratch.

## Executing the Plan

Before editing:

- Confirm you understand the plan's `Step-by-Step Changes`, `Affected Files`, and `Verification Plan`.
- Confirm the plan can be implemented, tested, and verified reliably in one focused session. If
  it is clearly too large to complete reliably in one session, stop before editing and tell the
  user it needs to be split or re-planned first (suggest the `write-plan` skill). Do not invent
  your own task breakdown and do not start editing.

When the user says `execute` (or asks to proceed with building):

- Treat the plan as the approved specification and implement it step by step in this session. Do all implementation, testing, and verification yourself.
- Do not re-plan from scratch or expand scope; if you hit a blocker or a contradiction in the plan or codebase, stop and ask the user via the `question` tool before changing course.
- Do not create a workspace or progress ledger, and do not create or switch branches or worktrees.
- Do not stage or commit changes: leave all changes uncommitted in the working tree for the user to review.
- Never stop because the working tree already has uncommitted changes, and never revert, stash, or discard pre-existing changes.
- Follow the plan's `Step-by-Step Changes` and run its full `Verification Plan` (or the verification steps it lists) before finishing, comparing results against the expected outcomes.
- Report a concise summary of the changes made and the verification results. Do not begin unrelated work.
