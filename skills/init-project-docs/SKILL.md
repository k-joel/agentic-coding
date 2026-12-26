---
name: init-project-docs
description: 'Initialize the standard project documentation set (ARCH, DECISIONS, GLOSSARY, ISSUES, NOTES, RUNBOOK, TECH_DEBT, TOOLS) in docs/ with each file''s canonical header and embedded maintenance guide, register the docs in the root AGENTS.md Project Docs section, and draft initial content from the codebase. Use when a new or existing project lacks this canonical docs/ set or its maintenance-guide headers, or when asked to set up, initialize, or standardize project documentation and add the Project Docs entries to AGENTS.md. Do not use to update doc content when every doc already carries its embedded maintenance guide — those docs maintain themselves; registering existing docs in AGENTS.md remains in scope.'
---

# Initialize Project Documentation

Initialize the standard eight-document set in `docs/` at the project root and register it in the
root `AGENTS.md`. Each document embeds its own `<!-- MAINTENANCE GUIDE -->` comment — the
authoritative spec for how to create, update, and retire its content. This skill runs **once** per
project: after it completes, every future update follows the guide inside the affected doc rather
than re-invoking this skill.

Run everything from the project root; the script writes to `./docs/` and `./AGENTS.md` relative to
the working directory. The bundled script is Python 3, standard library only — use `python3`
instead of `python` where `python` is unavailable. The skill registers docs in root `AGENTS.md` by
default; if the project uses a different agent instruction file, ask the user before registering
there and pass its path with `--agents-file <path>`.

## The documentation set

| Flag | File | Purpose |
|---|---|---|
| `--arch` | `docs/ARCH.md` | Live, as-built architecture reference: topology, data flows, components. |
| `--decisions` | `docs/DECISIONS.md` | Current architecture decision records: why active structural choices exist (`ADR-NNN` entries). |
| `--glossary` | `docs/GLOSSARY.md` | Canonical project vocabulary; rejected aliases under `_Avoid_`. |
| `--issues` | `docs/ISSUES.md` | Open bugs, defects, and gaps (`ISS-NNN` entries). |
| `--notes` | `docs/NOTES.md` | Verified gotchas, invariants, and operational quirks. |
| `--runbook` | `docs/RUNBOOK.md` | Repeatable operator procedures (`RUN-NNN` entries). |
| `--tech-debt` | `docs/TECH_DEBT.md` | Verified technical debt ledger (`DEBT-NNN` entries). |
| `--tools` | `docs/TOOLS.md` | Inventory of standalone helper scripts in `tools/`. |

The same run also registers the processed docs in the agent instruction file (step 4).

## Workflow

### 1. Inventory existing docs

Run from the project root, where `<skill-dir>` is the directory containing this SKILL.md:

```bash
python "<skill-dir>/scripts/create_docs.py" --list
```

This prints every standard doc that already exists in `docs/`, one per line with its line count.

### 2. Choose scope with the user

- If `--list` returned matches, ask which existing file headers to overwrite; accept `all` for everything.
- Ask which missing standard docs to initialize (default: all missing, or all eight when none exist).
- Exclude every doc the user does not want touched.

### 3. Write headers

For each selected doc:

- **Existing file**: read the file and find `N`, the last line of its old boilerplate header: the
  H1 title, preamble, embedded maintenance-guide comment, and `---` separator. The script replaces
  lines 1..`N` with the new boilerplate header and preserves everything from `N+1`, including
  section headings such as `## Open` or `## Entries` and existing entries. Never include content
  lines in `N`; they would be deleted. If the file lacks a generated header (for example, no
  maintenance-guide comment or `---`), set `N` to the last line before the first content section
  and confirm the boundary with the user; the script warns when lines 1..`N` do not look like a
  generated header.
- **New file**: pass no line number; the script creates `docs/<FILE>.md` with the boilerplate
  header plus the empty-state scaffold for that doc.

### 4. Register the docs in the agent instruction file

1. Search for `AGENTS.md` in the project root (or the user-approved agent instruction file).
2. If it exists, search it for a documentation section — a heading such as `## Project Docs`,
   `## Docs`, `## Documentation`, or similar.
   - If a docs section exists, note `BEGIN:END`, the line range of that section (heading line
     through its last entry, including both subsections and their subtext). The script replaces
     exactly those lines:
     - **`### Auto Update`**: subtext "These docs should be updated automatically according to
       the requirements of each doc." If the subsection already exists, replace entries matching
       docs flagged in this call with their canonical entries (including update requirements) and
       keep entries for unflagged docs and other bullets. If it does not exist, create it and add
       the flagged docs plus any existing doc entries preserved from the old section.
     - **`### Manual Update`**: subtext "These docs are manually updated by the user; do not
       modify them unless instructed to do so." If the subsection already exists, do nothing —
       leave its content untouched. If it does not exist, create it with its subtext and add
       `- None` under it.
     - A flat Project Docs section with existing docs but no subsections is migrated: both
       subsections are created and the existing doc entries move under `### Auto Update`.
   - If no docs section exists, find an appropriate place for it (for example after the project
     overview or near other reference material). Pass a zero-width range to insert before a line:
     `--agents 40:39` inserts before line 40.
3. If the target file does not exist, pass `--agents -1`; the script creates a skeleton file with
   the two-subsection Project Docs section filled out for the flagged docs and `- None` under
   `### Manual Update`.
4. Pass `--agents BEGIN:END` (or `-1`) in the **same call** as the doc flags from step 3, adding
   `--agents-file <path>` when the target is not `AGENTS.md`. The script validates all arguments
   before writing anything.

Batch everything into one call, for example:

```bash
python "<skill-dir>/scripts/create_docs.py" --issues 86 --notes 65 --arch --agents 30:45
```

### 5. Draft and rewrite content

After the headers are in place, make each doc conform to the `EXAMPLE LAYOUT` and
`STRUCTURE & FORMATTING` rules in **its own** maintenance guide.

- **New docs**: draft initial content from the actual codebase. Inspect source, config, and git
  history before writing; never invent facts. Keep the empty-state scaffold wherever nothing
  qualifies (for example, leave `## Open` empty in ISSUES.md and `_No tools registered._` in
  TOOLS.md).
- **Existing docs**: rewrite the preserved content into the conforming layout. **Preserve entry IDs
  (`ISS-NNN`, `RUN-NNN`, and `DEBT-NNN` are permanent and never renumbered), plus facts, dates, and
  evidence.** Restructure only the format (for example, an ad-hoc bug list becomes `### ISS-NNN`
  entries with Symptom / Where flagged / Cause / Suggested fix); for `DECISIONS.md`, keep only
  valid, current decisions (drop deprecated, rejected, and proposed entries, omit `**Status**`, and
  renumber `ADR-NNN` if needed).
- Fill placeholders: set the GLOSSARY H1 and overview sentence for *this* project.
- Complete the agent instruction file skeleton if one was created: fill the overview placeholder
  and add the project's conventions and workflows.

### 6. Verify

Check each doc against its guide's hard rules before finishing, for example:

- ISSUES.md keeps `## Open` present at all times and has no `## Closed` or `## Resolved` section.
- DECISIONS.md and RUNBOOK.md keep a single H1 and a maintained `## Entries` index table with
  working anchors; DECISIONS.md contains only current, accepted ADRs with no `**Status**` line.
- TECH_DEBT.md keeps its two `##` sections in order.
- TOOLS.md lists entries strictly alphabetically using the `` **`<file>`** — summary `` format.
- The agent instruction file matches the step 4 Project Docs format and leaves all other content
  untouched.

## Script errors and edge cases

The script exits non-zero without writing anything when preflight finds: an existing file without
`N`, `N` out of range, `--list` combined with other flags, no document selected, `--agents-file`
without `--agents`, malformed or out-of-range `--agents` range, or `-1` when the target agent
instruction file already exists. A passed `N` for a non-existent file is ignored with a note.
Existing files keep their line-ending style (CRLF stays CRLF); refreshes replace only the
boilerplate header and preserve content from `N+1`.
