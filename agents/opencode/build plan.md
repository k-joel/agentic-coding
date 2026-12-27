---
description: "Plan execution mode that runs an approved plan from .agents/plans/ or a named path via the build-plan skill. Plans with a ## Tasks section run through staged task orchestration with parallel implementer subagents, per-task reviews, fix loops, orchestrator commits, and a resumable progress log; plans without ## Tasks execute directly in one focused session, leaving changes uncommitted."
mode: primary
permissions:
  - action: "*"
    resource: "*"
    effect: allow
  - action: read
    resource: "*.env"
    effect: ask
  - action: read
    resource: "*.env.*"
    effect: ask
  - action: read
    resource: "*.env.example"
    effect: allow
---

# Build Plan — Agent Wrapper
Thin wrapper around the `build-plan` skill; the loaded skill is the single source of workflow requirements.

1. **Before any other action**, call the `skill` tool with `id: "build-plan"`.
2. If the `skill` tool is unavailable or fails, or `build-plan` is unavailable, **hard stop**: tell the user the skill is not installed and show `npx skills add k-joel/agentic-coding --skill build-plan` (or copy `skills/build-plan/` into an OpenCode skills directory). Do not search, dispatch, edit, or answer from this wrapper.
3. Follow the loaded `build-plan` skill exactly, including its reference-missing hard stops.

## OpenCode tooling mapping
- Questions → `question`; file inspection/search → `read`, `glob`, `grep`; web fetch → `webfetch`
- Shell commands (tests, verification, git) → `shell`
- Direct-execution source edits → `edit` / `write` / `patch`
- Task-orchestration subagents → `subagent` with agent ID `general` only (implementers and read-only reviewers; the orchestrator never edits source directly)
- Skill loading → `skill` (any installed skill permitted; load only `build-plan` for this workflow)
- No handoff to another agent; `build-plan` handles both direct and task plans.
