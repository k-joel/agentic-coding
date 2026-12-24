---
name: write-readme
description: Creates or updates a concise, user-facing README.md that takes a new reader from "What is this?" to a working first result, following the bundled README best practices guide. Use when the user invokes `/write-readme` or asks to write, rewrite, audit, or update a README, improve a project's user-facing documentation, or prepare a repository README for publishing or launch. Automatically detects create, update, or review mode, preserves accurate existing content, and verifies commands, links, claims, and rendering. Do not use for contributor docs, API reference docs, changelogs, docs sites, launch posts, profile READMEs, or simple one-line typo edits.
---

# Write README

Write a concise, human-readable `README.md` that takes a new reader from "What is this?" to a working first result.

Read [references/readme-best-practices.md](references/readme-best-practices.md) in full before drafting or editing. That guide is authoritative for README content, audience and positioning, section order, templates, formatting, badges, verification, and pitfalls; when other guidance or project conventions conflict with it, follow the guide.

Detect the mode automatically from the request and the repository in this order:

1. `review` — the user asks for an audit, review, or evaluation without asking for edits; report findings and make no changes unless the user then asks for a rewrite.
2. Otherwise resolve the target README with the [Output file](#output-file) scan:
   - `create` — the resolved target does not exist; draft it from scratch, carrying over accurate content if consolidating an existing copy.
   - `update` — the resolved target exists; read it in full, keep what is still accurate, and edit in place.

Do not ask the user to choose a mode. Ask a concise clarifying question only when a decision or fact cannot be grounded in the repository (for example, audience or adoption path, project status, alternatives, legal or policy constraints, missing license, or multiple README targets).

## Shared rules

### Output file

- Use the filename `README.md` at the repository root, following the guide's [Formatting](references/readme-best-practices.md#4-formatting) rules; in a monorepo, a request that targets a package uses that package's `README.md`.
- Scan the repository for existing `README.md` files, including the root, docs folders, and package directories. If one root file exists, use it. If several are relevant, ask which file is authoritative or, in a monorepo, whether the request targets a package README; keep the root README as a router to per-package READMEs.
- If a README exists only under another path (such as `.github/README.md` or `docs/README.md`), prefer one root `README.md` and ask before creating a second rendered copy. If the user chooses the root file, use it as the resolved target and carry over the existing file's accurate content.
- Read an existing README in full before touching it and keep accurate content. Never copy a template straight over an existing README.
- Treat `TODO: <question>` as a temporary drafting marker, not shippable content: resolve it or report it as an open question, and remove every placeholder and TODO before finishing.
- Keep the README accurate in the same change that alters behavior when the request covers that change; do not copy facts that go stale.

### Verification

- Verify every factual claim against its source, and run the documented install and quick start from a clean environment or container as the guide requires in [How to generate a README](references/readme-best-practices.md#5-how-to-generate-a-readme), keeping claims current per [Keeping it accurate](references/readme-best-practices.md#6-keeping-it-accurate).
- Run every documented command and compile or typecheck code samples. When credentials or hardware block execution, validate flags against real `--help` output and mark the command unverified rather than claiming it ran. If execution is impossible in the environment, say so plainly and ask the user to run the sequence; never mark a check passed on inspection.
- Report any open questions, claims you could not verify, and factual material moved out of the README.

## Mode: `create`

Create `README.md` when the resolved target does not exist.

1. Confirm the [Output file](#output-file) scan resolved a target that does not exist; if the resolved target already exists, switch to `update` and preserve its accurate content.
2. Define the reader and their first task, establish the adoption path, and identify alternatives readers already know per the guide's [How to generate a README](references/readme-best-practices.md#5-how-to-generate-a-readme). If positioning is unclear, draft three candidate one-liners on different axes, present their trade-offs and a recommendation, and wait for the user's choice before drafting; use the chosen positioning consistently.
3. Collect facts from the repository following the guide's fact list: agent instructions, existing docs, package manifests for real runtime requirements and versions, the license file, command `--help` output, configuration and example environment files, examples, tests, releases, recent issues and recurring questions, and CI workflows. Find and open every document before linking it. Never invent commands, flags, links, versions, or numbers.
4. Draft in the guide's section order using its template, applying its content boundaries, audience guidance, and project-type usage guidance. State limitations and when not to use the project. Where information is missing, write `TODO: <question>` and list all TODOs at the end; include only commands, options, links, and features found in the repository. Note contributor material you left out and where it belongs.
5. Hunt jargon: list every term a newcomer would not know, then replace or define each one.
6. Verify the draft per [Verification](#verification) and the guide, including linked documents, links, images, alt text, badges, and every place the README renders. Fix every gap until the path runs end to end with no undocumented step.
7. Run the cold-reader test from the guide if a fresh person or agent with no repository context is available; fix any wrong answers and note the check if unavailable.
8. Cut: move contributor material to its proper document or tell the owner where it should move, delete empty sections and any remaining placeholders, and remove duplication. Run the [Final prose cleanup pass](#final-prose-cleanup-pass).
9. Run the [Verification checklist](#verification-checklist), then report the README path, any open questions, relocated material, and suggested repository furniture changes.

## Mode: `update`

Edit the resolved existing `README.md` in place, preserving accurate content.

1. Confirm the reader, adoption path, and positioning still match the project; ask only about facts the repository cannot answer.
2. Refresh facts from the repository and collect the change since the README was last accurate, including code behavior, manifests, commands, links, and docs. Verify existing commands and claims against the source rather than trusting the old text.
3. Identify concrete gaps against the guide's rules and checklist: wrong or stale claims, broken install or quick start, jargon, missing limitations or status, contributor material, empty sections, missing license or help path, and render or badge problems. State the diagnosis and get the user's agreement before making a large rewrite.
4. Edit the README in place following the guide. Keep accurate sections intact. Move overflow or contributor material to docs with a pointer, or report what should move. Where information is missing while drafting, use a `TODO: <question>` marker per the [Output file](#output-file) rule.
5. Verify and test again per [Verification](#verification) and the guide, including changed links, badges, and render targets. If a fresh reader is available, rerun the cold-reader test. Run the [Final prose cleanup pass](#final-prose-cleanup-pass).
6. Compare against the original text to confirm accurate existing content and facts were not lost, note any removed material moved to docs or genuinely obsolete, then run the [Verification checklist](#verification-checklist) and report what changed, what moved, and any open questions.

## Mode: `review`

When the user asks for an audit, review, or evaluation without asking for edits, do not modify files. If no `README.md` exists, report that instead of reviewing an absent file.

1. Read the README, then gather evidence from the repository: manifests for real requirements, license file, command help, config and examples, recent commits, issues, and referenced docs.
2. Evaluate the README against the guide's rules and [Checklist before publishing](references/readme-best-practices.md#8-checklist-before-publishing). Run documented commands where safe and follow [Verification](#verification) for blocked checks. Check links, badge URLs, alt text, and the registry or mirror render where applicable.
3. Report prioritized findings with evidence — line references, quoted sentences, or command output — and separate verified facts from unconfirmed ones. Lead with problems that block a new reader from deciding or getting a working result (identity/summary, install and quick start, claim accuracy, honest status, reachable license), then positioning and differentiation, then presentation. Do not lead with the cheapest cosmetic fix such as a badge row. If the README is not the bottleneck (for example, the real problem is distribution, contributor onboarding, or a docs site), say so and point to the right surface.
4. If the user then asks for a rewrite, agree on the diagnosis and scope first; fixing prose while preserving a broken install fixes nothing. A rewrite of an existing README follows `update` mode.

## Verification checklist

- [ ] Mode and resolved path match the [Output file](#output-file) resolution: `review` made no changes, `create` was used only for a target that did not exist, and `update` edited the resolved existing `README.md`.
- [ ] The guide's [Checklist before publishing](references/readme-best-practices.md#8-checklist-before-publishing) passes.
- [ ] [Verification](#verification) completed for every command, claim, sample, link, image, badge, and render target; any unexecuted sequence was explained and the user asked to verify it.
- [ ] `update`: comparison with the original README confirms accurate existing content was preserved and removed factual material was moved to docs or is genuinely obsolete and reported.
- [ ] If a fresh reader was available, the cold-reader check was run and wrong answers were fixed (or the check was noted as unavailable).
- [ ] The [Final prose cleanup pass](#final-prose-cleanup-pass) ran where required and preserved structure, commands, facts, links, and code.
- [ ] Open questions, relocated material, and repository furniture suggestions were reported to the user.

## Final prose cleanup pass

Run this pass after the README text is written or edited (after creating `README.md` or applying the `update` edits). In `update` mode, apply it to the new or edited prose; leave accurate untouched passages alone unless the user asked for a full rewrite. In `review` mode, do not run it.

1. Look for and load the `write-for-humans` skill, then run its cleanup pass on the new or edited README prose.
2. If `write-for-humans` is unavailable, look for and load a similar prose-cleanup skill such as `humanizer` or `unslop`.
3. If no cleanup skill is available, do a best-effort cleanup pass for natural prose using the guidance below.

Keep facts, numbers, versions, dates, commands, flags, defaults, environment variables, config keys, endpoints, symbols, file paths, links, URLs, code spans and blocks, badge URLs, screenshot paths and alt text, license names, and section headings and order unchanged; this pass changes wording only. Preserve README structure and markers exactly. Do not add facts, examples, sections, or claims. Do not guess to fill a missing fact; report it as an open question instead.

Writing and tone guidance:

- Write from the reader's point of view in a neutral, matter-of-fact tone.
- State what the project does and who it is for first; describe capabilities in terms of what the user can do.
- Explain why a limitation or trade-off matters when that is not obvious.
- Match the project's established voice and style; prefer plain present-tense statements about the current state.
- **Substance:** Follow the guide's [Features and limitations](references/readme-best-practices.md#features-and-limitations) rules, naming the specific feature, command, setting, platform, or behavior instead of vague praise.
- **Structure:** Drop "not X, it's Y" contrasts, forced threes, announcement lead-ins ("It's worth noting"), rhetorical questions, summary wrap-ups, and repetition.
- **Words:** Prefer plain verbs (`use`, `start`, `run`, `install`, `fix`, `add`) over inflated phrasing (`enhance`, `leverage`, `streamline`, `seamlessly`, `robust`, `empower`, `unlock`). Trim filler modifiers and unexplained jargon.
- **Read check:** Verify each paragraph and bullet reads directly and plainly on its own, with no leftover drafting, commit-log, or agent phrasing, and that every sentence helps a reader decide, install, use, get help, or check the license.
