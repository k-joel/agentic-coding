---
name: polish-skill
description: Audits a skill directory's SKILL.md and referenced files for conflicts, redundancy, dead negatives, frontmatter and trigger quality, broken paths, harness-specific tooling, permission friction, and instruction efficiency, then guides the user through fixing each finding in batched interactive rounds before applying only approved edits. Use when the user invokes /polish-skill or asks to audit, review, polish, tighten, or clean up a skill's SKILL.md or supporting files. Do not use to create a new skill from scratch, review application code, or edit ordinary documentation.
---

# Polish Skill

Audit a skill directory (`$skill/SKILL.md` and the files it references inside `$skill/`), decide fixes with the user in rounds, and apply only the approved edits. Keep the audit and decision rounds read-only: do not edit any file until Phase 3, after the user approves the fixes.

## Resolve the target

The target skill arrives as the invocation argument: a skill name, a skill directory path, or a path to its `SKILL.md`. Resolve a name against the current repository and installed skill directories; if the argument is a `SKILL.md` file, use its parent directory. If a name matches multiple locations, ask which one to use. Use the resolved directory as `$skill` throughout. If no target was supplied, ask for it. If `$skill/SKILL.md` does not exist, report the missing path and stop.

## Phase 1: Audit (read-only)

Read `$skill/SKILL.md` and every file it references inside `$skill/`, following nested references. Check thoroughly for:

- **Conflicts, gaps, and inconsistencies:** Contradictory rules, undefined terms, ambiguous mode or branch detection (e.g., create vs. update), or edge cases that break (e.g., multi-file or external formats, filename collisions, missing required sections, or updating an existing artifact without rewriting unrelated sections).
- **Duplicated or redundant instructions:** Rules repeated across boundaries, shared-rule sections, workflow steps, and checklists that inflate token count without adding signal. Identify which single location should own each rule and what to cut.
- **Dead negatives:** Instructions warning against things that were never introduced, are not applicable, or exist only because of earlier edits (e.g., "do not add X" when nothing prompts for X).
- **Frontmatter and triggers:** Verify valid YAML frontmatter; check that `name` and `description` reliably trigger for both explicit invocation and natural-language requests without false positives on simple edits or unrelated questions; flag non-standard or harness-specific frontmatter fields.
- **Referenced files and paths:** Verify that every referenced path exists inside `$skill/` or is clearly created or resolved at runtime, with consistent naming throughout.
- **Hard-coded harness tooling:** Flag tool names, subagent types, or instruction-file conventions tied to a specific harness. Confirm a graceful fallback when a capability is unavailable or capped (e.g., present the same questions as formatted Markdown when no interactive question tool exists, or split calls when the tool caps questions per call).
- **Shell and permission friction:** Flag overly restrictive rules that force unnecessary user prompts for safe read-only inspection (e.g., reading files, checking dates or ignore status, inspecting repository state), while keeping hard gates on write or modify commands.
- **Instruction efficiency and checklist signal:** Flag bloated examples, echoed verification checklists, or overly rigid constraints (e.g., fixed question-count minimums) that encourage padding or degrade adherence.
- **Standalone contract:** Confirm the skill does not leak runtime dependencies on external skills, slash commands, or workflow metadata into its outputs.

Present a concise findings overview grouped by severity: **Must Fix**, **Should Tighten**, **Minor / Nice to Have**. Give each finding a sequential ID (`F1`, `F2`, ...), its location, and a 1–2 line summary. If no issues are found, say so and stop without editing.

## Phase 2: Decide fixes (multiple rounds)

Work through findings in severity order across multiple rounds, batching 3–5 independent findings per round (split a round further when a fix depends on an earlier choice).

- Use an interactive question tool if available. If none exists, present the round as formatted Markdown; if the tool caps questions per call, split the round across consecutive calls.
- Ask one focused question per finding with its ID, section location, a 1-line problem summary, and concrete options: the recommended fix first labeled `(Recommended)`, then 1–2 realistic alternatives, plus a "Leave as-is / Skip" option where relevant.
- At the start of each new round, briefly list the decisions locked in from previous rounds.
- Record each decision (accepted, alternative, or skipped) and continue until every finding is decided.

## Phase 3: Apply and summarize

1. Show a short recap of all accepted fixes and ask for confirmation before writing, unless the user explicitly approved applying on the final round.
2. Apply only the approved edits to `$skill/SKILL.md` and any approved files inside `$skill/`. If no fixes were accepted, report that and stop without editing.
3. Summarize what changed and report the before/after line count for each edited file.
