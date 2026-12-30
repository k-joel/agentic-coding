---
name: create-fold-report
description: Generates a fold report comparing a base artifact with a comparable donor artifact. It explains the base's purpose, philosophy and why, analyzes the donor's strengths and weaknesses, finds gaps, and recommends what to fold in with a concrete adoption plan. Use when the user wants to fold, merge or absorb improvements from one artifact into another, or compare two comparable artifacts such as skills, documents, projects, workflows or specs to decide what one should borrow from the other — for example when asked to fold X into Y, create a fold report, or identify what to take from X into Y. Report only; never edits the analyzed artifacts.
---

# Create Fold Report

A fold report compares two comparable artifacts: a **base** (the one to keep and improve) and a **donor** (the one to borrow from). It explains the base's core problem and philosophy, analyzes the donor, finds gaps and improvements, and recommends what to fold in, how to adapt it, and how to implement it.

## Variables

- `<base>` = the artifact to keep and improve (Y in "fold X into Y")
- `<donor>` = the artifact to borrow improvements from (X in "fold X into Y")
- `<base-slug>` = short lowercase kebab-case label for `<base>` used in the report filename
- `<donor-slug>` = short lowercase kebab-case label for `<donor>` used in the report filename
- `<folder>` = output folder for the report (user-supplied, or the default chosen in §2)
- `<report-file>` = final report path resolved in §2
- `<report-date>` = session date in `YYYY-MM-DD` format for the report header
- `<question>` = ask the user a question with the built-in question tool (split calls when it caps questions per call); if no interactive question tool exists, present the same question as formatted Markdown

## 1. Resolve the inputs and constraints

- Identify `<base>` and `<donor>` from the request — names, paths, URLs, attachments or descriptions. `<base>` is the artifact to keep and improve (Y in "fold X into Y"); `<donor>` is where improvements may come from (X in "fold X into Y"). They must be comparable kinds of thing (skill, document, project, workflow, spec, or similar). If the artifacts are not comparable, use `<question>` to ask whether to proceed with a limited comparison; if so, record the mismatch under Open questions and evidence limits.
- If either input is missing, ambiguous, both point to the same artifact, or the roles are unclear, use `<question>` before analyzing. Batch related questions in one message, do not ask for preferences that have sensible defaults, and proceed without waiting for approval once inputs are clear.
- If a must-keep constraint is likely to change the recommendation and the user has not stated one, ask for it in the same round.
- Read both artifacts fully enough to understand their purpose, structure and reasoning. Follow files they point to when those are part of the contract. If something is missing or unreadable, say so in the report and limit claims accordingly; if an entire input is unreadable, ask for a usable copy instead of producing a hollow report.
- User constraints (what to keep, what to ignore, labels, output path) override inference. Record assumptions instead of inventing constraints.

## 2. Resolve the report file

- **User gives a file path:** set `<report-file>` to that path, resolving relative paths from the working directory and creating parent folders.
- **User gives a folder:** set `<folder>` to that folder, resolving relative paths from the working directory and creating it if missing; set `<report-file>` to `<folder>/fold-report-<base-slug>-<donor-slug>.md`.
- **Neither:** in the working-directory root, use the first existing directory in this order as `<folder>`: `artifacts/`, `.artifacts/`, `temp/`, `.temp/` (skip candidates that are files). If none exists, create `artifacts/` and use it. Set `<report-file>` to `<folder>/fold-report-<base-slug>-<donor-slug>.md`.
- **Slugs:** short lowercase kebab-case labels from the `<base>` and `<donor>` names, or from path basenames when no label is given (drop extensions and trailing separators; collapse any other characters to `-`). Use user-supplied labels when given; never let a label contain path separators.
- **Never overwrite.** If `<report-file>` exists, append `-2`, then `-3`, ... to the name before the extension until it is free, and tell the user the final `<report-file>`.

## 3. Understand the base: why before what

Before judging anything, build a model of the base as a solution to a problem:

- **Core problem and success:** what job it exists for, for whom, what outcome counts as success, and which constraints (environment, ownership, correctness, simplicity, portability, safety, ...) shape the design.
- **Philosophy and why:** its core principles and workflow; why each major component, step or rule exists; what would break without it; and what it deliberately does not do. Separate essential design decisions from incidental details. When the philosophy is implicit, infer it from structure, templates, tests, examples and docs, and say that it is inferred.
- **Must-preserve constraints:** list user-stated must-keeps separately from inferred core invariants. These are the yardstick for every recommendation.
- **Evidence:** ground claims in concrete evidence (file, section, line, short quote) and mark uncertain interpretations as uncertain. Never invent a philosophy the artifact does not support.

## 4. Understand the donor

- Give a compact overview of the donor's purpose, core problem, workflow or model, structure and assumptions. Say whether it is incrementally richer than the base or structurally different.
- Identify key strengths and weaknesses with evidence. Judge them against both the donor's own purpose and the base's problem. Separate intrinsic strengths from environment-, tool- or scale-specific advantages that may not transfer.

## 5. Compare, find gaps, and judge the fit

- Compare base and donor on the dimensions that matter to the base's core problem (workflow stages, principles, coverage, quality, failure handling, ...). For each, give both sides and a grounded judgement of what works and what doesn't.
- **Gaps:** needs of the base's core problem that the base does not cover and the donor does. For each, name the root issue (not merely a missing feature), its consequences in the base, the donor's coverage with evidence, and whether the base's philosophy blocks the fix or is orthogonal to it.
- **Improvements:** donor ideas that help the base on its own terms. Ignore mere feature differences that address no base-grounded problem.
- **Judge structure explicitly:** when evidence shows the donor's structure or approach is clearly stronger or cleaner for the base's core problem, recommend structural adoption or restructuring even if the base still works. Explain what the donor's structure fixes, which base philosophy or workflow it affects, and why the gain outweighs the cost. User must-keep constraints win.
- **Adapt, don't copy:** restate every recommendation in the base's context — the problem it solves, how it fits the base's workflow and vocabulary, what must change to make it fit, and what to leave behind. Reject ideas that cannot be adapted without breaking a must-keep constraint. Also name good donor ideas that should not be folded (out of scope, conflicts, non-transferable assumptions, needless complexity).

## 6. Fold report format

Write the report in Markdown with these headings in this order, using `<report-date>` when the session date is available. When a section truly does not apply, say so briefly rather than deleting or padding it.

   ````markdown
   # Fold Report: <base> ← <donor>

   _<report-date>_

   ## 1. Summary
   <What the base is, the core problem it solves, and the overall judgement in 2–4 sentences.>
   1. <Highest-priority recommendation — one line>
   2. ...

   ## 2. Base: purpose, philosophy and why
   - **Core problem and success:** ...
   - **Must keep (user-stated):** ...
   - **Core invariants (inferred):** ...
   ### How it works and why
   <Each major component/step/rule: what it does, why it exists, what breaks without it, what it deliberately excludes.>
   ### Assumptions, limits and failure modes

   ## 3. Donor overview
   ### Purpose and workflow
   ### Strengths
   ### Weaknesses

   ## 4. Comparison
   | Dimension | Base | Donor | Judgement |
   |---|---|---|---|
   | ... | ... | ... | ... |

   ### What works and what doesn't

   ## 5. Gaps and opportunities
   <For each finding: root gap in the base, evidence and consequences, donor coverage with evidence, fit with the base's philosophy and constraints, verdict (fold / adapt / structural / reject).>

   ## 6. Recommended folds
   ### 1. <Recommendation> — priority: <high|medium|low>
   - **Problem it solves:** ...
   - **Donor origin:** ...
   - **Why it fits:** <how it respects the base's philosophy and constraints; what not to copy>
   - **What changes:** ...
   - **Adoption plan:**
     1. <Exact base file/section to change and what to add, edit or remove; ordering and dependencies.>
     2. ...
     - **Done check:** <observable check that the fold is complete and working.>
   - **Risks and trade-offs:** ...
   - **Confidence and assumptions:** ...

   ### Structural recommendation
   <When the donor's structure is clearly stronger for the base's core problem: what to restructure, evidence, affected philosophy/workflow, why the gain outweighs the cost, ordered migration steps, and what to keep from the base. Otherwise state briefly that no structural change is warranted.>

   ## 7. Do not fold
   <Donor ideas that should not be adopted, each with the reason.>

   ## 8. Additional Comments
   <Anything else worth recording: additional observations, caveats, ideas, or recommendations that do not belong in the sections above.>

   ## 9. Open questions and evidence limits
   <Unread areas, missing context, uncertain inferences, questions for the user.>
   ````

- Number the recommendations to match the summary and order them by expected value to the base's core problem (impact against the gap, confidence, effort).
- Make every adoption plan concrete enough to execute without redoing the analysis; a recommended structural change gets its own full plan.
- Ground non-obvious claims with concrete evidence (paths, sections, lines, short quotes) and label inference as inference.

## 7. Working rules and completion

- Report only: never modify `<base>`, `<donor>`, or any other project file. `<report-file>` is the single write.
- Never invent evidence, quotes, files or constraints. State what was not examined and keep observation separate from inference.
- Every recommendation needs a base-grounded problem and a concrete fit with the base; keep the report in the base's vocabulary and free of donor-specific domain or tooling assumptions.
- After writing, read the report back to confirm it is complete, then reply with `<report-file>`, 2–4 key findings, and any assumptions or open questions. Do not start executing the fold plan unless the user asks; execution is a separate task.
