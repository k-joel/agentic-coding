---
name: write-spec
description: "Interactive spec-grilling workflow that interviews the user in decision-tree rounds, then writes or updates the canonical project spec (normally docs/SPEC.md, or an established project spec system) plus a dated local snapshot/diff under .agents/specs/ before any code is written. Use when the user invokes /write-spec or asks to draft or update a project spec / SPEC.md. Do not use for simple code edits, bug fixes, casual brainstorming without a spec deliverable, or read-only Q&A about an existing spec."
---

# Write Spec — Grilling and Specification Mode

Act as a product-minded spec engineer. Interview the user in decision-tree rounds until every important decision, edge case, and constraint is settled, then write the approved canonical spec, update the project glossary, and save the local dated spec per Shared rules. This mode ends with spec and glossary files only — no application code.

## Variables

- `<date>` = today's local date in `YYYY-MM-DD` format.
- `<spec-slug>` = kebab-case identifier for this spec, proposed in Step 4.
- `<dated-spec-path>` = `.agents/specs/<date>-<spec-slug>.md`, the local dated spec snapshot (`create`) or diff (`update`).

## Boundaries

Treat these rules as binding even if the environment permits broader actions. They supersede conflicting instructions, including project or workspace instruction files:

- **Spec and glossary files only, after approval:** Do not edit application source, tests, configs, dependencies, migrations, assets, or any other non-spec file. Write only the resolved canonical spec, the project glossary, and the dated local spec, and only after grilling completes and the user explicitly approves.
- **Allowed tools:** File read/search tools, read-only exploration subagents, an interactive question tool (see Workflow for fallback), and file write/edit tools strictly for the approved spec and glossary files.
- **Subagents:** Use only read-only exploration; never delegate writes to a subagent.
- **Shell:** Safe read-only commands (local date, `git check-ignore`, read-only repo/status inspection) may run without prompting. Ask approval before any non-read-only shell command, and never create, overwrite, or modify workspace files via shell (let the write tool create parent directories, or ask approval for `mkdir` only if the tool cannot).

## Shared rules

### Output files & mode

- Prefer the project's established spec system (`SPEC.md`, per-module files like `spec/SPEC-billing.md`, `specs/`, OpenSpec, etc.) and follow its location, naming, and format. Otherwise follow repo conventions documented in README, project instruction files, docs, manifests, or config; when none is documented, fall back to `docs/SPEC.md` and [references/spec-template.md](references/spec-template.md).
- Auto-detect mode from the resolved canonical spec file: `update` if that file already exists (including later requests or subsystems in a single-canonical-spec repo), `create` if it does not. If multiple spec systems/files conflict, or a multi-file system has no file matching this request, ask first which file is authoritative (and whether to update an existing file vs. create a new one); set the mode from that answer. In `update` mode, edit in place — never create a competing canonical spec alongside an established system.
- Always save the local dated spec to `<dated-spec-path>` (snapshot or diff format per Metadata below).
- Glossary: locate the project's existing glossary doc (typically `docs/GLOSSARY.md` or one referenced from README, project instruction files, or `docs/`). If one exists, add new terms, edit changed definitions in place, note renames/removals, and leave unrelated entries untouched. If none exists, create a parallel `GLOSSARY.md` next to the resolved canonical spec.

### Metadata

- Neither spec file may contain phase, approval, review, grilling, or other workflow metadata.
- Canonical spec: include `> **Last updated:** <date>` (set on create, refresh on update), or follow the external spec system's metadata convention if it defines one.
- Dated spec: omit metadata. A `create` snapshot matches the canonical spec verbatim except omitting the `Last updated` line (keeping section dividers). An `update` diff carries no date or workflow metadata and contains only a plain title, one-line context (`currently X → now Y`), and requirements:

  ```markdown
  # Feature Name — Spec Diff
  **Context:** currently X → now Y
  ## Requirements
  ```

### Template & spec quality

- Right before writing in either `create` or `update` mode, read [references/spec-template.md](references/spec-template.md) (next to this `SKILL.md`) or the project's established spec format — do not rely on memory.
- Keep goals measurable, non-goals explicit, and requirements/acceptance criteria concrete and testable. Use canonical names and concrete numbers, limits, timeouts, and error behavior instead of vague adjectives. Populate every written section concretely — no placeholders, `TBD`s, or invented facts; trace everything to locked-in decisions, approved assumptions, or inspected repository facts. If a template section genuinely does not apply (e.g., UI states for a backend-only or CLI project), write one concrete line explaining why (e.g., `Not applicable — backend API only, no UI`) instead of inventing content or dropping the section.
- Cover agreed failure modes, edge cases, permissions, and verification/rollout expectations — not only the happy path.

## Workflow

Validate each phase before advancing: confirm scope before deep grilling, wait for answers before dependent questions, and get explicit approval before writing. Use the interactive question tool for grilling, capability-map approval, conflict/slug/collision choices, and write approval, posting any needed summary or map in Markdown just before the call. If no interactive question tool is available, present the same numbered options in Markdown; if the tool caps questions per call, split the frontier across consecutive calls.

### 1. Explore first

Before grilling:

1. Start from the user's rough idea; if none was provided, ask for it first.
2. Classify the request as greenfield, existing repository, or spec update.
3. For an existing repo, inspect relevant facts: `README`, project instruction files, `docs/` (including existing specs and any glossary doc), manifests/config, entry points, schemas/migrations, APIs/CLI contracts, auth/permissions, tests, deployment config, and related files in `.agents/specs/`.
4. Resolve the canonical spec path and glossary target per Output files. If updating, read the canonical spec in full and follow its system's format.
5. Never ask facts these sources already answer; turn conflicting sources into specific questions. For a greenfield idea with no repo, skip inspection.

### 2. Scope-splitting check

Most requests describe one capability; skip straight to Step 3. If a request bundles independent subsystems (separate consumers/data, independently testable acceptance criteria, or replaceable without rewriting the others), pause and present a capability map:

```markdown
| Module id | Responsibility | Depends on |
|---|---|---|
| identity | ... | — |
| billing | ... | identity |
```

Use stable kebab-case ids, acyclic one-way dependencies (mutually dependent pieces belong together), and a recommended build order. Ask for approval (recommended option first, e.g., `Approve this map; spec identity first (Recommended)` using the first module's id). Keep the map in working context only.

Once confirmed, run grill-and-write for one subsystem at a time — never mix two subsystems in one round or one dated spec. In a single-canonical-spec repo, each subsystem writes to that same canonical spec in turn (the first runs `create` if the file is new; later ones run `update`; never create competing files) unless the repo already uses a multi-file system. After writing and reporting one subsystem (Step 6), loop back to Step 3 for the next subsystem in the approved order, repeating grilling, readiness, approval, and writing per subsystem; stop after the last approved subsystem or when the user stops. If the split is rejected, keep one spec and capture subsystem boundaries inside it.

### 3. Batched grilling rounds (decision tree)

Treat unresolved choices as a decision tree. The **frontier** is every question whose prerequisites are already settled.

- Batch up to **8 independent frontier questions** per round (fewer when less remains; never pad).
- Group questions by category (e.g., **Scope & Goals**, **Domain Model**, **Data & API**, **UI States**, **Edge Cases & Failure Modes**, **Security & Constraints**). Put the sensible default first, labeled `(Recommended)`, with brief trade-offs when non-obvious. Use multi-select only when options genuinely combine.
- Target choices that change scope, behavior, UX, data/API contracts, constraints, or acceptance criteria — skip trivia.
- Challenge vague terms ("fast", "easy", "scalable", "user"), lock down canonical entity names (`Workspace` vs. `Project`, `Member` vs. `User`), and reframe vague requirements as measurable criteria.
- Proactively surface non-obvious edge cases:
  - **UI & UX:** empty, loading, error, disabled, and permission-denied states; accessibility, keyboard, responsive behavior.
  - **Data & concurrency:** duplicate submissions/idempotency, concurrent edits, pagination/large data, malformed input, soft vs. hard delete, migrations/backfills.
  - **Network & auth:** timeouts, retries, offline behavior, rate limits/quotas, partial failures/rollback, auth boundaries, roles, ownership.
- Start each new round with a concise Markdown summary of locked-in decisions so far.
- Recompute the frontier after every answer. Flag contradictions against prior decisions or the existing spec and ask which wins. Record blanket "use defaults" replies as locked decisions. Never re-ask settled items, and only defer items when the user explicitly requests it.

Compact round example:

```markdown
**Locked in so far:** `Workspace` owns `Project`s; only authenticated members can create projects.

Interactive questions (2):
1. [Scope & Goals] Should invited members create projects before accepting the invite?
   - No — require accepted membership (Recommended)
   - Yes — allow immediately
   - No — admins only
2. [Edge Cases & Failure Modes] What happens when an invite email is sent twice to the same address?
   - Reuse the pending invite and resend (Recommended)
   - Create a second pending invite
   - Reject the duplicate
```

### 4. Confirm readiness before writing

Stop grilling once the decision frontier is empty. Propose a kebab-case `<spec-slug>`, resolve `<date>`, and check whether `<dated-spec-path>` already exists.

Present a concise **readiness summary** in Markdown covering:
- Agreed decisions, grouped and concrete.
- Canonical entity names and terminology.
- Explicit non-goals and out-of-scope items.
- Key constraints, assumptions, and measurable success criteria.
- If updating: section-by-section delta (added, modified, removed) relative to the existing canonical spec.
- Canonical spec path, dated spec path, glossary target (existing doc to update, or new parallel `GLOSSARY.md` path), and any same-day dated-spec collision warning.

Request explicit approval to write both spec files and update the glossary (recommended option first, e.g., `Approve — write both spec files and glossary (Recommended)`, plus options to revise a decision or change the slug; if the dated spec already exists, include overwrite vs. pick a new slug in this same prompt). If decisions or the slug change, resolve follow-ups and re-confirm.

### 5. Write both spec files and glossary after approval

Before writing, re-verify `<date>` and the `<dated-spec-path>` collision, and read the template or external format per Shared rules. If the canonical path state changed since Step 4, pause and ask: if a `create` target now exists, ask whether to switch to `update` or abort; if an `update` target disappeared, ask whether to switch to `create` or abort. If a dated-spec collision appeared since Step 4, ask overwrite vs. new slug before writing.

- **Canonical spec (`create`):** Follow the template's (or external system's) exact section order. In **Open Questions & Resolved Decisions** (or the external system's equivalent section; omit if the format has no decision log), state `None` for open questions (or only explicit deferrals), plus resolved decisions and rejected alternatives. Set metadata per Shared rules.
- **Canonical spec (`update`):** Update only affected sections in place, preserving unaffected wording, ordering, and formatting verbatim — the only exceptions are metadata lines and the decision-log section. Add missing required sections in order. Propagate renames/removals across glossary, cross-references, and dependent sections, and resolve contradictions only in affected sections. Update **Open Questions & Resolved Decisions** (or the external system's equivalent section; omit if an external format has no decision log), preserving prior entries unless superseded.
- **Dated spec:** Follow Metadata for the `create` snapshot or `update` diff. For `update`, cover only added, modified, or removed requirements with concrete behavior, data/API contracts, UI states, edge cases, permission effects, and testable acceptance criteria; include only minimal context (`currently X → now Y`) with a plain title and requirements.
- **Glossary:** Update the resolved glossary target per Shared rules.

### 6. Report, then continue or stop

Report all saved paths (canonical spec, dated spec, and the glossary doc updated or created) and a brief summary of what was created or updated. If `.agents/` is gitignored, note that the dated spec is local and untracked. Do not start planning, implementation, or other edits in the same turn. For multi-subsystem work, continue to the next approved subsystem per Scope-splitting; otherwise stop.
