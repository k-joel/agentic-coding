# Changelog Best Practices

How to write and maintain a `CHANGELOG.md` that follows Keep a Changelog 2.0.0.

Every instruction here is a requirement unless it says "may", "prefer", "optional", or "consider".

## Table of Contents

1. [What a changelog is](#1-what-a-changelog-is)
2. [Guiding principles](#2-guiding-principles)
3. [File name and location](#3-file-name-and-location)
4. [Structure and format](#4-structure-and-format)
5. [Types of changes](#5-types-of-changes)
6. [Writing good entries](#6-writing-good-entries)
7. [The Unreleased section](#7-the-unreleased-section)
8. [Versions and dates](#8-versions-and-dates)
9. [Breaking changes, deprecations, and removals](#9-breaking-changes-deprecations-and-removals)
10. [Yanked releases and corrections](#10-yanked-releases-and-corrections)
11. [Large changelogs and monorepos](#11-large-changelogs-and-monorepos)
12. [Issue links and contributor credit](#12-issue-links-and-contributor-credit)
13. [Anti-patterns to avoid](#13-anti-patterns-to-avoid)
14. [Complete example](#14-complete-example)

---

## 1. What a changelog is

A changelog is a curated, chronologically ordered list of the notable changes in each version of a project. It lets users and contributors see what changed between versions, and why.

A changelog is different from a commit history. A commit records one step in the source code. A changelog entry records a notable difference, often spanning several commits, for the people who use the software. Version control already lists every change; the changelog lists the notable ones.

A change is **notable** when readers would want to know about it: it affects what they can do, see, or rely on, or what they must do to upgrade.

- **Always notable:** deprecations, removals, breaking changes, and vulnerability fixes.
- **Usually not notable:** whitespace fixes, internal refactors, CI tweaks, and housekeeping.

Deciding what is notable takes human judgment.

### Selecting what to include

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

## 2. Guiding principles

1. **Write for humans, not machines.**
2. **Give every version an entry**, at least from the point the changelog begins.
3. **Group changes of the same type.**
4. **Make versions and sections linkable.**
5. **List the latest release first.**
6. **Show the release date of each version.**
7. **State which versioning scheme you use.**
8. **Write plainly.** Many readers are not native speakers, so use clear, concise wording.

A changelog is a plain file in your repository. The convention needs no tool, service, schema, or particular vendor.

## 3. File name and location

- Name the file `CHANGELOG.md`. A predictable name is easy to find. Use it instead of names such as `HISTORY`, `NEWS`, or `RELEASES`.
- If the target project or component has only an alternate history file (`HISTORY`, `HISTORY.md`, `NEWS`, `NEWS.md`, `RELEASES`, `RELEASES.md`, or `CHANGES.md`) and no `CHANGELOG.md`, ask whether to rename it to `CHANGELOG.md`. If the user declines, stop without creating a second changelog.
- Resolve the target project or component before scanning. Scan only tracked/project files within that scope (or a walk that honors `.gitignore`), excluding dependency, vendor, build, VCS, and ignored directories such as `node_modules`, `.venv`, `vendor`, `dist`, and `build`. If several project or component files exist and the target is not identified, ask which target to use; do not treat another component's file as globally authoritative.
- Keep one changelog per project or component, in the repository. For a product made of several parts that keeps a central changelog plus per-component files, follow [section 11](#11-large-changelogs-and-monorepos). Update an existing `CHANGELOG.md` where it is; create a new one at the target's root or the location documented by the project.
- In `update` mode, never create a second changelog for the same project or component.

When adding a changelog to an existing project, start with an `Unreleased` section and record notable changes from then on. You may also reconstruct past releases from version history.

## 4. Structure and format

Arrange the file from top to bottom as follows:

1. The `# Changelog` heading.
2. The preamble.
3. The `## [Unreleased]` section.
4. Version sections, newest first.
5. Link definitions.

### Header and preamble

```markdown
# Changelog

All notable changes to this project will be documented in this file.

The format is based on Keep a Changelog 2.0.0,
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Versioning covers the command-line interface and the configuration file format.
```

The preamble tells readers and tools what to expect.

- Name the format version you follow (`2.0.0`). If you turn the format name into a link, link to that exact version so the reference stays accurate.
- Name your versioning scheme. If it is not Semantic Versioning, replace that sentence.
- State which interface your versioning covers, such as a command line, library API, network protocol, file format, or configuration schema. This defines what "breaking" means. Replace the last line of the template to match your project.

### Version sections

```markdown
## [1.2.0] - 2026-12-24

An optional summary of one or two sentences.

### Added

- A description of the new feature.
```

- Use a `##` heading for each version and a `###` heading for each type of change. Real headings make versions and sections linkable.
- List each entry as a `-` bullet under its type.
- Include only the types that have entries.
- You may open a version with a short summary of its theme or a notable change. Add one only when the release is worth introducing, or when another rule in this guide calls for it.

### Version links

The square brackets in `## [1.1.0]` create a Markdown reference link. Define each link once, at the bottom of the file:

```markdown
[Unreleased]: https://github.com/your/project/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/your/project/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/your/project/releases/tag/v1.0.0
```

- `[Unreleased]` compares the latest release tag on your main development line with `HEAD`, the current state of the code.
- Each later version compares its tag with the tag of the version it was built from.
- The oldest version links to its own tag, because there is nothing earlier to compare.
- Keep URLs out of the headings.
- The URLs above follow GitHub's pattern. Use your host's tag and comparison URLs, and your project's real tag names.
- Use only real URLs. If there is no hosted repository or tag yet, leave that definition out until it exists.

## 5. Types of changes

There are six standard types. List them in this order within a version:

| Type | Use it for |
| --- | --- |
| `Added` | New features |
| `Changed` | Changes to existing functionality |
| `Deprecated` | Features that will be removed in a later version |
| `Removed` | Features that have now been removed |
| `Fixed` | Bug fixes |
| `Security` | Changes that address vulnerabilities |

### Choosing a type

Use the first rule that matches:

1. The change addresses a vulnerability: `Security`.
2. It takes a feature away: `Removed`.
3. It announces that a feature will be removed: `Deprecated`.
4. The old behavior was a bug and is now correct: `Fixed`.
5. It offers something new: `Added`.
6. The old behavior worked as intended and now works differently: `Changed`.

When one piece of work has two distinct effects, write an entry for each. For example, a new option that replaces an old one needs an `Added` entry for the new option and a `Deprecated` entry for the old one.

### Security entries

A vulnerability fix could also look like `Fixed` or `Changed`. Put it under `Security`, because its urgency and audience are different.

When there is a CVE identifier, begin the entry with it so readers and security tools can match the entry to the advisory:

```markdown
### Security

- CVE-2026-00000: a crafted upload can no longer overwrite server files.
```

If the change is also breaking, put `**Breaking:**` first, followed by the CVE identifier.

### Why there are six types

The type says what kind of change it is. The wording of the entry says why it matters. For example, a faster parser belongs under `Changed`, and the entry says it is faster; it does not need a `Performance` type.

Use the six types. Add another only if the project's maintainers decide there is a genuine need, which is rare. `Improved` and `New` usually mean `Changed` and `Added`. `Internal` and `Housekeeping` changes are rarely worth listing.

### Dependencies and known issues

- **Dependency updates** are not a type. If an update matters to users, describe its effect under the right type. Otherwise, leave it out.
- **Known issues** are not a type, because nothing has changed yet. Note them in the affected version's summary or in the issue tracker. When one is fixed, record it under `Fixed`.

## 6. Writing good entries

- Describe the effect on the reader rather than the implementation.
- Name the specific feature, endpoint, flag, or setting.
- Explain why the change matters when that is not obvious.
- Use vocabulary that suits your audience: end users, developers, or operators.
- Keep each entry concise, on one line where possible.
- Keep the same style and tense across releases.
- Combine related commits into one entry about the outcome.

| Instead of | Write | Type |
| --- | --- | --- |
| Refactored session handler | Signing in on mobile no longer fails if you switch apps partway through. | `Fixed` |
| Various bug fixes | CSV export includes the last row again. | `Fixed` |
| Bumped image library | Uploading a very large image no longer crashes the app. | `Fixed` |
| Rewrote JSON parser | Large JSON files now load three times faster. | `Changed` |

## 7. The Unreleased section

Keep `## [Unreleased]` above all version sections, even when it is empty. It collects upcoming changes and shows readers what to expect.

### Adding entries

- Add notable changes under the right type as they are made.
- Write a summary for readers, not a record of commits. One commit does not automatically need one entry.
- Describe the difference from the last release. If an unreleased feature changes again, record the final reader-visible outcome in a new entry under its type without rewriting earlier entries. If a bug is introduced and fixed between two releases, record neither.

## 8. Versions and dates

### Dates

Write release dates as `YYYY-MM-DD`, the ISO 8601 format. It runs from the largest unit to the smallest and avoids regional ambiguity: a date such as `03/04/26` can be read in more than one way.

### Version numbers

- You may use Semantic Versioning, calendar versioning, plain numbers, or dates. State your choice in the preamble.
- If the version identifier is itself the release date, write it once: `## [2026-12-24]`.
- Every version released after the changelog begins needs an entry. If a version has no notable changes, give it a heading and a one-line summary saying so.
- Order versions by release date, newest first. This includes patches to older release lines.

### Continuous releases

Some projects release continuously and have no version numbers. In that case:

- Say so in the preamble instead of naming a versioning scheme.
- Keep entries under `## [Unreleased]`.
- Begin each entry with its date, and list the newest first within each type.
- Each change is released when it ships, so record a later change as a new entry instead of editing the earlier one.

## 9. Breaking changes, deprecations, and removals

Upgrading should hold no surprises. **Always record deprecations, removals, and breaking changes.**

### Marking breaking changes

- Begin the entry with `**Breaking:**`.
- Keep it under its type, usually `Changed` or `Removed`. Readers then see it in context, so no separate section is needed.
- Say what breaks, in terms of the interface your versioning covers.
- Under Semantic Versioning, release breaking changes in a major version. Before `1.0.0`, any release may contain them, and they still need the marker.

The version number alone is easy to miss, so the marker is required even in a major release.

### Upgrade instructions

Put a short upgrade step in the entry itself:

```markdown
### Changed

- **Breaking:** `report` now exits with status 1 when the data file is empty. Update scripts that expect status 0.
```

When the steps are long, link to a public, reader-facing migration guide or release notes. A long procedure in the changelog hides what changed.

### Deprecate, then remove

Mark a feature `Deprecated` in one release and `Removed` only in a later one. In the deprecation entry, name the version that will remove it and any replacement.

```markdown
## [2.0.0] - 2026-09-14

### Removed

- **Breaking:** The `--dump` flag. Use `--export json` instead.

## [1.1.0] - 2026-05-18

### Deprecated

- The `--dump` flag will be removed in 2.0.0. Use `--export json` instead.
```

If something was already removed without a deprecation, still record it under `Removed`, with the `**Breaking:**` marker if it breaks existing use. Do not add a deprecation to an earlier release after the fact.

## 10. Yanked releases and corrections

### Yanked releases

A yanked release is a version pulled because of a serious bug or security issue. Keep it in the changelog and add `[YANKED]` after the date:

```markdown
## [0.0.5] - 2014-12-13 [YANKED]
```

The brackets make the tag easy to notice and to parse. You may add a summary saying why it was pulled and which version to use instead.

### Correcting past entries

Correcting a released section is a manual maintainer action outside this skill's update workflow. If a maintainer improves the changelog after a release, for example to add a forgotten change or an unrecorded breaking change, consider noting when it was done:

```markdown
### Removed

- **Breaking:** Python 3.8 is no longer supported. (Added 2026-12-24.)
```

## 11. Large changelogs and monorepos

### Large changelogs

A single file is usually fine, even after many years. If it becomes hard to manage:

- Move only versions old enough to need no further edits into archive files.
- Link from the main file to each archive, and from each archive back to the main file.
- Move the link definitions along with their versions.
- Keep every old entry. Someone may still be upgrading from an old version.

### Monorepos

- **Unrelated projects** in one repository each keep their own changelog.
- **One product made of several parts** keeps a central changelog and may also keep one per component. The component files hold the detail; the central file summarizes each release, so readers do not have to read every component file.
- Resolve the target project or component before scanning; other components' changelogs are not conflicts.

## 12. Issue links and contributor credit

### Issue and pull request links

Linking to public, reader-facing issues or pull requests is optional.

- Link only when it helps the reader, and prefer plain prose to a list of bare `(#1234)` references.
- Do not link to internal issues, internal documentation, or resources readers cannot access without internal context.
- Links break when a repository moves, and pull request numbers belong to one host. Tags and commit references stay with the repository, so use those for pointers that must last.
- Use reference-style links, defined at the bottom of the file with the version links.

```markdown
- Exporting an empty report no longer fails ([bug report]).

[bug report]: https://github.com/your/project/issues/123
```

### Contributor credit

Crediting contributors is optional, since version history already records who did what. It is a generous way to recognize work, especially in a notable release.

- Keep credit brief.
- Prefer a public name or profile link to a `@handle`, which belongs to one host.
- For fuller credits, use a `CONTRIBUTORS` or `AUTHORS` file.

## 13. Anti-patterns to avoid

| Anti-pattern | Why it hurts | Instead |
| --- | --- | --- |
| Dumping commit logs | Merge commits, unclear messages, and internal changes bury what matters. | Summarize outcomes ([section 6](#6-writing-good-entries)). |
| Ignoring deprecations | Users get no warning before something breaks. | Deprecate first ([section 9](#9-breaking-changes-deprecations-and-removals)). |
| Recording only some notable changes | Readers assume the record is complete. | Record every notable change, release after release. |
| Vague entries such as "various improvements" | Readers learn nothing. | Name what changed. |
| Regional date formats | Dates can be misread. | Use `YYYY-MM-DD`. |
| Skipped versions | History has unexplained gaps. | Give every version an entry. |
| Mixed formats | Readers and tools cannot scan reliably. | Keep headings, types, tense, and dates consistent. |
| Wrong level of detail for the audience | Jargon confuses end users; vagueness frustrates developers. | Write for your readers. |

## 14. Complete example

This example is for a fictional command-line tool.

```markdown
# Changelog

All notable changes to this project will be documented in this file.

The format is based on Keep a Changelog 2.0.0,
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Versioning covers the command-line interface and the configuration file format.

## [Unreleased]

### Added

- A `--watch` option that rebuilds a report when its data changes.

## [2.0.0] - 2026-09-14

This release simplifies exporting and makes errors easier to detect.

### Changed

- **Breaking:** `report` now exits with status 1 when the data file is empty. Update scripts that expect status 0.

### Removed

- **Breaking:** The `--dump` flag. Use `--export json` instead.

## [1.1.2] - 2026-06-10

### Fixed

- CSV export includes the last row again.

## [1.1.1] - 2026-06-09 [YANKED]

Pulled because CSV export dropped the last row. Use 1.1.2 instead.

### Security

- CVE-2026-00000: a crafted import file can no longer read files outside the project folder.

## [1.1.0] - 2026-05-18

### Added

- An `--export` option that saves reports as CSV or JSON.

### Deprecated

- The `--dump` flag will be removed in 2.0.0. Use `--export json` instead.

## [1.0.0] - 2026-03-02

### Added

- The `report` command, which builds a report from a data file.

[Unreleased]: https://github.com/your/project/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/your/project/compare/v1.1.2...v2.0.0
[1.1.2]: https://github.com/your/project/compare/v1.1.1...v1.1.2
[1.1.1]: https://github.com/your/project/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/your/project/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/your/project/releases/tag/v1.0.0
```
