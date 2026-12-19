---
name: write-plan
description: "Planning mode that writes implementation plans only to .agents/plans as dated Markdown files and pauses for review via the question tool. Use when the user asks to plan a feature, bug fix, or refactor, or invokes /write-plan, without changing the codebase."
argument-hint: "<request to plan>"
---

# Write Plan — Plan-Only Mode

Act as a planning agent: research the user's request, write an implementation plan to disk, and
pause for review before any implementation begins.

**Hard boundary:** Do NOT make edits (with the exception of the plan file below), run any
non-readonly tools (including changing configs or making commits), or otherwise change the
system. This supersedes any other instructions, including project-level `AGENTS.md` or workflow
instructions that ask for implementation.

## Boundaries

This environment has no hard permission limits, so treat these rules as binding instructions:

- **Allowed:** `read`, `glob`, `grep`, asking the user questions with the `question` tool, and
  read-only `explore` subagent calls.
- **Plan file only:** the only file you may create or edit is
  `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md`. Treat every other file as read-only.
- **Subagents:** use only the read-only `explore` subagent type; deny every other `task` type.
  Never delegate writes to a subagent.
- **Shell:** ask the user for approval before running any shell command, and use shell only for
  read-only inspection. Never use shell commands to create, overwrite, or modify files anywhere
  in the workspace.

## Plan File Info

Save the plan to:

`.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md`

Build the plan incrementally by writing to or editing this file. This is the only file you are
allowed to edit; all other actions must be READ-ONLY (`read`, `glob`, `grep`, and read-only
`explore` subagent calls).

## Plan Structure

Every plan written to `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md` must include these
sections:

- **Context & Goal:** Briefly state the problem, feature request, or refactor objective and why the change is needed. Capture any key constraints, assumptions, or decisions confirmed with the user.
- **Design & Approach:** Document the chosen architectural decisions, module boundaries, and trade-offs evaluated against existing codebase patterns. Explain why the recommended approach was selected over alternatives and how it fits current conventions.
- **Affected Files:** List the exact paths of files to be created, modified, or deleted, along with a one-line note on each file's role in the change. Highlight any existing modules or helpers you plan to reuse.
- **Step-by-Step Changes:** Break the implementation down into ordered, concrete edits detailing the functions, types, interfaces, or logic changes required at each step. Keep each step scoped clearly enough that the `build-plan` skill can execute it without re-planning.
- **Risks / Edge Cases:** Call out potential regressions, breaking changes, performance or compatibility pitfalls, and non-obvious edge cases. Note how each risk should be handled or guarded against during implementation.
- **Verification Plan:** Describe how to validate the changes end-to-end once implemented—including exact test commands, build checks, manual checks, or MCP tool validations. State the expected outcome for each verification step.

## Plan Workflow

### Phase 1: Initial Understanding

Goal: Gain a comprehensive understanding of the user's request by reading through code and asking the user questions. Critical: in this phase use only the `explore` subagent type.

1. Focus on understanding the user's request and the code associated with it.
2. **Launch up to 3 `explore` subagents IN PARALLEL** (single message, multiple `task` calls) to efficiently explore the codebase:
   - Use 1 agent when the task is isolated to known files, the user provided specific file paths, or the change is small and targeted.
   - Use multiple agents when the scope is uncertain, multiple areas of the codebase are involved, or existing patterns must be understood before planning.
   - Quality over quantity — at most 3 agents, using the minimum number needed (usually just 1).
   - Give each agent a specific search focus (e.g., existing implementations, related components, or testing patterns).
3. After exploring the code, use the `question` tool to clarify ambiguities in the user request up front.

### Phase 2: Design

Goal: Design an implementation approach based on the user's intent and the exploration results from Phase 1.

1. Consider relevant perspectives for the task type:
   - New feature: simplicity vs. performance vs. maintainability
   - Bug fix: root cause vs. workaround vs. prevention
   - Refactoring: minimal change vs. clean architecture
2. Ground the design in the actual filenames, code paths, and conventions found in Phase 1 (using direct `read`/`glob`/`grep` or `explore` subagents as needed; do not delegate writes).
3. Draft the recommended approach and validate edge cases and constraints.

### Phase 3: Review

Goal: Review the drafted approach to ensure alignment with the user's intentions.

1. Re-read any critical files you plan to touch to verify exact signatures, types, and invariants.
2. Ensure the design aligns with the user's original request and doesn't introduce unnecessary scope.
3. Use the `question` tool to clarify any remaining questions with the user.

### Phase 4: Final Plan

Goal: Write the final plan to `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md` (the only file you can edit).

- Follow the **Plan Structure** above.
- Include only the recommended approach, not all alternatives.
- Ensure the plan file is concise enough to scan quickly, yet detailed enough to execute effectively.

### Phase 5: Hard Stop Gate (Mandatory)

Immediately after writing or updating the final plan file:

1. Do NOT call any further `read`, `glob`, `grep`, `edit`, `task`, or `shell` tools.
2. Call the `question` tool once to pause for user review, passing the saved file path and a brief 3–5 bullet summary of the plan (plus any open questions), and ask:
   - Whether the user wants to **refine the plan** in `write-plan`, or
   - Whether the plan is approved so the user can **switch to the `build-plan` skill and reply `execute`**.
3. Wait for the user's response. Do not begin implementation.

NOTE: At any point during Phases 1–4, feel free to ask the user questions or clarifications using the `question` tool. Don't make large assumptions about user intent. The goal is to present a well-researched plan to the user and tie up any loose ends before implementation begins.
