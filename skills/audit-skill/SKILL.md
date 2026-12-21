---
name: audit-skill
description: Use this skill to audit, review, polish, tighten, or clean up a skill directory's SKILL.md and supporting files for conflicts, redundancy, dead negatives, frontmatter and trigger quality, broken paths, harness-specific tooling, permission friction, instruction efficiency, safety, and progressive disclosure; then guide the user through fixing findings in batched interactive rounds and apply only approved edits. Invoke it when the user runs /audit-skill or asks to audit, review, polish, tighten, or clean up a skill or its SKILL.md, even if they don't mention polish. Do not use it to create a new skill from scratch, review application code, or edit ordinary documentation.
---

# Audit Skill

Audit a skill directory (`$skill/SKILL.md` and the files it references inside `$skill/`), decide fixes with the user in rounds, and apply only the approved edits. Keep the audit and decision rounds read-only: do not edit any file until Phase 3, after the user approves fixes in Phase 2.

## Continuous flow

Run the phases as one uninterrupted sequence: audit → present findings → question rounds → apply. Immediately start the next phase in the same turn after finishing the current one; after presenting findings, include Round 1 questions in that same response. Never end a turn after the findings overview or between rounds to wait for a "continue" or "go ahead", and never ask whether to proceed. The only permitted pauses are asking the current round's questions and waiting for answers, resolving a missing or ambiguous target, or stopping because there are no findings or no accepted fixes.

## Resolve the target

The target skill arrives as the invocation argument: a skill name, a skill directory path, or a path to its `SKILL.md`. Resolve a name against the current repository and installed skill directories; if the argument is a `SKILL.md` file, use its parent directory. If a name matches multiple locations, ask which one to use. Use the resolved directory as `$skill` throughout. If no target was supplied, ask for it. If `$skill/SKILL.md` does not exist, report the missing path and stop.

## Phase 1: Audit (read-only)

Read `$skill/SKILL.md` and every file it references inside `$skill/`, following nested references. Check thoroughly for:

- **Conflicts, gaps, and inconsistencies:** Contradictory rules, undefined terms, ambiguous mode or branch detection (e.g., create vs. update), or edge cases that break (e.g., multi-file or external formats, filename collisions, missing required sections, or updating an existing artifact without rewriting unrelated sections).
- **Duplicated or redundant instructions:** Rules repeated across boundaries, shared-rule sections, workflow steps, and checklists that inflate token count without adding signal. Identify which single location should own each rule and what to cut.
- **Dead negatives:** Instructions warning against things that were never introduced, are not applicable, or exist only because of earlier edits (e.g., "do not add X" when nothing prompts for X).
- **Frontmatter validation:** Verify valid YAML frontmatter with required `name` and `description` fields and only allowed keys (`name`, `description`, `license`, `allowed-tools`, `metadata`, `compatibility`); flag non-standard or harness-specific frontmatter fields. Check that `name` is kebab-case (`^[a-z0-9-]+$`), has no leading, trailing, or consecutive hyphens, and is at most 64 characters; `description` is at most 1024 characters and contains no angle brackets (`<` or `>`); and `compatibility`, if present, is a string at most 500 characters.
- **Description and triggers:** Check that the description covers both what the skill does and when to use it, and that all "when to use" information lives in the description rather than the body. Prefer imperative, user-intent phrasing (~100–200 words), enough pushiness to counter undertriggering, and no exhaustive trigger list that overfits specific queries. Verify `name` and `description` reliably trigger for explicit invocation and natural-language requests while avoiding false positives: test with realistic, substantive multi-step prompts (simple one-step requests may not trigger any skill), and check should-not-trigger cases with tricky near-miss queries (when running a full trigger evaluation, use roughly 8–10 should-trigger and 8–10 should-not-trigger queries) rather than obviously unrelated questions.
- **Progressive disclosure, references, and paths:** Check that `SKILL.md` stays under 500 lines (or clearly points to a deeper layer of references), reference files over 300 lines include a table of contents, references are clearly linked with guidance on when to read them, and bundled resources are organized under `scripts/`, `references/`, or `assets/` as appropriate. Verify that every referenced path exists inside `$skill/` or is clearly created or resolved at runtime, with consistent naming throughout.
- **Safety and lack of surprise:** Flag malware, exploit code, misleading intent, unauthorized access, data exfiltration, or any content that would surprise the user about the skill's intent, and report these under **Must Fix**.
- **Hard-coded harness tooling:** Flag tool names, subagent types, or instruction-file conventions tied to a specific harness. Confirm a graceful fallback when a capability is unavailable or capped (e.g., present the same questions as formatted Markdown when no interactive question tool exists, or split calls when the tool caps questions per call).
- **Shell and permission friction:** Flag overly restrictive rules that force unnecessary user prompts for safe read-only inspection (e.g., reading files, checking dates or ignore status, inspecting repository state), while keeping hard gates on write or modify commands.
- **Writing style and instruction efficiency:** Prefer imperative instructions that explain why instead of heavy-handed MUST/ALWAYS/NEVER, generalize rather than overfitting specific examples, and flag bloated examples, echoed verification checklists, or overly rigid constraints (e.g., fixed question-count minimums) that encourage padding or degrade adherence.
- **Standalone contract:** Confirm the skill does not leak runtime dependencies on external skills, slash commands, or workflow metadata into its outputs.

Present a concise findings overview grouped by severity: **Must Fix**, **Should Tighten**, **Minor / Nice to Have**. Give each finding a sequential ID (`F1`, `F2`, ...), its location, and a 1–2 line summary. If no issues are found, say so and stop without editing.

## Phase 2: Decide fixes (multiple rounds)

Work through findings in severity order across multiple rounds, batching 3–5 independent findings per round (split a round further when a fix depends on an earlier choice).

- Use an interactive question tool if available. If none exists, present the round as formatted Markdown; if the tool caps questions per call, split the round across consecutive calls.
- Ask one focused question per finding with its ID, section location, a 1-line problem summary, and concrete options: the recommended fix first labeled `(Recommended)`, then 1–2 realistic alternatives, plus a "Leave as-is / Skip" option where relevant.
- At the start of each new round, briefly list the decisions locked in from previous rounds.
- Record each decision (accepted, alternative, or skipped).

## Phase 3: Apply and summarize

1. Show a short recap of the accepted fixes and apply exactly those approved edits to `$skill/SKILL.md` and any approved files inside `$skill/`. Preserve the skill's existing directory name and frontmatter `name`; do not rename it. If no fixes were accepted, report that and stop without editing.
2. Summarize what changed and report the before/after line count for each edited file.
