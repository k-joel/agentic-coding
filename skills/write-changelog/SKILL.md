---
name: write-changelog
description: Creates or updates a concise, user-facing CHANGELOG.md following Keep a Changelog 2.0.0. Use when the user invokes `/write-changelog` or asks to write, update, or backfill a changelog, draft changelog entries from git history, or add changes to Unreleased. Automatically initializes a new CHANGELOG.md when none exists and otherwise appends user-relevant entries under Unreleased while preserving existing release history. Do not use for GitHub Release posts or announcements, promoting `Unreleased` entries into a dated release heading, tagging or publishing releases, setting up changelog automation, or simple one-line typo edits.
---

# Write Changelog

Write a concise, human-readable `CHANGELOG.md` grounded in the codebase, shipped behavior, and git history.

Before choosing a mode, check for an alternate history file (`HISTORY`, `NEWS`, or `RELEASES`). If one exists and no `CHANGELOG.md` does, ask whether to rename or use it as `CHANGELOG.md` before entering `create` mode (see [Output file](#output-file)).

Detect the mode automatically from whether any `CHANGELOG.md` exists (see [Output file](#output-file) for locating it):

- `create` — none exists; create it from scratch.
- `update` — one exists; add new user-relevant changes under `Unreleased`.

Do not ask the user to choose a mode. Ask a concise clarifying question only when a decision cannot be grounded in the repository (for example, ambiguous audience, unclear user impact, or multiple `CHANGELOG.md` files).

## Shared rules

Consult [references/changelog-best-practices.md](references/changelog-best-practices.md) for the full Keep a Changelog 2.0.0 rules, categories, anti-patterns, and complete example.

### Output file

- Use the filename `CHANGELOG.md` exclusively. Do not use names such as `HISTORY`, `NEWS`, or `RELEASES`.
- Scan the repository for existing `CHANGELOG.md` files, including the root, docs folders, and package directories.
- If exactly one exists, use it. If several exist, ask which is authoritative.
- If none exists, follow the location documented by the project (README, repository instruction files such as `CONTRIBUTING.md` or `AGENTS.md`, or docs); if none is documented, place it in the repository root.
- If an existing file and a documented convention disagree on location, ask which is authoritative.
- In `update` mode, edit only the resolved file and never create a second `CHANGELOG.md`.
- If the project keeps its history under another name, rename or use that file as `CHANGELOG.md` rather than starting a second changelog.
- Keep one changelog per project, in the repository. Unrelated projects in a monorepo each keep their own changelog; a product made of several parts keeps a central changelog and may also keep one per component, with the central file summarizing each release.

### Audience

- Identify the intended reader from the README, docs, manifests, UI/CLI, and source code: end users, integrators/developers, operators, or a mix.
- Write in the audience's vocabulary and describe what they can observe or do. Omit internal jargon, implementation details, and architecture explanations.
- Do not link to or reference internal documentation such as ADRs, design docs, or internal issues. Each entry and the changelog as a whole must be standalone and understandable without access to internal docs.

### Format

Follow Keep a Changelog 2.0.0. Arrange the file from top to bottom as the `# Changelog` heading, the preamble, `## [Unreleased]`, version sections newest first, and link definitions:

```markdown
# Changelog

All notable changes to this project will be documented in this file.

The format is based on Keep a Changelog 2.0.0,
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Versioning covers <the interface this project versions>.

## [Unreleased]

## [1.0.0] - 2026-03-15

An optional one- or two-sentence summary of the release.

### Added

- Concise user-visible capability.

[Unreleased]: https://github.com/your/project/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/your/project/releases/tag/v1.0.0
```

- The preamble names the format version (`2.0.0`, linking to that exact version if the format name is a link), the versioning scheme, and the interface versioning covers (see the reference for examples); replace the Semantic Versioning sentence when the project uses another scheme.
- Place `## [Unreleased]` above all version sections, even when empty.
- Give every version released after the changelog begins a `##` heading with an ISO 8601 date (`YYYY-MM-DD`), newest release first by release date. A release with no notable changes still gets a heading and a one-line summary saying so. For other date and versioning rules, including calendar and continuous releases, follow the reference.
- Group entries under `###` headings for the six types in canonical order: `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`. Use `-` bullets, include only types with entries, and omit empty categories.
- A version may open with a short one- or two-sentence summary below the heading and before the first type heading, only when the release is worth introducing or another rule calls for one.
- Classify entries with the reference's first-match rule (`Security` → `Removed` → `Deprecated` → `Fixed` → `Added` → `Changed`), and split work with two distinct effects into separate entries.
- Begin breaking changes with `**Breaking:**` under their type, state what breaks in terms of the versioned interface, and include a short upgrade step (or link a migration guide or release notes when steps are long). Put vulnerability fixes under `Security`, starting with the CVE identifier when one exists (`**Breaking:**` first if also breaking). Follow the reference for deprecation timing and removals.
- Keep a yanked release in the file and append `[YANKED]` after its date; a summary may say why it was pulled and which version to use instead.
- Define version links once at the bottom as reference-style links using real tag or comparison URLs (see the reference for URL patterns and per-version rules). Keep URLs out of headings; omit a definition until a real hosted repository or tag exists. Never invent URLs, tags, issue numbers, or links. Optional issue, pull request, and contributor links follow the reference.

### Selecting changes

A change is notable when readers would want to know about it: it affects what they can do, see, or rely on, or what they must do to upgrade. Always include deprecations, removals, breaking changes, and vulnerability fixes.

Include changes a user can observe:

- New features, endpoints, parameters, commands, or UI capabilities.
- Changed defaults, limits, timeouts, or error messages users match on.
- Supported runtime, platform, or engine versions.
- Observable behavioral side effects of refactors and newly documented behavior.
- Performance improvements only when backed by a real measurement.
- Dependency updates only when they matter to users, described by their effect under the appropriate type.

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
   - For backfilling, create one `## [<version>] - YYYY-MM-DD` section per release tag, newest first by release date, using each tag's date, with `## [Unreleased]` at the top. If a release has no notable changes, give it a heading and a one-line summary saying so.
   - If untagged with no manifest version, place content directly under `## [Unreleased]` with no version heading.
3. Inspect the codebase for ground truth: README, docs, manifests, public APIs, CLI/UI, configuration, and shipped features. Ignore tests and developer tooling.
4. Review `git log` to identify shipped capabilities. For a single current release, inspect the diff since the previous release tag (or full history for an initial release); when backfilling, use each release tag range. Ignore incremental churn and pre-release bug fixes.
5. Draft following [Shared rules](#shared-rules):
   - Write the preamble: name Keep a Changelog 2.0.0, state the versioning scheme, and state the interface versioning covers.
   - Use the six change types as appropriate for the selected release scope, listing new features under `Added`.
6. Write `CHANGELOG.md`.
7. Run the [Final prose cleanup pass](#final-prose-cleanup-pass) on the new prose.
8. Run the [Verification checklist](#verification-checklist).

## Mode: `update`

Add new user-relevant changes under `## [Unreleased]` in the existing `CHANGELOG.md`. This mode never promotes `Unreleased` entries into a dated release heading; if the user asks for a specific version's release heading, update `Unreleased` and state that creating the dated release heading is out of scope.

1. Read the entire resolved `CHANGELOG.md`, including existing `Unreleased` entries, so new entries do not duplicate them.
2. Determine the change range:
   - Find the git tag matching the newest released version heading (`v<version>`, `<version>`, or the project's tag pattern). If no tag matches, locate the commit that introduced the heading or ask the user for the baseline. If no release exists yet, diff since the last commit touching `CHANGELOG.md`, or ask the user if still unclear.
   - Inspect `git log`, diffs, and staged or unstaged working-tree changes through the current state. Include PR titles/bodies when accessible (for example, via an available PR CLI); otherwise fall back to local git history.
   - Work from diffs rather than commit subjects alone. Confirm ambiguous, feature-flagged, or unobservable changes with the user before adding an entry.
3. Filter changes using [Selecting changes](#selecting-changes), keeping only entries a user cares about.
4. Prepare additions-only edits:
   - Never edit, reword, reorder, or delete existing lines, including release sections and existing `Unreleased` entries; only insert new lines.
   - If `## [Unreleased]` is missing, insert it after the header/preamble and before the newest release or, when there are no release sections, before any link definitions at the bottom (or at the end of the file if none exist).
   - Insert new bullets under the appropriate Keep a Changelog type inside `Unreleased`, adding any missing `###` heading in canonical order and omitting empty ones.
5. Apply the edits to the resolved `<path>`.
6. Run the [Final prose cleanup pass](#final-prose-cleanup-pass) on the new entries only.
7. Compare the result against the original text read in step 1 to confirm no existing line was changed, reordered, or removed, then run the [Verification checklist](#verification-checklist). `git diff -- <path>` is an optional cross-check when there were no pre-existing edits to the file.

## Verification checklist

- [ ] Mode and resolved path match the [Output file](#output-file) scan: `create` only when no file existed, `update` only the existing resolved file.
- [ ] New and edited content follows [Format](#format) and [Selecting changes](#selecting-changes).
- [ ] `update`: comparison with the original text shows additions only — no existing line changed, reordered, or removed, and no duplicate entry.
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
