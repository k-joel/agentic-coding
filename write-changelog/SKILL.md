---
name: write-changelog
description: Create or update a concise, user-facing CHANGELOG.md following Keep a Changelog. Use when asked to write a changelog from scratch (`init`), append user-relevant changes under Unreleased (`update`), or invoke `/write-changelog`. Inspects the codebase and git history, strips internal developer noise, applies human-writing style, and preserves existing release history on update.
argument-hint: "<init|update>"
---

# Write Changelog

Write a concise, human-readable `CHANGELOG.md` that tells users what changed and why it matters. Ground every claim in the current codebase, shipped behavior, and git history.

Read the mode from the first argument in `$ARGUMENTS`:

- `init` — create the changelog from scratch.
- `update` — append new user-relevant changes to the existing changelog under `Unreleased`.

If the mode is missing or unclear, ask which mode to use. Ask a concise clarifying question only when a decision cannot be grounded in the repository (for example, ambiguous audience, unclear user impact, or missing changelog during `update`).

## Shared rules

### Output file

- Name the file `CHANGELOG.md`.
- If a `CHANGELOG.md` already exists in the repository root or a dedicated documentation folder (for example `docs/CHANGELOG.md`), use that file.
- Otherwise follow the location documented by the project (README, `AGENTS.md`, or docs); if none is documented, store it in the repository root.
- If a root and a docs copy both exist, or an existing file and documented convention disagree, ask which one is authoritative.
- In `update` mode, modify only the existing file; never create a second changelog.
- Write the final result directly to the file.

### Audience

- Identify the intended reader from the README, docs, manifests, UI/CLI, and source code: end users, integrators/developers, operators, or a mix.
- Write in the audience's vocabulary and describe what they can observe or do. Omit developer-specific words, implementation details, and explanations.
- If the audience is genuinely ambiguous, ask before drafting.

### Writing style

- Write from the reader's point of view. Keep the tone neutral and matter-of-fact; never hype or overstate claims.
- Make each entry specific, concrete, and concise: state the observable change and its user impact in one line where possible.
- Match the existing file's tense and conventions on `update`. On `init`, use one tense consistently (default: present-tense imperative, such as `Add ...`, `Fix ...`). Never mix tenses in one file.
- Omit filler, marketing adjectives, vague entries ("various improvements"), forced triads, "not X but Y" contrasts, and summary wrap-ups.
- Before finalizing prose, load an available human-writing skill and apply it to new text: try `humanizer` first, then `unslop`, `human-writing`, or any similar human-writing skill. On `update`, do not rewrite preserved entries. If no such skill is available, read [references/humanizing-ai-writing-guide.md](references/humanizing-ai-writing-guide.md) and apply its editing passes.
- Consult [references/changelog-best-practices.md](references/changelog-best-practices.md) for format, categories, dates, anti-patterns, and the canonical template.

### Format

Follow Keep a Changelog structure:

```markdown
# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-03-15

### Highlights

- **Theme:** What users can now do, in one concrete sentence.

### Added

- Concise user-visible capability.
```

- Always place `## [Unreleased]` at the top, below the intro.
- Use ISO 8601 dates (`YYYY-MM-DD`) on version headings.
- Group entries under the six Keep a Changelog categories: `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`. Omit empty sections. When adding category headings in `update`, place them in that order.
- Prefix breaking changes with `**BREAKING:**` in the entry and state the replacement or migration path. Append `[YANKED]` to a yanked release heading, for example `## [0.0.5] - 2014-12-13 [YANKED]`.
- Do not invent URLs, issue numbers, or links. Omit internal or dead issue/PR references; include a link only if it is public, working, and matches an existing project convention.
- **Line budget:** keep each release or `Unreleased` section concise — aim for about 30 lines and never exceed 50, including headings and blank lines. For a single-release `init`, aim for under 30 lines for the entire file, with 50 as the absolute ceiling. Cut aggressively; every line must earn its place.

### Highlights

- `init`: include `### Highlights` for the major features of an initial or current release; on backfilled historical releases, include it only for major releases. Merge overlapping commits and minor items into high-level themes. Use bold lead-ins (`- **Theme:** ...`) or compact sub-bullets; keep them distinct from the full `Added` list.
- `update`: include `### Highlights` only when the change warrants it — for interesting new features or a major release. Otherwise omit it.
- Write highlights as plain user benefits, not marketing copy.

### Selecting changes

Include changes a user can observe:

- New features, endpoints, parameters, commands, or UI capabilities.
- Changed defaults, limits, timeouts, or error messages users match on.
- Supported runtime, platform, or engine versions.
- Behavioral side effects of refactors and newly documented behavior.
- Performance improvements only when backed by a real measurement.
- Breaking changes, deprecations, removals, and security fixes (in `update` mode).

Exclude changes with no user-visible surface:

- Internal refactors without observable effect, architecture notes, internal renames.
- CI/CD, build/tooling tweaks, lint/format changes, documentation formatting churn, tests, coverage.
- Development-only dependency bumps.
- Pre-release fixups, reverts, incremental churn, and fixes for never-released code.
- Internal issue/PR references, dead links, internal codenames, and raw commit-log dumps.

Judge changes by what the code does, not by file name or directory. Collapse fixup, revert, and follow-up commits into a single net outcome. Never claim unverified numbers or performance gains.

## Mode: `init`

Create the changelog from scratch.

1. Resolve the output path and check for an existing file:
   - Follow [Output file](#output-file). If `CHANGELOG.md` already exists, confirm with the user before replacing it, and state that `init` rewrites the file from scratch.
2. Resolve the release scope and versions:
   - Check repository tags (`git tag`), the tag on `HEAD` or the latest release tag, then manifest files (`package.json`, `pyproject.toml`, `Cargo.toml`, and similar).
   - If tags exist, ask whether to document only the current release or backfill prior tagged releases from history.
   - For a single current release with a tag or manifest version, keep an empty `## [Unreleased]` section above the release heading `## [<version>] - YYYY-MM-DD`. Use the tag date when available; otherwise use today's ISO date.
   - For backfilling, create one `## [<version>] - YYYY-MM-DD` section per release tag, newest first, using each tag's date. Always keep `## [Unreleased]` present at the top.
   - If the project is untagged and has no manifest version, put the content under `## [Unreleased]` itself and omit a separate version heading.
3. Inspect the codebase for ground truth: README, docs, manifests, public APIs, CLI/UI, configuration, and shipped features. Ignore tests and developer tooling.
4. Review the git history (`git log`) to identify major capabilities built for this release. Ignore incremental churn, reverts, fixups, and pre-release bug fixes. When backfilling, inspect each release range between tags.
5. Audit any existing changelog critically. Treat it as untrusted: drop internal, unshipped, later-removed, or dead-link content. Since `init` rewrites from scratch, replace the existing file content rather than preserving its wording.
6. Draft the file:
   - For a single-release `init`, use only `### Highlights` (for major features) and `### Added` (features only). Omit `Changed`, `Deprecated`, `Removed`, `Fixed`, and `Security`, and do not record fixes or updates.
   - For backfilled releases, use the six Keep a Changelog categories as appropriate for each release, and add `### Highlights` only for major releases.
7. Apply the shared style and human-writing pass, run the verification checklist, and write the finalized file.

## Mode: `update`

Append new user-relevant changes to the existing changelog under `Unreleased`.

1. Locate and read the entire existing `CHANGELOG.md`. If it does not exist, stop and ask whether to run `init` instead. Capture existing `Unreleased` entries so new additions do not duplicate them.
2. Determine the change range automatically:
   - Find the git tag matching the newest released version heading (`v<version>`, `<version>`, or the project's tag pattern). If no tag matches the heading, locate the commit that introduced the heading or ask the user for the baseline. If no release exists yet, use commits and diffs since the last commit that changed the changelog; if that is unavailable or the range is still unclear, ask the user.
   - Inspect git log, diffs, pull-request titles/bodies, and staged or unstaged working-tree changes through the current state.
   - Work from the diff rather than commit subjects alone; collapse fixups and reverts into one net outcome. Confirm with the user any ambiguous, feature-flagged, or unobservable change before writing an entry.
3. Filter for relevance: for every fix or update, ask whether a user would care. Keep only updates relevant to the user and cut the rest. Omit empty categories.
4. Preserve everything already in the file:
   - Do not modify, reword, reorder, or delete any previous release information or existing `Unreleased` entries. This is append-only.
   - If `## [Unreleased]` is missing, insert it after the header/preamble and before the newest release without altering any existing line.
   - Append new bullets inside the existing `Unreleased` section under the correct Keep a Changelog categories. Append to the end of an existing category, or create a missing category heading in canonical order (`Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`).
   - Add `### Highlights` inside `Unreleased` only if the changes add interesting new features or this is a major release; otherwise omit it. If a `Highlights` section already exists, append to it without rewriting existing bullets.
5. Keep the resulting `Unreleased` section concise: aim for about 30 lines and never exceed 50 lines, including headings and blank lines, unless preserved existing content already exceeds it. Never trim existing content to satisfy the budget.
6. Apply the human-writing pass to the new text only, run the verification checklist, and confirm via `git diff -- CHANGELOG.md` that changes are additions only.

## Verification checklist

- [ ] Correct file location; an existing file was used, and `init` confirmed before overwriting.
- [ ] `update` modified only the existing file and is strictly append-only under `Unreleased`; no previous release text was changed or lost, and no entries were duplicated.
- [ ] Keep a Changelog header and structure present; `## [Unreleased]` at top.
- [ ] `init` uses only `Added` and optional `Highlights` for a single release (or the six categories for backfilled releases), omits initial-release fixes/updates, and uses valid versions and dates or `Unreleased`.
- [ ] Breaking changes are marked `**BREAKING:**` with a migration path; yanked releases are marked `[YANKED]`.
- [ ] Highlights included for `init` major features (and backfilled major releases); included for `update` only when warranted; no marketing language.
- [ ] Every entry is traceable to inspected code, diffs, or commits; no invented features, fixes, or numbers.
- [ ] Entries are audience-appropriate, concise, user-visible, and free of internal developer noise and dead/internal links.
- [ ] Empty category sections omitted; category headings follow canonical order.
- [ ] Line budget met: each release/`Unreleased` section aims around 30 lines (50 max); single-release `init` aims under 30 lines (50 max).
- [ ] Human-writing pass applied; tone is neutral and matter-of-fact.
