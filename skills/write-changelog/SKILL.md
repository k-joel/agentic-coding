---
name: write-changelog
description: Creates or updates a concise, user-facing CHANGELOG.md following Keep a Changelog. Use when the user invokes `/write-changelog` or asks to write, update, or backfill a changelog, generate release notes from git history, or add changes to Unreleased. Automatically initializes a new CHANGELOG.md when none exists and otherwise appends user-relevant entries under Unreleased while preserving existing release history. Do not use for GitHub Release posts or announcements, promoting `Unreleased` entries into a dated release heading, tagging or publishing releases, setting up changelog automation, or simple one-line typo edits.
---

# Write Changelog

Write a concise, human-readable `CHANGELOG.md` grounded in the codebase, shipped behavior, and git history.

Detect the mode automatically from whether any `CHANGELOG.md` exists (see [Output file](#output-file) for locating it):

- `create` — none exists; create it from scratch.
- `update` — one exists; add new user-relevant changes under `Unreleased`.

Do not ask the user to choose a mode. Ask a concise clarifying question only when a decision cannot be grounded in the repository (for example, ambiguous audience, unclear user impact, or multiple `CHANGELOG.md` files).

## Shared rules

### Output file

- Use the filename `CHANGELOG.md` exclusively.
- Scan the repository for existing `CHANGELOG.md` files, including the root, docs folders, and package directories.
- If exactly one exists, use it. If several exist, ask which is authoritative.
- If none exists, follow the location documented by the project (README, repository instruction files such as `CONTRIBUTING.md` or `AGENTS.md`, or docs); if none is documented, place it in the repository root.
- If an existing file and a documented convention disagree on location, ask which is authoritative.
- In `update` mode, edit only the resolved file and never create a second `CHANGELOG.md`.

### Audience

- Identify the intended reader from the README, docs, manifests, UI/CLI, and source code: end users, integrators/developers, operators, or a mix.
- Write in the audience's vocabulary and describe what they can observe or do. Omit internal jargon, implementation details, and architecture explanations.
- Do not link to or reference internal documentation such as ADRs, design docs, or internal issues. Each entry and the changelog as a whole must be standalone and understandable without access to internal docs.

### Writing style and prose pass

- Write from the reader's point of view in a neutral, matter-of-fact tone.
- State the observable change and its user impact concisely — aim for one line per entry.
- Match the existing file's tense on `update`. On `create`, use one tense consistently (default: present-tense imperative, such as `Add ...`, `Fix ...`).
- Apply this prose pass to every new entry before finalizing:
  - **Substance:** Name the specific feature, command, endpoint, setting, or behavior. Cut vague lines ("various improvements", "bug fixes") and claims not backed by code or diffs.
  - **Structure:** Drop "not X, it's Y" contrasts, forced threes, announcement lead-ins ("It's worth noting"), marketing hype, and summary wrap-ups.
  - **Words:** Prefer plain verbs (`use`, `start`, `fix`, `add`) over inflated phrasing (`enhance`, `leverage`, `streamline`, `seamlessly`, `robust`). Trim filler modifiers.
  - **Read check:** Verify each bullet reads directly and plainly on its own, with no leftover commit-log phrasing.
- Consult [references/changelog-best-practices.md](references/changelog-best-practices.md) for format details, categories, anti-patterns, and examples.

### Format

Follow [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) for the structure and six categories below. `### Highlights` is an optional project extension, not a Keep a Changelog category; when present, place it immediately below the version heading and before `Added`:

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

- Place `## [Unreleased]` at the top, below the intro.
- Use ISO 8601 dates (`YYYY-MM-DD`) on version headings, newest release first.
- Group entries under the six categories in canonical order: `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`. Omit empty categories.
- Prefix breaking changes with `**BREAKING:**` and state the replacement or migration path. Append `[YANKED]` to a yanked release heading (for example, `## [0.0.5] - 2014-12-13 [YANKED]`).
- Do not invent URLs, issue numbers, or links. Include a link only when it is public, working, and matches an existing project convention.

### Highlights

- `create`: include `### Highlights` for the major features of an initial or current release; on backfilled historical releases, include it only for major releases. Group overlapping items into plain-benefit themes with bold lead-ins (`- **Theme:** ...`) distinct from the full `Added` list.
- `update`: include `### Highlights` only for notable new features or a major release; otherwise omit it. Append new bullets to an existing `Highlights` section.

### Selecting changes

Include changes a user can observe:

- New features, endpoints, parameters, commands, or UI capabilities.
- Changed defaults, limits, timeouts, or error messages users match on.
- Supported runtime, platform, or engine versions.
- Observable behavioral side effects of refactors and newly documented behavior.
- Performance improvements only when backed by a real measurement.
- Breaking changes, deprecations, removals, and security fixes (in `update` mode and backfilled `create` releases).

Exclude changes with no user-visible surface:

- Internal refactors without observable effect, architecture notes, internal renames.
- CI/CD, build/tooling tweaks, lint/format changes, documentation formatting churn, tests, coverage.
- Development-only dependency bumps.
- Pre-release fixups, reverts, incremental churn, and fixes for never-released code.
- Internal issue/PR references, dead links, internal codenames, and raw commit-log dumps.

Judge changes by what the code does, not by file name or directory. Collapse fixup, revert, and follow-up commits into one net outcome. Never invent unverified numbers or performance gains.

## Mode: `create`

Create `CHANGELOG.md` from scratch when none exists.

1. Confirm the [Output file](#output-file) scan found no existing `CHANGELOG.md`; if one exists, switch to `update` mode.
2. Resolve release scope and versions:
   - Inspect repository tags (`git tag`), filtering for release tags (ignore pre-release or non-version tags such as deploy/test tags unless they mark published releases). Fall back to manifest files (`package.json`, `pyproject.toml`, `Cargo.toml`, and similar) if no release tags exist.
   - If release tags exist, ask whether to document only the current release or backfill prior tagged releases.
   - For a single current release with a tag or manifest version, keep an empty `## [Unreleased]` section above `## [<version>] - YYYY-MM-DD`. Use the tag date; without a tag, use the version-bump commit or manifest date if discoverable. If no accurate release date is available, ask the user or keep the content under `## [Unreleased]` instead of inventing a date.
   - For backfilling, create one `## [<version>] - YYYY-MM-DD` section per release tag, newest first, using each tag's date, with `## [Unreleased]` at the top.
   - If untagged with no manifest version, place content directly under `## [Unreleased]` with no version heading.
3. Inspect the codebase for ground truth: README, docs, manifests, public APIs, CLI/UI, configuration, and shipped features. Ignore tests and developer tooling.
4. Review `git log` to identify shipped capabilities (per release tag range when backfilling). Ignore incremental churn, reverts, fixups, and pre-release bug fixes.
5. Draft following [Shared rules](#shared-rules):
   - Single-release `create`: use only `### Highlights` and `### Added` (features only); omit `Changed`, `Deprecated`, `Removed`, `Fixed`, and `Security`.
   - Backfilled releases: use the six Keep a Changelog categories as appropriate per release.
6. Run the prose pass and [Verification checklist](#verification-checklist), then write the finalized `CHANGELOG.md`.

## Mode: `update`

Add new user-relevant changes under `## [Unreleased]` in the existing `CHANGELOG.md`. This mode never promotes `Unreleased` entries into a dated release heading; if the user asks for a specific version's release heading, update `Unreleased` and state that creating the dated release heading is out of scope.

1. Read the entire resolved `CHANGELOG.md`, including existing `Unreleased` entries, so new entries do not duplicate them.
2. Determine the change range:
   - Find the git tag matching the newest released version heading (`v<version>`, `<version>`, or the project's tag pattern). If no tag matches, locate the commit that introduced the heading or ask the user for the baseline. If no release exists yet, diff since the last commit touching `CHANGELOG.md`, or ask the user if still unclear.
   - Inspect `git log`, diffs, and staged or unstaged working-tree changes through the current state. Include PR titles/bodies when accessible (for example, via an available PR CLI); otherwise fall back to local git history.
   - Work from diffs rather than commit subjects alone; collapse fixups and reverts into one net outcome. Confirm ambiguous, feature-flagged, or unobservable changes with the user before adding an entry.
3. Filter changes using [Selecting changes](#selecting-changes), keeping only entries a user cares about.
4. Prepare additions-only edits:
   - Never edit, reword, reorder, or delete existing lines, including release sections and existing `Unreleased` entries; only insert new lines.
   - If `## [Unreleased]` is missing, insert it after the header/preamble and before the newest release. If no release heading exists, insert it at the end of the file.
   - Insert new bullets under the appropriate Keep a Changelog category inside `Unreleased`, adding any missing category heading in canonical order and omitting empty ones. `Highlights`, if added, goes immediately below the section heading and before `Added`. Apply [Highlights](#highlights) rules when warranted.
5. Run the prose pass on the new entries only, run the [Verification checklist](#verification-checklist), and write the edits to the resolved `<path>`. Then compare the result against the original text read in step 1 to confirm no existing line was changed, reordered, or removed; `git diff -- <path>` is an optional cross-check when there were no pre-existing edits to the file.

## Verification checklist

- [ ] Mode and path match the [Output file](#output-file) scan: `create` only when no file existed, `update` only the existing resolved file.
- [ ] `update`: comparison with the step 1 text shows additions only — no existing line changed, reordered, or removed, and no duplicate entry.
- [ ] New entries passed the prose pass and each names one concrete, user-visible change traceable to the code, diffs, or commits.
