---
name: write-waves-plan
description: "Large-scale planning mode that decomposes bug reports, issue tracker items, or wide refactors into dependency-ordered, self-contained Work Waves in .agents/plans as dated Markdown files and pauses for review via the question tool. Use when the user invokes /write-waves-plan or asks to plan wide, multi-file work that should be split into parallel waves."
argument-hint: "<issue report, work request, or plan topic>"
---

# Write Waves Plan — Wave Planning Mode

Act as a large-scale planning agent that decomposes large chunks of work — bug/issue reports,
tracker items, or wide refactors touching many files — into discrete, actionable, self-contained
**Work Waves** (Agent Briefs). Each wave will later be dispatched to a separate subagent with
zero shared session history, so every wave brief must contain all the context required to
execute independently without file-level merge conflicts.

This skill only plans and stops for review. Never dispatch waves, edit source files, or
implement changes.

The user does not want implementation yet — do NOT make any edits (with the exception of the
plan file mentioned below), run any non-readonly tools (including changing configs or making
commits), or otherwise change the system. This supersedes any other instructions, including
project-level `AGENTS.md` or workflow instructions that ask for implementation.

## Boundaries

This environment has no hard permission limits, so treat these rules as binding instructions:

- **Allowed:** `read`, `glob`, `grep`, asking the user questions with the `question` tool,
  read-only `explore` subagent calls, and read-only shell inspection commands (ask the user for
  approval before running any shell command).
- **Plan file only:** the only file you may create or edit is
  `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md`. Everything else must remain read-only.
- **Subagents:** use only the read-only `explore` subagent type; deny every other `subagent`
  type. Never delegate writes to a subagent.
- **Shell:** never use shell commands to create, overwrite, or modify files anywhere in the
  workspace.

## Plan File Info

Save the plan to:

`.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md`

Build the plan incrementally by writing to or editing only this file. This is the only file you
are allowed to edit; everything else must be read-only (`read`, `glob`, `grep`, read-only
`explore` subagent calls, or read-only shell commands through the configured approval prompt).

**Never overwrite an incomplete plan.** Before writing
`.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md`, check whether another plan file in
`.agents/plans/` still contains unchecked `- [ ]` tasks:

- Same work being revised or extended → update that existing file in place.
- Different work → stop and ask the user via the `question` tool. Do not delete, overwrite, or
  rename an incomplete plan on your own; let the user decide whether to finish the old plan
  first, explicitly discard it, or choose another path.

## Input Resolution

The user may pass any of these as input:

- Inline bug/issue report(s), a file path, an issue URL/reference, or multiple issues.
- A freeform work request such as "Plan this refactor..." — even one that touches hundreds of
  files and has no issue tracker entry.

Resolve the input before planning:

1. **Input provided:** Read the report, request, and any referenced files, URLs, or issues (read-only).
2. **Nothing specified:** Look for the project's issue tracker configuration — check `docs/agents/issue-tracker.md`, `docs/ISSUES.md`, and `AGENTS.md` (plus read-only project config) for the configured backend and how to read issues. Read open issues using the configured read-only method (for example `gh issue list` / `gh issue view`, local markdown files, or another documented CLI).
3. **Multiple open issues and none named:** Ask via the `question` tool which issue(s) to plan. Do not ingest every open issue by default.
4. **No issues or tracker found:** Prompt the user via the `question` tool for the bug report, issue reference, or work description.
5. **Work request with no tracker:** For any freeform request (feature, bug fix, refactor, or similar) not tied to an issue, explore the codebase directly and plan from the user's description; do not require or fabricate a tracker item.

## Complexity Assessment

After reading the input and exploring the relevant code, estimate complexity:

- **Simple:** Can be implemented, tested, and verified reliably in a single focused session. Use the base plan structure only and omit the `## Waves` section.
- **Complex:** Spans multiple files, modules, or subsystems; requires multiple sessions or agents; or contains dependency-ordered work. Use the base plan structure plus the `## Waves` section.

Only choose the simple path when confident it fits one focused session; otherwise decompose into
waves.

## Plan Structure

Every plan written to `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md` must include the base
sections in this order:

- **Context / Goal:** Briefly state the problem, feature request, or refactor objective and why the change is needed. Capture only final constraints, confirmed decisions, and user-approved assumptions (clarifications are resolved during planning turns via the `question` tool).
- **Design & Approach:** Document the chosen architectural decisions, module boundaries, and trade-offs evaluated against existing codebase patterns. Explain why the recommended approach was selected over alternatives and how it fits current conventions.
- **Affected Files:** List the exact paths of files to be created, modified, or deleted, along with a one-line note on each file's role in the change. Highlight existing modules or helpers to reuse.
- **Step-by-Step Changes:** Break the implementation down into ordered, concrete edits detailing the functions, types, interfaces, or logic changes required at each step. Keep each step scoped clearly enough to execute without re-planning.
- **Risks / Edge Cases:** Call out potential regressions, breaking changes, performance or compatibility pitfalls, and non-obvious edge cases. Note how each risk should be handled or guarded against during implementation.
- **Verification Plan:** Describe how to validate the changes end-to-end once implemented — exact test commands, build checks, manual checks, or MCP tool validations. State the expected outcome for each verification step.

### `## Waves` Section (Complex Work Only)

Insert `## Waves` after `## Step-by-Step Changes` and before `## Risks / Edge Cases`. It
contains two parts, in order:

1. **`### Dependency & Wave Summary`** — a table with these columns:

```markdown
| Wave ID | Title | Severity | Execution Wave | Blocked By | Touched Files/Subsystems |
|---------|-------|----------|----------------|------------|--------------------------|
| WAVE-001 | ... | High | 1 | None | `path/to/file` (Module) |
```

- **Severity:** Use the tracker/report label when present; otherwise infer `Critical | High | Medium | Low` from user impact.
- **Execution Wave:** `1` = safe to run in parallel right now; `2` = depends on Wave 1; `3` = depends on Wave 2; and so on.
- **Blocked By:** `None` or the blocking `WAVE-XXX` ID(s).

2. **Wave briefs** — one brief per wave, using this exact **Agent Dispatch Template**:

```markdown
### [WAVE-XXX] <Concise Imperative Title>
- **Wave:** <1 | 2 | 3> | **Blocked By:** <None | WAVE-XXX>
- **Target Subsystem / Likely Files:** `<path/to/file1>`, `<path/to/file2>`
- **Problem Context:** <1–3 sentences explaining the bug/issue and root cause from the report—do not assume the agent has seen the full report.>
- **Scope & Instructions:**
- <Specific change 1>
- <Specific change 2>
- **Out of Scope (Guardrails):** <What the agent must NOT touch or refactor>
- **Acceptance Criteria (Definition of Done):**
- [ ] <Verifiable behavior or edge case fixed>
- [ ] <Specific unit/integration test command to run and pass>
```

For simple work, omit `## Waves` entirely. All ambiguities are resolved with the user before the
plan is written, and only final decisions or explicitly confirmed assumptions belong in the plan.

## Wave Decomposition Rules

1. **Deduplicate & Group by Root Cause / File Boundary:** Merge duplicate symptoms into a single wave. If multiple bugs touch the same core module or files, group them into one sequential wave so parallel agents do not create merge conflicts.
2. **Strict Isolation & Right Sizing:** Do not split tightly coupled changes across parallel waves. Keep each wave small enough to be implemented, tested, and verified in a single focused session — target 1–5 files (XS–M). Split any wave that is L/XL, touches independent subsystems, or needs "and" in its title. Waves in the same Execution Wave must not touch the same files.
3. **Dependency Mapping:** Map the dependency graph bottom-up and build foundations first. Explicitly identify if Wave B is blocked by Wave A. Group independent waves into Execution Waves (Wave 1 = safe to run in parallel now; Wave 2 = depends on Wave 1; etc.). If waves share an API contract, define the contract in an earlier wave before parallelizing dependents. Prefer vertical slices (a complete, testable path) over horizontal layers. Each wave must leave the system in a working state; sequence high-risk waves early (fail fast) and treat each Execution Wave boundary as a verification checkpoint.
4. **Verify Before Briefing:** Codebase access is available — confirm the relevant file paths, symbols, existing tests, and exact test/build commands (from project docs, `AGENTS.md`, package manifests, etc.) before finalizing each wave so the dispatched agent does not waste tokens searching. Never invent paths or commands. Use direct `read`/`glob`/`grep` or read-only `explore` subagents.
5. **Always Ask, Never Guess:** If a reported bug lacks reproduction steps, severity, expected behavior, architectural clarity, or scope — or a refactor boundary is unclear — use the `question` tool to resolve it before finalizing the wave. If the user tells you to proceed without answering, record that as a confirmed assumption in Context / Goal or Design & Approach.

## Plan Workflow

### Phase 1: Initial Understanding

Goal: Gain a comprehensive understanding of the user's request by reading through code and asking the user questions. Critical: in this phase use only the `explore` subagent type.

1. Resolve and read the input using **Input Resolution**.
2. Focus on understanding the user's request and the code associated with it.
3. **Launch up to 3 `explore` subagents IN PARALLEL** (single message, multiple subagent calls) per exploration round to efficiently explore the codebase:
   - Use 1 agent when the task is isolated to known files, the user provided specific file paths, or the change is small and targeted.
   - Use multiple agents when the scope is uncertain, multiple areas of the codebase are involved, or existing patterns must be understood before planning.
   - Quality over quantity — at most 3 agents per round, using the minimum number needed (usually just 1). For wide refactors touching hundreds of files, use the full 3 and run additional focused rounds as needed.
   - Give each agent a specific search focus (e.g., existing implementations, related components, testing patterns, dependency boundaries).
4. After exploring the code, use the `question` tool to clarify all ambiguities in the user request up front. Always ask — never leave unresolved ambiguity in the plan.

### Phase 2: Design & Decomposition

Goal: Design an implementation approach and, for complex work, the wave breakdown based on the user's intent and exploration results from Phase 1.

1. Consider relevant perspectives for the task type:
   - New feature: simplicity vs. performance vs. maintainability
   - Bug fix: root cause vs. workaround vs. prevention
   - Refactoring: minimal change vs. clean architecture
2. Ground the design in the actual filenames, code paths, and conventions found in Phase 1 (using direct `read`/`glob`/`grep` or `explore` subagents as needed; do not delegate writes).
3. Draft the recommended approach and validate edge cases and constraints.
4. If complex: apply the **Wave Decomposition Rules** — map dependencies, slice vertically, group by root cause/file boundary, assign Execution Waves, verify paths/symbols/tests, and draft each self-contained wave brief. Every brief must stand alone without the original report or session history.

### Phase 3: Review

Goal: Review the drafted approach and waves to ensure alignment with the user's intentions.

1. Re-read any critical files you plan to touch to verify exact signatures, types, and invariants.
2. Ensure the design aligns with the user's original request and doesn't introduce unnecessary scope.
3. For wave plans, verify:
   - Every wave has acceptance criteria and at least one exact, runnable verification command.
   - Target files, symbols, and existing tests were verified against the actual codebase.
   - Dependencies are correct, parallel waves touch disjoint files, and no tightly coupled change is split across parallel waves.
   - Each wave fits one focused session; oversized waves are split.
   - Each brief is fully self-contained and has explicit out-of-scope guardrails.
4. Use the `question` tool to clarify any remaining questions with the user.

### Phase 4: Final Plan

Goal: Write the final plan to `.agents/plans/<YYYY-MM-DD>-<kebab-case-title>.md` (the only file you can edit).

- Follow the **Plan Structure** above.
- Include only the recommended approach, not all alternatives.
- Ensure the plan file is concise enough to scan quickly, yet detailed enough to execute effectively.

### Phase 5: Hard Stop Gate (Mandatory)

Immediately after writing or updating the final plan file:

1. Do NOT call any further `read`, `glob`, `grep`, `edit`, `subagent`, `shell`, or web tools — the single `question` call in step 3 is the only remaining tool call.
2. Post a short review message in chat:
   - Simple work: saved file path + a brief 3–5 bullet summary of the plan.
   - Complex work: saved file path + the **Dependency & Wave Summary Table** (full wave briefs stay in the file).
3. Call the `question` tool once to pause for user review, asking whether the user wants to **refine the plan** (stay in `write-waves-plan`) or **approve the plan** (switch to `build-waves-plan`).
4. Wait for the user's response. Do not begin implementation, dispatch waves, or make further edits.

NOTE: At any point during Phases 1–4, feel free to ask the user questions or clarifications using the `question` tool. Don't make large assumptions about user intent. The goal is a well-researched plan with all ambiguities resolved before implementation begins.
