---
name: init-project-docs
description: 'Initialize the standard project documentation set (ARCH, DECISIONS, GLOSSARY, ISSUES, NOTES, RUNBOOK, TECH_DEBT, TOOLS) in docs/ with each file''s canonical header and embedded maintenance guide, register the docs in the root AGENTS.md Project Docs section, and draft initial content from the codebase. Use when a new or existing project lacks this canonical docs/ set or its maintenance-guide headers, or when asked to set up, initialize, or standardize project documentation and add the Project Docs entries to AGENTS.md. Do not use to update doc content when every doc already carries its embedded maintenance guide — those docs maintain themselves; registering existing docs in AGENTS.md remains in scope.'
---

# Initialize Project Documentation

Initialize the standard eight-document set in `<docs-folder>` at the project root and register it
in the root `<agents-file>`. Each document embeds its own `<!-- MAINTENANCE GUIDE -->` comment —
the authoritative spec for how to create, update, and retire its content. This skill runs **once**
per project: after it completes, every future update follows the guide inside the affected doc
rather than re-invoking this skill.

Run everything from the project root; the script writes to `<docs-folder>` and `<agents-file>`
relative to the working directory. The bundled script is Python 3, standard library only — use
`python3` instead of `python` where `python` is unavailable. The skill registers docs in
`<agents-file>`; if the project uses a different agent instruction file, ask the user with
`<question>` before registering there and pass its path with `--agents-file <agents-file>`.

## Variables

- `<skill-dir>` = The directory containing this `SKILL.md`; the bundled script is
  `<skill-dir>/scripts/create_docs.py`.
- `<docs-folder>` = The project documentation folder at the project root, `docs/`.
- `<agents-file>` = The agent instruction file at the project root that holds the Project Docs
  section, `AGENTS.md` by default (pass its path with `--agents-file` when different).
- `<question>` = Ask the user a question with the built-in question tool. If no interactive
  question tool exists, present the same question as formatted Markdown.

## The documentation set

| Flag | File | Purpose |
|---|---|---|
| `--arch` | `<docs-folder>/ARCH.md` | Live, as-built architecture reference: topology, data flows, components. |
| `--decisions` | `<docs-folder>/DECISIONS.md` | Current architecture decision records: why active structural choices exist (`ADR-NNN` entries). |
| `--glossary` | `<docs-folder>/GLOSSARY.md` | Canonical project vocabulary; rejected aliases under `_Avoid_`. |
| `--issues` | `<docs-folder>/ISSUES.md` | Open bugs, defects, and gaps (`ISS-NNN` entries). |
| `--notes` | `<docs-folder>/NOTES.md` | Verified gotchas, invariants, and operational quirks. |
| `--runbook` | `<docs-folder>/RUNBOOK.md` | Repeatable operator procedures (`RUN-NNN` entries). |
| `--tech-debt` | `<docs-folder>/TECH_DEBT.md` | Verified technical debt ledger (`DEBT-NNN` entries). |
| `--tools` | `<docs-folder>/TOOLS.md` | Inventory of standalone helper scripts in `tools/`. |

The same run also registers the processed docs in `<agents-file>` (step 4).

## Workflow

### 1. Inventory existing docs

Run from the project root:

```bash
python "<skill-dir>/scripts/create_docs.py" --list
```

This prints every standard doc that already exists in `<docs-folder>`, one per line with its line
count.

### 2. Choose scope with the user

- If `--list` returned matches, use `<question>` to ask which existing file headers to overwrite;
  accept `all` for everything.
- Use `<question>` to ask which missing standard docs to initialize (default: all missing, or all
  eight when none exist).
- Exclude every doc the user does not want touched.
- For a registration-only request (existing docs must stay untouched), use `<question>` to ask
  which existing docs to register, then use `--register-only` in step 4 and skip steps 3 and 5 for
  those docs.

### 3. Write headers

For each selected doc:

- **Existing file**: read the file and find `N`, the last line of its old boilerplate header: the
  H1 title, preamble, embedded maintenance-guide comment, and `---` separator. The script replaces
  lines 1..`N` with the new boilerplate header and preserves everything from `N+1`, including
  section headings such as `## Open` or `## Entries` and existing entries. Never include content
  lines in `N`; they would be deleted. If the file lacks a generated header (for example, no
  maintenance-guide comment or `---`), set `N` to the last line before the first content section
  and confirm the boundary using `<question>`; the script warns when lines 1..`N` do not look like
  a generated header.
- **New file**: pass no line number; the script creates the doc under `<docs-folder>` with the
  boilerplate header plus the empty-state scaffold for that doc.

### 4. Register the docs in `<agents-file>`

1. Search for `<agents-file>` in the project root (`AGENTS.md` by default, or the user-approved
   agent instruction file).
2. If `<agents-file>` exists, search it for a documentation section — a heading such as
   `## Project Docs`, `## Docs`, `## Documentation`, or similar.
   - If a docs section exists, note `BEGIN:END`, the line range of that section (heading line
     through its last entry, including both subsections and their subtext). The script replaces
     exactly those lines:
     - **`### Auto Update`**: subtext "These docs should be updated automatically according to
       the requirements of each doc." If the subsection already exists, replace entries matching
       docs flagged in this call with their canonical entries (including update requirements) and
       keep entries for unflagged docs and other bullets. If it does not exist, create it and add
       the flagged docs plus any existing doc entries preserved from the old section. A flagged
       doc already listed under `### Manual Update` stays there and gets no Auto Update entry;
       the script prints a note.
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
   `--agents-file <agents-file>` when the target is not the default `AGENTS.md`. The script
   validates all arguments before writing anything.
   - To register existing docs without touching them, pass `--register-only` with `--agents` (and
     optional doc flags without line numbers to restrict the set); by default it registers every
     existing standard doc and leaves doc files untouched.

Dry-run the call first by adding `--dry-run`: it runs the same preflight validation and prints
each planned create/update plus the replacement boundary lines (line `N` and `N+1` for docs, first
and last replaced lines for `<agents-file>`) without writing. Verify the boundaries, then rerun the
same command without `--dry-run` to apply. Batch everything into one call, for example:

```bash
python "<skill-dir>/scripts/create_docs.py" --issues 86 --notes 65 --arch --agents 30:45
```

For registration only:

```bash
python "<skill-dir>/scripts/create_docs.py" --register-only --agents 30:45
```

### 5. Draft and rewrite content

After the headers are in place, make each doc conform to the `EXAMPLE LAYOUT` and
`STRUCTURE & FORMATTING` rules in **its own** maintenance guide. Skip this step for docs registered
with `--register-only`; their files are untouched.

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
- Complete the `<agents-file>` skeleton if one was created: fill the overview placeholder
  and add the project's conventions and workflows.

### 6. Verify

Check each doc against its guide's hard rules before finishing, for example:

- ISSUES.md keeps `## Open` present at all times and has no `## Closed` or `## Resolved` section.
- DECISIONS.md and RUNBOOK.md keep a single H1 and a maintained `## Entries` index table with
  working anchors; DECISIONS.md contains only current, accepted ADRs with no `**Status**` line.
- TECH_DEBT.md keeps its two `##` sections in order.
- TOOLS.md lists entries strictly alphabetically using the `` **`Filename.ext`** — summary `` format.
- `<agents-file>` matches the step 4 Project Docs format and leaves all other content untouched.
- For `--register-only`, no file under `<docs-folder>` changed.

## Script errors and edge cases

The script exits non-zero without writing anything when preflight finds: an existing file without
`N`, `N` out of range, `--list` combined with other flags, no document flags and no `--agents`,
`--agents-file` without `--agents`, malformed or out-of-range `--agents` range, `-1` when
`<agents-file>` already exists, `--register-only` without `--agents` or with line numbers or with
no existing standard docs to register, or a doc or `<agents-file>` that is not valid UTF-8.
`--list` reports non-UTF-8 docs with an error and exits non-zero. `--dry-run` runs the same
preflight checks and writes nothing. A passed `N` for a non-existent file is ignored with a note.
Existing files keep their line-ending style (CRLF stays CRLF).
