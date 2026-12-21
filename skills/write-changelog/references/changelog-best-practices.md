# Changelog Best Practices

A concise reference for maintaining a `CHANGELOG.md` based on [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/).

> **Precedence:** If this reference conflicts with `SKILL.md`, follow `SKILL.md`.

## Table of Contents

1. [What a changelog is (and isn't)](#1-what-a-changelog-is-and-isnt)
2. [Guiding principles](#2-guiding-principles)
3. [File name and location](#3-file-name-and-location)
4. [Structure and format](#4-structure-and-format)
5. [Types of changes](#5-types-of-changes)
6. [Writing good entries](#6-writing-good-entries)
7. [Use an `Unreleased` section](#7-use-an-unreleased-section)
8. [Breaking changes and deprecations](#8-breaking-changes-and-deprecations)
9. [Dates and versions](#9-dates-and-versions)
10. [Yanked releases](#10-yanked-releases)
11. [Anti-patterns to avoid](#11-anti-patterns-to-avoid)

---

## 1. What a changelog is (and isn't)

A changelog is a curated, reverse-chronological list of **notable** changes for each version of a project.

It is **not** a copy of git history. A commit records one step in the code; a changelog entry records a meaningful difference users will care about, often spanning several commits.

## 2. Guiding principles

1. **Write for humans, not machines.** Clarity beats raw commit metadata.
2. **Cover every version you document.** Keep each release entry and avoid gaps in documented history.
3. **Group like changes together.** Use consistent categories.
4. **Put the latest version first.** Reverse chronological order.
5. **Show the release date** for every released version.
6. **State whether you follow [Semantic Versioning](https://semver.org/).**
7. **Know your audience.** Match vocabulary and detail to the people who read it (end users, developers, or operators).

## 3. File name and location

Use a single `CHANGELOG.md` in the location resolved by `SKILL.md`. Alternate filenames split the record and duplicate history.

## 4. Structure and format

A predictable structure lets readers jump to a release or change type: a header stating the conventions, `Unreleased` first, dated version headings newest first, and entries grouped under canonical `### Type` subheadings. Omit empty categories so absence means "nothing notable here."

If the project already links releases, follow its reference-style link pattern for version headings at the bottom of the file; otherwise omit links.

## 5. Types of changes

Group every entry under one of these six categories, in this order:

| Category | Use it for |
| --- | --- |
| `Added` | New features |
| `Changed` | Changes to existing functionality |
| `Deprecated` | Features that will be removed soon |
| `Removed` | Features that have now been removed |
| `Fixed` | Bug fixes |
| `Security` | Vulnerability fixes and security-relevant changes |

## 6. Writing good entries

- **Describe user-visible impact**, not implementation. Prefer "Mobile login timeouts after 15 minutes of inactivity." over "Refactored session handler."
- **Be specific.** Name the feature, endpoint, flag, or setting involved.
- **Keep it concise**, one line where possible.
- **Skip trivia.** Whitespace fixes, internal refactors, and CI tweaks do not belong, while every important change must be recorded (see [Inconsistent changes](#inconsistent-changes)).

```markdown
### Fixed

- Mobile login timeouts when switching apps during OAuth callback.
```

## 7. Use an `Unreleased` section

Keep `## [Unreleased]` at the very top of the file and append notable changes as they land. This shows what is coming in the next release and reduces release-day reconstruction from memory.

```markdown
## [Unreleased]

### Added

- Custom keyboard shortcuts for switching between workspaces.
```

## 8. Breaking changes and deprecations

Upgrading should never contain surprises:

- **Always list deprecations, removals, and breaking changes.**
- **Deprecate before removing** when possible so users have a safe upgrade window.
- **Highlight breaking changes with `**BREAKING:**`** and state the replacement, migration path, and deadline if one exists.
- **Pair breaking changes with a major version bump** under SemVer.

```markdown
### Removed

- **BREAKING:** Removal of the legacy `/old-endpoint` API; migrate to `/new-endpoint` before 2.0.0.
```

## 9. Dates and versions

ISO 8601 (`YYYY-MM-DD`) removes ambiguity such as `03/04/26`. Pair each version number with its release date, follow Semantic Versioning, order releases newest first, and state the versioning convention in the file header.

## 10. Yanked releases

A yanked release was pulled due to a serious bug or security issue. Keep it in the changelog and mark it with `[YANKED]`:

```markdown
## [0.0.5] - 2014-12-13 [YANKED]
```

## 11. Anti-patterns to avoid

### Dumping commit logs

Commit logs contain noise: merge commits, cryptic titles, docs churn, and work-in-progress steps. Collapse related commits into one clear user-facing outcome instead of pasting `git log`.

### Ignoring deprecations

Failing to flag upcoming removals leaves users with no safe upgrade path. See [section 8](#8-breaking-changes-and-deprecations).

### Confusing dates

Regional formats like `03/04/26` are ambiguous. Use `YYYY-MM-DD` everywhere.

### Inconsistent changes

A changelog that omits notable changes misleads readers who treat it as the source of truth. Skip trivia, but record every important change consistently.

### Other pitfalls

- **Skipped versions.** Avoid gaps in the releases you document.
- **Unclear audience.** Deep internal jargon for end users (or overly vague prose for integrators).
- **Mixed formats.** Switching heading styles, category names, tense, or date formats between releases.
- **Vague entries** such as "various improvements" or "bug fixes."

---

## Sources

- [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/)
- [Everything you need to know about CHANGELOG.md, Openchangelog](https://openchangelog.com/blog/changelog-md)
