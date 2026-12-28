---
name: create-fold-report
description: Generates a fold report comparing a source artifact with a comparable target artifact. It explains the source's purpose, philosophy and why, analyzes the target's strengths and weaknesses, finds gaps, and recommends what to fold in with a concrete adoption plan. Use when the user wants to fold, merge or absorb improvements from one artifact into another, or compare two comparable artifacts such as skills, documents, projects, workflows or specs — for example when asked to fold X into Y, create a fold report, or identify what to take from X into Y. Report only; never edits the analyzed artifacts.
---

# Create Fold Report

A fold report compares two comparable artifacts: a **source** (the one to keep and improve) and a **target** (the one to borrow from). It explains the source's core problem and philosophy, analyzes the target, finds gaps and improvements, and recommends what to fold in, how to adapt it, and how to implement it. Never edit either artifact; the report file is the only write.

## 1. Resolve the inputs and constraints

- Identify `$source` and `$target` from the request — names, paths, URLs, attachments or descriptions. The source is what should improve; the target is where improvements may come from. They must be comparable kinds of thing (skill, document, project, workflow, spec, or similar). If the roles are reversed or unclear, confirm which is which.
- If either input is missing, ambiguous, or both point to the same artifact, ask one concise question before analyzing. If a must-keep constraint is likely to change the recommendation and the user has not stated one, ask for it in the same round. Batch questions in one message, do not ask for preferences that have sensible defaults, and proceed without waiting for approval once inputs are clear.
- Read both artifacts fully enough to understand their purpose, structure and reasoning. Follow files they point to when those are part of the contract. If something is missing or unreadable, say so in the report and limit claims accordingly; if an entire input is unreadable, ask for a usable copy instead of producing a hollow report.
- User constraints (what to keep, what to ignore, labels, output path) override inference. Record assumptions instead of inventing constraints.

## 2. Resolve the report file

- **User gives a file path:** use it, resolving relative paths from the working directory and creating parent folders.
- **User gives a folder:** write `<folder>/fold-report-<source-slug>-<target-slug>.md`.
- **Neither:** in the working-directory root, use the first existing directory in this order: `artifacts/`, `.artifacts/`, `temp/`, `.temp/` (skip candidates that are files). If none exists, create `artifacts/`.
- **Slugs:** short lowercase kebab-case labels from the source and target names, or from path basenames when no label is given (drop extensions and trailing separators; collapse any other characters to `-`). Use user-supplied labels when given; never let a label contain path separators.
- **Never overwrite.** If the resolved file exists, append `-2`, then `-3`, ... to the name before the extension until it is free, and tell the user the final path.

## 3. Understand the source: why before what

Before judging anything, build a model of the source as a solution to a problem:

- **Core problem and success:** what job it exists for, for whom, what outcome counts as success, and which constraints (environment, ownership, correctness, simplicity, portability, safety, ...) shape the design.
- **Philosophy and why:** its core principles and workflow; why each major component, step or rule exists; what would break without it; and what it deliberately does not do. Separate essential design decisions from incidental details. When the philosophy is implicit, infer it from structure, templates, tests, examples and docs, and say that it is inferred.
- **Must-preserve constraints:** list user-stated must-keeps separately from inferred core invariants. These are the yardstick for every recommendation.
- **Evidence:** ground claims in concrete evidence (file, section, line, short quote) and mark uncertain interpretations as uncertain. Never invent a philosophy the artifact does not support.

## 4. Understand the target

- Give a compact overview of the target's purpose, core problem, workflow or model, structure and assumptions. Say whether it is incrementally richer than the source or structurally different.
- Identify key strengths and weaknesses with evidence. Judge them against both the target's own purpose and the source's problem. Separate intrinsic strengths from environment-, tool- or scale-specific advantages that may not transfer.

## 5. Compare, find gaps, and judge the fit

- Compare source and target on the dimensions that matter to the source's core problem (workflow stages, principles, coverage, quality, failure handling, ...). For each, give both sides and a grounded judgement of what works and what doesn't.
- **Gaps:** needs of the source's core problem that the source does not cover and the target does. For each, name the root issue (not merely a missing feature), its consequences in the source, the target's coverage with evidence, and whether the source's philosophy blocks the fix or is orthogonal to it.
- **Improvements:** target ideas that help the source on its own terms. Ignore mere feature differences that address no source-grounded problem.
- **Judge structure explicitly:** when evidence shows the target's structure or approach is clearly stronger or cleaner for the source's core problem, recommend structural adoption or restructuring even if the source still works. Explain what the target's structure fixes, which source philosophy or workflow it affects, and why the gain outweighs the cost. User must-keep constraints win.
- **Adapt, don't copy:** restate every recommendation in the source's context — the problem it solves, how it fits the source's workflow and vocabulary, what must change to make it fit, and what to leave behind. Reject ideas that cannot be adapted without breaking a must-keep constraint. Also name good target ideas that should not be folded (out of scope, conflicts, non-transferable assumptions, needless complexity).

## 6. Fold report format

Write the report in Markdown with these headings in this order. When a section truly does not apply, say so briefly rather than deleting or padding it. Include the date when the session date is available.

   ````markdown
   # Fold Report: <source> ← <target>

   _<YYYY-MM-DD>_

   ## 1. Summary
   <What the source is, the core problem it solves, and the overall judgement in 2–4 sentences.>
   1. <Highest-priority recommendation — one line>
   2. ...

   ## 2. Source: purpose, philosophy and why
   - **Core problem and success:** ...
   - **Must keep (user-stated):** ...
   - **Core invariants (inferred):** ...
   ### How it works and why
   <Each major component/step/rule: what it does, why it exists, what breaks without it, what it deliberately excludes.>
   ### Assumptions, limits and failure modes

   ## 3. Target overview
   ### Purpose and workflow
   ### Strengths
   ### Weaknesses

   ## 4. Comparison
   | Dimension | Source | Target | Judgement |
   |---|---|---|---|
   | ... | ... | ... | ... |

   ### What works and what doesn't

   ## 5. Gaps and opportunities
   <For each finding: root gap in the source, evidence and consequences, target coverage with evidence, fit with the source's philosophy and constraints, verdict (fold / adapt / structural / reject).>

   ## 6. Recommended folds
   ### 1. <Recommendation> — priority: <high|medium|low>
   - **Problem it solves:** ...
   - **Target origin:** ...
   - **Why it fits:** <how it respects the source's philosophy and constraints; what not to copy>
   - **What changes:** ...
   - **Adoption plan:**
     1. <Exact source file/section to change and what to add, edit or remove; ordering and dependencies.>
     2. ...
     - **Done check:** <observable check that the fold is complete and working.>
   - **Risks and trade-offs:** ...
   - **Confidence and assumptions:** ...

   ### Structural recommendation
   <When the target's structure is clearly stronger for the source's core problem: what to restructure, evidence, affected philosophy/workflow, why the gain outweighs the cost, ordered migration steps, and what to keep from the source. Otherwise state briefly that no structural change is warranted.>

   ## 7. Do not fold
   <Target ideas that should not be adopted, each with the reason.>

   ## 8. Additional Comments
   <Anything else worth recording: additional observations, caveats, ideas, or recommendations that do not belong in the sections above.>

   ## 9. Open questions and evidence limits
   <Unread areas, missing context, uncertain inferences, questions for the user.>
   ````

- Number the recommendations to match the summary and order them by expected value to the source's core problem (impact against the gap, confidence, effort).
- Make every adoption plan concrete enough to execute without redoing the analysis: point at exact source files or sections, describe the intended add, edit or remove, note order and dependencies, and name a done check. A recommended structural change gets its own full plan. The report remains a plan; do not perform its steps.
- Ground non-obvious claims with concrete evidence (paths, sections, lines, short quotes) and label inference as inference.

## 7. Working rules and completion

- Report only: never modify the source, target, or any other project file. The report file is the single write.
- Never invent evidence, quotes, files or constraints. State what was not examined and keep observation separate from inference.
- Every recommendation needs a source-grounded problem and a concrete way it fits the source. No target feature is copied wholesale; keep the report in the source's vocabulary and free of domain or tooling assumptions.
- After writing, read the report back to confirm it is complete, then reply with the final path, 2–4 key findings, and any assumptions or open questions. Do not start executing the fold plan unless the user asks; execution is a separate task.
