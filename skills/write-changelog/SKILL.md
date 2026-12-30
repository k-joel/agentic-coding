---
name: write-changelog
description: Creates or updates a concise, user-facing CHANGELOG.md following Keep a Changelog 2.0.0. Use when the user invokes `/write-changelog` or asks to write, update, or backfill a changelog, draft changelog entries from git history, or add changes to Unreleased. Automatically initializes a new CHANGELOG.md when none exists and otherwise appends user-relevant entries under Unreleased while preserving existing entries and release history. Do not use for GitHub Release posts or announcements, promoting `Unreleased` entries into a dated release heading, tagging or publishing releases, setting up changelog automation, or simple one-line typo edits.
---

# Write Changelog

Write a concise, human-readable `CHANGELOG.md` grounded in the codebase, shipped behavior, and git history.

## Variables

- `<changelog-path>` = resolved path of the target `CHANGELOG.md` for the project or component being changed.

Before choosing a mode, identify the target project or component (ask only when the request does not identify one and the repository layout leaves it ambiguous). Check the target for an alternate history file (`HISTORY`, `HISTORY.md`, `NEWS`, `NEWS.md`, `RELEASES`, `RELEASES.md`, or `CHANGES.md`). If one exists and no `CHANGELOG.md` does, ask whether to rename it to `CHANGELOG.md`; if the user declines, stop without creating a second changelog.

Detect the mode from whether the target has a `CHANGELOG.md` (see [Output file](#output-file) for locating it):

- `create` — none exists; create it from scratch.
- `update` — one exists; add new user-relevant changes under `Unreleased`.

Do not ask the user to choose a mode. Ask a concise clarifying question only when a decision cannot be grounded in the repository (for example, ambiguous audience, unclear user impact, or an unidentified target when several project or component changelogs exist).

## Shared rules

Read [references/changelog-best-practices.md](references/changelog-best-practices.md) before drafting or editing; it owns the detailed rules, examples, anti-patterns, and complete example. Use §3 for file naming and location, §4–§5 for format and change types, §6 for entry wording, §7–§10 for `Unreleased`, versions, breaking changes, and yanked releases, §11–§12 for large changelogs, monorepos, and links, and §13–§14 for anti-patterns and the full example. The gates below are hard constraints.

### Output file

- Use the filename `CHANGELOG.md` exclusively for the target project or component. Do not keep `HISTORY`, `NEWS`, or `RELEASES` as a canonical filename.
- Resolve the target project or component before scanning. Scan only tracked/project files within that scope (or a walk that honors `.gitignore`), excluding dependency, vendor, build, VCS, and ignored directories such as `node_modules`, `.venv`, `vendor`, `dist`, and `build`.
- If exactly one project `CHANGELOG.md` exists in scope, use it. If several project or component files exist and the target is not identified, ask which project or component to update; do not treat another component's file as globally authoritative.
- If none exists, follow the location documented by the project (README, repository instruction files such as `CONTRIBUTING.md` or `AGENTS.md`, or docs); if none is documented, place it in the target project's root.
- If an existing file and a documented convention disagree on location, ask which is authoritative.
- In `update` mode, edit only `<changelog-path>` and never create a second changelog for the same project or component.
- For large changelogs and monorepos, follow reference §11.

### Audience

- Identify the intended reader from the README, docs, manifests, UI/CLI, and source code: end users, integrators/developers, operators, or a mix.
- Write in the reader's vocabulary and describe what they can observe or do; omit internal jargon, implementation details, and architecture explanations. Follow reference §6 for entry wording.
- Do not link to or reference internal documentation such as ADRs, design docs, or internal issues. Link only to public, reader-facing resources, and keep each entry and the changelog standalone and understandable without access to internal docs.

### Format

Follow Keep a Changelog 2.0.0 and the reference's structure, templates, and examples (§4–§5, §7–§12).

- Follow reference §4 for the overall order, preamble, headings, version summaries, and link definitions. The preamble names Keep a Changelog 2.0.0, the versioning scheme, and the interface the versioning covers.
- Keep `## [Unreleased]` above all version sections, even when empty. Follow reference §4–§5 and §8 for ISO 8601 dates, newest-first ordering, the six types in canonical order, first-match classification, and calendar or continuous releases; omit empty categories.
- Follow reference §9 for breaking changes, deprecations, and removals. Begin breaking entries with `**Breaking:**` under their type, state what breaks in terms of the versioned interface, and include a short upgrade step or link a public, reader-facing migration guide or release notes when steps are long. Start vulnerability entries with the CVE identifier when one exists (`**Breaking:**` first if also breaking).
- Keep yanked releases in the file with `[YANKED]` after the date. Follow reference §10 for corrections; editing released sections is outside this skill's update workflow.
- Define version links once at the bottom using real tag or comparison URLs, and keep URLs out of headings; omit a definition until a real hosted repository or tag exists. Optional public issue, pull request, and contributor links follow reference §12.
- Never invent URLs, tags, dates, issue numbers, links, or unverified numbers or performance claims. Split work with two distinct effects into separate entries.

### Selecting changes

A change is notable when readers would want to know about it: it affects what they can do, see, or rely on, or what they must do to upgrade. Always include deprecations, removals, breaking changes, and vulnerability fixes. Follow reference §1 and §6 for what to include and exclude; judge changes by what the code does, not by file name or directory, collapse fixup, revert, and follow-up commits into one net outcome, and never invent unverified numbers, performance gains, or links.

## Mode: `create`

Create `CHANGELOG.md` from scratch when the target project or component has none.

1. Confirm the [Output file](#output-file) scan found no existing `CHANGELOG.md` in the target scope; if the target has one, switch to `update` mode.
2. Resolve release scope and versions:
   - Check whether the project uses continuous releases (documented in README, docs, the changelog preamble, or stated by the user). If so, create no version headings or tag ranges: put content under `## [Unreleased]`, begin each entry with its `YYYY-MM-DD` date, list newest first within each type, and state the continuous-release approach in the preamble instead of naming a versioning scheme. Follow reference §8.
   - Otherwise inspect repository tags (`git tag`), filtering to version tags that mark published releases, including published pre-releases; ignore deploy, test, and non-version tags. If publication status is unclear, ask the user. Fall back to manifest files (`package.json`, `pyproject.toml`, `Cargo.toml`, and similar) if no published release tags exist.
   - If release tags exist, ask whether to document only the current release or backfill prior tagged releases.
   - For a single current release with a tag or manifest version, keep an empty `## [Unreleased]` section above `## [X.Y.Z] - YYYY-MM-DD`. Use the tag date; without a tag, use the version-bump commit or manifest date if discoverable. If no accurate release date is available, ask the user or keep the content under `## [Unreleased]` instead of inventing a date.
   - For backfilling, create one `## [X.Y.Z] - YYYY-MM-DD` section per release tag, newest first by release date, using each tag's date, with `## [Unreleased]` at the top. If a release has no notable changes, give it a heading and a one-line summary saying so.
   - If untagged with no manifest version (and not continuous), place content directly under `## [Unreleased]` with no version heading.
3. Inspect the codebase for ground truth: README, docs, manifests, public APIs, CLI/UI, configuration, and shipped features. Ignore tests and developer tooling.
4. Review `git log` to identify shipped capabilities. For a single current release, inspect the diff since the previous release tag (or full history for an initial release); when backfilling, use each release tag range; for continuous releases, review changes since the last recorded entry or the appropriate recent history. Ignore incremental churn and pre-release bug fixes.
5. Draft following [Shared rules](#shared-rules) and the reference.
6. Write the new file at `<changelog-path>`.
7. Run the [Final prose cleanup pass](#final-prose-cleanup-pass) on the new prose.
8. Run the [Verification checklist](#verification-checklist).

## Mode: `update`

Add new user-relevant changes under `## [Unreleased]` in the existing `CHANGELOG.md`. This mode never promotes `Unreleased` entries into a dated release heading; if the user asks for a specific version's release heading, update `Unreleased` and state that creating the dated release heading is out of scope.

1. Read the entire resolved `<changelog-path>`, including existing `Unreleased` entries, so new entries do not duplicate them.
2. Determine the change range:
   - If the project uses continuous releases (documented in README, docs, the changelog preamble, or stated by the user), inspect changes since the last dated `Unreleased` entry or, if that baseline is unclear, since the last commit touching `<changelog-path>` or the user-provided baseline. Do not look for a version heading or tag, and do not edit earlier dated entries.
   - Otherwise find the git tag matching the newest released version heading (`vX.Y.Z`, `X.Y.Z`, or the project's tag pattern). If no tag matches, locate the commit that introduced the heading or ask the user for the baseline. If no release exists yet, diff since the last commit touching `<changelog-path>`, or ask the user if still unclear.
   - Inspect `git log`, diffs, and staged or unstaged working-tree changes through the current state. Include PR titles and bodies when accessible (for example, via an available PR CLI); otherwise fall back to local git history.
   - Work from diffs rather than commit subjects alone. Confirm ambiguous, feature-flagged, or unobservable changes with the user before adding an entry.
3. Filter changes using [Selecting changes](#selecting-changes), keeping only entries a user cares about.
4. Prepare edits that preserve existing entries and release history:
   - Never edit, reword, or delete existing entries or release sections. Only insert new lines, except that existing `###` type blocks inside `## [Unreleased]` (heading plus its entries) may be moved together solely to restore canonical order; entry text stays unchanged.
   - If `## [Unreleased]` is missing, insert it after the header/preamble and before the newest release or, when there are no release sections, before any link definitions at the bottom (or at the end of the file if none exist).
   - Insert new bullets under the appropriate Keep a Changelog type inside `Unreleased`, adding any missing `###` heading in canonical order and omitting empty ones. For continuous releases, begin each new entry with its `YYYY-MM-DD` date and list newest first within each type; do not rewrite earlier dated entries.
5. Apply the edits to `<changelog-path>`.
6. Run the [Final prose cleanup pass](#final-prose-cleanup-pass) on the new entries only.
7. Compare the result against the original text read in step 1 to confirm no existing entry or release line was changed, reworded, or removed, and that any moved lines belong only to existing `###` type blocks within `Unreleased` restored to canonical order. Then run the [Verification checklist](#verification-checklist). `git diff -- <changelog-path>` is an optional cross-check when there were no pre-existing edits to the file.

## Verification checklist

- [ ] Target project/component and `<changelog-path>` match the [Output file](#output-file) scan: `create` only when the target had no existing file, `update` only the existing resolved file.
- [ ] New and edited content follows [Format](#format), [Selecting changes](#selecting-changes), and the reference.
- [ ] `update`: comparison with the original text shows no existing entry or release line changed, reworded, or removed, and no duplicate entry; only complete existing `###` type blocks within `Unreleased` may have moved to restore canonical order.
- [ ] The [Final prose cleanup pass](#final-prose-cleanup-pass) ran after writing with `write-for-humans`, a similar skill, or a best-effort fallback, and preserved structure and facts.

## Final prose cleanup pass

Run this pass after the changelog text is written (after creating `CHANGELOG.md` or applying the `update` edits). In `update` mode, apply it only to the new entries; never modify existing lines.

1. Look for and load the `write-for-humans` skill, then run its cleanup pass on the new changelog prose.
2. If `write-for-humans` is unavailable, look for and load a similar prose-cleanup skill such as `humanizer` or `unslop`.
3. If no cleanup skill is available, do a best-effort cleanup pass for natural prose using the guidance below.

Keep facts, numbers, dates, version identifiers, links, code spans, commands, and category assignments unchanged; this pass changes wording only. Preserve Keep a Changelog structure and markers exactly: headings, link definitions, one-bullet-per-change layout, `**Breaking:**`, `[YANKED]`, and CVE prefixes. Do not add facts, examples, or claims.

Writing and tone guidance:

- Write from the reader's point of view in a neutral, matter-of-fact tone.
- State the observable change and its user impact concisely. Aim for one line per entry.
- Explain why the change matters when that is not obvious.
- Match the existing file's tense on `update`. On `create`, choose one tense and keep it consistent across entries, following the project's existing style or the reference examples (descriptive present tense).
- **Substance:** Name the specific feature, command, endpoint, setting, or behavior. Cut vague lines ("various improvements", "bug fixes") and claims not backed by code or diffs.
- **Structure:** Drop "not X, it's Y" contrasts, forced threes, announcement lead-ins ("It's worth noting"), marketing hype, and summary wrap-ups.
- **Words:** Prefer plain verbs (`use`, `start`, `fix`, `add`) over inflated phrasing (`enhance`, `leverage`, `streamline`, `seamlessly`, `robust`). Trim filler modifiers and unexplained jargon.
- **Read check:** Verify each bullet reads directly and plainly on its own, with no leftover commit-log phrasing.
