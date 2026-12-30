#!/usr/bin/env python3
# Create or refresh the standard project docs in docs/ with their canonical headers,
# and register them in the root AGENTS.md. --register-only registers existing docs
# without modifying them; --dry-run previews planned actions and boundaries without writing.
#
# Each stored header is the doc's canonical boilerplate (H1 + preamble + embedded
# MAINTENANCE GUIDE comment + "---"). New files also receive that doc's empty-state
# scaffold, so a fresh file is valid per its own guide immediately. Refreshing an
# existing file replaces only the boilerplate header and keeps the rest. The
# AGENTS.md Project Docs entries are the canonical entries for each doc, grouped under the
# "Auto Update" and "Manual Update" subsections. Docs are written under ./docs relative to the
# current working directory (run from the project root).

import argparse
import sys
from pathlib import Path

_ABSENT = object()
HEADER_ARCH = r"""# Architecture

This is the live, as-built architecture reference. It describes the code as it
exists today, not planned or historical designs. When this document and the code
disagree, the code wins — update this document in the same change. Canonical
terms live in [`GLOSSARY.md`](GLOSSARY.md), rationale in
[`DECISIONS.md`](DECISIONS.md), open defects in [`ISSUES.md`](ISSUES.md),
structural debt in [`TECH_DEBT.md`](TECH_DEBT.md), and operational gotchas
in [`NOTES.md`](NOTES.md).

<!--
ARCH.md MAINTENANCE GUIDE (FOR AGENTS & CONTRIBUTORS)

PURPOSE & SCOPE
- Audience: Engineers and LLM agents needing an accurate map of the codebase.
- Purpose: Authoritative as-built reference of system structure, boundaries,
  runtime topology, data/control flows, schemas, contracts, cross-cutting
  mechanisms, extension points, deployment, and test/quality gates.
- Code-First Rule: Derive every claim directly from source, config, build, and
  CI files (package manifests, entry points, schemas, routes, tests). Never
  document theoretical patterns or unimplemented plans.

UPDATE TRIGGERS
Update docs/ARCH.md whenever a change alters any of the following:
- Process/runtime topology, concurrency model, or lifecycle ownership.
- External API, CLI, RPC, or MCP tool surface and payload contracts.
- Configuration sources, discovery precedence, or environment overrides.
- Database schemas, migrations, identity/invalidation keys, or vector/cache layouts.
- Core data, ingestion, or query/read-path pipelines.
- Cross-cutting boundaries (auth, error handling, logging, security, OS behavior).
- Plugin/extension contracts, deployment/install layout, or test/CI quality gates.
- Any spotted mismatch between this file and actual code.

INCLUSION / EXCLUSION CRITERIA
- INCLUDE:
  - Verified stack, architectural style/hybrids, and explicit In-Scope vs.
    Out-of-Scope boundaries.
  - Runtime topology, process/thread ownership, and dependency direction rules.
  - Component inventory, internal abstractions, interaction protocols, and
    concrete extension mechanisms.
  - Data architecture: domain entities, relationships, actual DDL/schemas,
    consistency/caching/invalidation rules, and filesystem layout.
  - Cross-cutting implementation patterns (auth/secrets, error/retry/fallback,
    logging/observability, input validation, config precedence).
  - Deployment/install topology and test layers + runnable quality-gate commands.
- EXCLUDE (ROUTE ELSEWHERE OR OMIT):
  - Why a choice was made / alternatives considered -> DECISIONS.md
  - Functional bugs or regressions -> ISSUES.md
  - Structural debt, layer violations, or smells -> TECH_DEBT.md
  - Operational quirks or debugging tips -> NOTES.md
  - Standalone term definitions -> GLOSSARY.md
  - Speculative roadmaps, exhaustive line-by-line code dumps, or boilerplate
    sections for technology stacks not detected in the codebase.

STRUCTURE & FORMATTING
- Top-level sections: Numbered H2 headings (`1. Purpose and scope` .. `13. ...`)
  separated by `---` horizontal rules on their own lines.
- Subsections: Numbered H3 headings (`2.1 ...`, `6.1 ...`). Omit unused optional
  subsections; never leave empty "TBD" sections.
- Canonical section order (adapt domain-specific titles to the codebase):
  1. Purpose and scope
  2. Runtime topology
  3. Primary write / ingestion data flow
  4. Primary read / query paths
  5. Domain model
  6. Data architecture
  7. Component design
  8. External interface / API contracts
  9. Cross-cutting concerns
  10. Extension points
  11. Install and launch architecture
  12. Testing architecture
  13. Maintaining this document
- Tables: Use compact Markdown tables for inventories, configs, and schemas.
- Diagrams: Use fenced ASCII diagrams with Unicode arrows (`→`, `──►`, `▼`).
  Never use --&gt; inside HTML comments or diagrams that could break parsers.
- Code blocks: Always specify a language tag (`sql`, `json`, `bash`, `text`).

QUALITY & STYLE RULES
- Tense & Tone: Present tense, declarative, terse, and high-signal. No filler.
- Verification: Inspect actual files before writing; cite exact module paths,
  symbol names, config keys, and CLI commands in backticks.
- Consistency: Match canonical vocabulary in GLOSSARY.md and link ADRs inline
  (e.g., `(ADR-005)` or `[ADR-015](DECISIONS.md#...)`) without duplicating rationale.
- Privacy/Safety: Never embed real secrets, tokens, or personal local paths in
  examples; use placeholders (`<workspace>`, `~/.app/`).

LIFECYCLE & WORKFLOW
1. Inspect diff/codebase: Detect active stack, entry points, schemas, and configs.
2. Add: Insert new components/endpoints/tables into the matching numbered section.
3. Modify: Update flows, config tables, and schemas in place to match the code.
4. Retire: Delete removed components, flags, and endpoints from ARCH.md (history
   belongs in git and DECISIONS.md, not stale sections here).
5. Reconcile: If an existing section contradicts the code, fix ARCH.md immediately.

ANTI-PATTERNS
- Documenting planned features, aspirational clean layers, or unverified memory.
- Mixing ADRs, bug lists, or tech-debt commentary into ARCH.md.
- Leaving stale DDL, obsolete CLI flags, or dead module names after refactors.
- Including framework sections (e.g., React/Java/.NET) not present in the repo.
- Using vague qualifiers ("probably", "usually", "various helpers").

EXAMPLE LAYOUT (4-SPACE INDENTED)

    ## 1. Purpose and scope

    | In scope | Out of scope |
    |---|---|
    | `<core capability>` | `<explicit boundary>` |

    ---

    ## 2. Runtime topology

    ### 2.1 Default mode (`mode: <name>`)

    ```text
    caller ──► <entry-point> ──► <worker/store>
    ```

    | Process / thread | Role | Owns |
    |---|---|---|
    | `<process>` | `<role>` | `<resources>` |

    ---

    ## 3. <Write / ingestion> data flow

    ```text
    input event → filter/debounce → bounded queue → <unit_of_work>() → store
    ```

    ### 3.1 Reconciliation backstops

    1. **Startup reconcile** — `<initial catch-up behavior>`.

    ---

    ## 4. <Read / query> paths

    ### 4.1 <Query path name>

    1. `<Step 1: parse/validate>`
    2. `<Step 2: query store and rank/merge>`

    ---

    ## 5. Domain model

    | Entity | Identity | Key attributes |
    |---|---|---|
    | **<Entity>** | `<unique key>` | `<core fields>` |

    Relationships: `<EntityA> 1—* <EntityB>`.

    ---

    ## 6. Data architecture

    ### 6.1 Primary store (`<path-or-engine>`)

    ```sql
    CREATE TABLE <entity> (id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE);
    ```

    ### 6.2 Secondary / index store

    - `<Engine>`: `<key structure, consistency, and identity binding rules>`.

    ### 6.3 Filesystem layout

    ```text
    <root>/
      <data-dir>/
        <db-file>
        log/<role>.log
    ```

    ---

    ## 7. Component design

    | Module | Responsibility |
    |---|---|
    | `src/<pkg>/<mod>.py` | `<single-sentence role>` |

    ### 7.1 Configuration

    | Config key | Environment | Default |
    |---|---|---|
    | `<section.key>` | `<ENV_VAR>` | `<default>` |

    ---

    ## 8. <Interface / API> surface

    ### 8.1 `<operation_name>`

    | Input | Type | Default | Notes |
    |---|---|---|---|
    | `<param>` | string | required | `<constraint>` |

    ```json
    {"status": "ok", "results": []}
    ```

    ---

    ## 9. Cross-cutting concerns

    ### 9.1 Error handling
    `<Exception hierarchy and fail-soft vs. fatal boundaries.>`

    ### 9.2 Concurrency and consistency
    `<Locks, leases, read-only isolation, and ordering guarantees.>`

    ### 9.3 Logging and observability
    `<Log destinations, levels, redaction rules, and status signals.>`

    ### 9.4 Security boundaries
    `<Auth tokens, file permissions, and non-sandbox boundaries.>`

    ### 9.5 Platform behavior
    `<OS-specific watchers, locks, sockets/pipes, or process flags.>`

    ---

    ## 10. Extension points

    | Extension | Mechanism | Rules |
    |---|---|---|
    | `<plugin type>` | `<discovery path>` | `<override/validation rules>` |

    ---

    ## 11. Install and launch architecture

    ```text
    source ──<installer>──► runtime copy ──► <launcher> ──► entrypoint
    ```

    ---

    ## 12. Testing architecture

    ### 12.1 Test isolation
    `<Env overrides and fixtures isolating tests from user/global state.>`

    ### 12.2 Test layers

    | Layer | What it covers |
    |---|---|
    | Unit | `<isolated modules>` |
    | Integration | `<end-to-end flows with real/stubbed boundaries>` |

    ### 12.3 Quality gates

    ```bash
    <lint / typecheck / test commands>
    ```

    ---

    ## 13. Maintaining this document

    Update triggers and companion-doc split (`ARCH.md`, `DECISIONS.md`,
    `ISSUES.md`, `TECH_DEBT.md`, `NOTES.md`, `GLOSSARY.md`).
-->

---

"""
HEADER_DECISIONS = r"""# Architecture Decision Records

Concise record of current, architecturally significant choices in this project—capturing the context, decision, and trade-offs behind non-obvious structure and dependencies. Read the relevant entry before modifying or reverting established behavior.

<!--
DECISIONS.md MAINTENANCE GUIDE (FOR AGENTS & CONTRIBUTORS)

PURPOSE & SCOPE
- Canonical, single-file reference of current, accepted architectural decisions
  for future engineers and autonomous agents.
- Explains *why* active structural, dependency, and cross-cutting design choices
  exist.
- NOT a historical archive, changelog, task/issue tracker, release note, API doc,
  or how-to guide.

UPDATE TRIGGERS
Update `docs/DECISIONS.md` before ending a session or finalizing a change whenever you:
- Introduce, swap, or retire a technology, framework, protocol, or design pattern.
- Make a structural choice that constrains multiple modules or is costly to reverse.
- Supersede an existing ADR (overwrite it in place with the new decision and
  update its `## Entries` row).
- Deprecate an existing ADR (delete the entry and its `## Entries` row).
Record decisions alongside implementation—never leave active choices
undocumented or invalid entries behind.

INCLUSION / EXCLUSION CRITERIA
INCLUDE:
- Active framework, library, or runtime choices.
- Current data storage, schema paradigm, caching, or state-management architecture.
- Public API, IPC, or integration contracts and concurrency/deployment models.
- Security, authentication, or boundary rules and non-obvious constraints.

EXCLUDE:
- Proposed, rejected, deprecated, or historical superseded decisions (history
  belongs in git; note rejected alternatives briefly in `### Context` only when
  needed to justify the active choice).
- Routine bug fixes, patch/minor version bumps, or dependency hygiene.
- Local implementation details, variable naming, or behavior-preserving refactors.
- Trivial config/lint tweaks, temporary workarounds, or unmade hypotheticals.

STRUCTURE & FORMATTING
- Single H1: Keep `# Architecture Decision Records` as the only H1 in the file
  (per MADR / markdownlint MD025).
- Summary Index Table: Maintain `| ADR | Decision |` under `## Entries`
  in ascending numeric order. Every row must link to its section anchor
  (`[NNN](#adr-nnn-yyyy-mm-dd-kebab-case-title)`).
- Numbering: Use 3-digit zero-padded IDs (`ADR-001`, `ADR-002`, ...; expand to
  4 digits only past `999`). Deleted IDs may be reused or remaining entries
  renumbered (update `## Entries` and any cross-links if renumbering).
- Entry Heading: `## ADR-NNN (YYYY-MM-DD): <Short Descriptive Title>` (H2 so
  file keeps one H1). Use the decision's current effective date and update
  it—along with the `## Entries` anchor—whenever an entry is superseded.
- Do NOT include a `**Status**` line—every entry in this file is current and
  accepted.
- Required Subsections (exact names and H3 level, in order):
    ### Context
    ### Decision
    ### Consequences
- Required Consequences Fields:
    **Good**: <Positive outcomes.>
    **Bad**: <Real trade-offs, costs, or limitations.>
    **Mitigations**: <Guardrails or follow-up actions; omit ONLY if none apply.>
- Never omit `### Context`, `### Decision`, `### Consequences`, `**Good**:`, or
  `**Bad**:`. Keep only valid, current entries in ascending numeric order
  (`ADR-001` .. `ADR-NNN`).

QUALITY & STYLE RULES
- Tense & Tone: Neutral, factual, concise (~15-25 lines per entry). Use past
  tense for `Context` ("Faced..."), present/imperative for `Decision` ("Use...").
- Honesty: Document genuine downsides in `**Bad**:`; no choice is cost-free.
- Verifiability: Ground claims in concrete constraints, observed measurements,
  or repo-relative paths and ADR IDs (`ADR-NNN`). Avoid vague adjectives
  ("faster", "cleaner", "better") without specifics.
- Cross-Links: Reference related decisions inline as `ADR-NNN` (e.g., `see ADR-002`).

LIFECYCLE & WORKFLOW
- Add: Append the new accepted entry at the end of the file with the next
  `ADR-NNN` (or reuse a freed ID) and add its matching row to `## Entries`.
- Clarify: Edit wording or details in place to keep an active entry accurate.
- Supersede: Update/overwrite the superseded `ADR-NNN` entry in place—updating
  its `(YYYY-MM-DD)` date, title, `### Context`, `### Decision`, and
  `### Consequences`, plus its matching row and anchor in `## Entries`—so only
  the current decision remains.
- Deprecate: Delete retired entries whose decision no longer applies, remove
  their rows from `## Entries`, and clean up any stale cross-links (reusing
  freed IDs or renumbering remaining entries as needed).

ANTI-PATTERNS
- Retaining `Deprecated`, `Rejected`, `Proposed`, or old `Superseded` entries.
- Appending a new ADR that contradicts an existing one instead of overwriting
  the superseded entry in place.
- Adding extra H1 (`#`) headings, skipping required subsections, or forgetting to
  update the `## Entries` index table / anchor links (or cross-links after
  renumbering).
- Writing `**Bad**: None.` or omitting trade-offs.
- Recording implementation steps, file diffs, or routine bug fixes as ADRs.

EXAMPLE LAYOUT (4-SPACE INDENTED)

    ## Entries

    | ADR | Decision |
    |---|---|
    | [001](#adr-001-yyyy-mm-dd-short-descriptive-title) | Short descriptive title |

    ---

    ## ADR-001 (YYYY-MM-DD): Short Descriptive Title

    ### Context

    <2-4 sentences describing the problem, technical constraints, and forces
    requiring a decision. Cite affected components or prior ADRs if relevant.>

    ### Decision

    <1-3 sentences stating the exact choice made and any firm boundaries.>

    ### Consequences

    **Good**: <Concrete benefits and enabled capabilities.>

    **Bad**: <Accepted costs, complexity, or limitations.>

    **Mitigations**: <Steps or controls reducing the bad consequences.>

-->

---

"""
HEADER_GLOSSARY = r"""# Glossary

Canonical ubiquitous-language reference for this project: one preferred term per concept, its definition, and rejected aliases under `_Avoid_`.

<!--
GLOSSARY.md MAINTENANCE GUIDE (FOR AGENTS & CONTRIBUTORS)

PURPOSE & SCOPE
- Canonical ubiquitous-language reference for this repository/context, written for developers and AI agents.
- Not a user guide, API reference, changelog, or general software engineering dictionary.

UPDATE TRIGGERS
Update this file in the same task/PR before concluding whenever you:
- Introduce a new project-specific concept, architecture role, tool, or config artifact.
- Rename, split, merge, or redefine an existing canonical term.
- Retire a component or alias that could still cause naming confusion.
- Resolve terminology ambiguity across code, tests, or docs.

INCLUSION / EXCLUSION CRITERIA
- Include: Project-specific domain/system concepts, canonical names chosen over competing synonyms, and named tools/components with distinct conceptual roles.
- Exclude: General programming concepts (timeouts, error types, utility patterns, standard protocols), transient local variables, and step-by-step implementation details.
- Litmus test: "Is this unique to this project's context, or general programming vocabulary?" Only the former belongs.

STRUCTURE & FORMATTING
- Top of file: H1 context title followed by a 1–2 sentence overview paragraph.
- Sections: Start with `## Language`. Add `## <Cluster>` H2 sections only when 3+ related terms form a natural group. Omit empty sections; do not use H3+ headings.
- Ordering & IDs: Group logically within sections; do not add numbering, dates, status tags, or custom IDs.
- Entry syntax (separate entries with one blank line; no bullets or nested lists):
  - Line 1: `**Canonical Term**:` (optional plain `(qualifier)` before `:`). Use sentence-style casing for prose concepts; preserve exact casing for literal tool/command names (e.g., `**tool_name**:`).
  - Line 2+: 1–2 sentence definition.
  - Final line: `_Avoid_: synonym1, synonym2` (append `(in prose)` or `(retired)` in parentheses when disambiguating).

QUALITY & STYLE RULES
- Be opinionated: pick one canonical term per concept and list all rejected aliases under `_Avoid_`.
- Keep definitions tight: 1–2 sentences max, present tense, declarative. Define what the concept IS, not how it works step-by-step or why it exists.
- Verify against the codebase: confirm file paths, config keys, defaults, and exact tool/symbol names in code before adding or editing an entry.
- Cross-references: refer to other glossary entries inline using their canonical spelling (italicized if helpful); avoid external URLs or line-number links.

LIFECYCLE & WORKFLOW
- Add: Place under the fitting `## <Cluster>` or `## Language`; create a new `##` section only when a cohesive cluster emerges.
- Revise: Edit definitions in place when boundaries, paths, or defaults change while keeping the 1–2 sentence cap.
- Rename / Consolidate: Replace the bold term with the new canonical name and move the old name into `_Avoid_` (optionally tagged `(retired)`).
- Retire: Remove entries for deleted concepts. If the old term still appears in legacy files or prompts, keep it in the replacement entry's `_Avoid_` list rather than keeping a dead entry.

ANTI-PATTERNS
- Adding general programming terms or standard library/protocol concepts.
- Defining two synonyms as separate entries instead of choosing one and putting the other in `_Avoid_`.
- Writing multi-paragraph explanations, tutorials, or historical rationale inside definitions.
- Leaving empty `##` sections, using bullet points inside entries, or omitting `_Avoid_` when known aliases exist.

EXAMPLE LAYOUT (4-SPACE INDENTED)
    # Billing

    Processes customer invoices and tracks payment settlement for fulfilled orders.

    ## Language

    **Invoice**:
    A request for payment issued to a customer after order fulfillment.
    _Avoid_: bill, statement, payment request

    **Ledger entry** (settled):
    An immutable accounting record created once an invoice payment clears.
    _Avoid_: transaction, receipt (in prose)

    ## Operations

    **reconcile_invoices**:
    Scheduled job that matches bank settlement records against open invoices.
    _Avoid_: sync_bills, payment_sweep
-->

---

"""
HEADER_ISSUES = r"""# Issues

Ongoing issue tracker for open bugs, defects, and gaps found while working on
this repository — by humans or by LLM sessions.

<!--
ISSUES.md MAINTENANCE GUIDE (FOR AGENTS & CONTRIBUTORS)

PURPOSE & SCOPE
- Role: Single local-markdown tracker of currently OPEN bugs, defects, and
  actionable codebase, test, tooling, or documentation gaps.
- Audience: Humans and LLM agents working in this repository.
- Not for: Operational gotchas or non-defect notes (put those in NOTES.md),
  feature brainstorms/specs, or an archive of resolved issues.

UPDATE TRIGGERS
- Add an entry whenever a bug, defect, or gap is flagged during a session —
  however small, and even if only mentioned in passing in a summary.
- Update an existing entry in place if its cause or fix changes while open.
- Delete an entry immediately once its fix is completed and verified.
- Check this file before ending a session if any defect was found or fixed.

INCLUSION / EXCLUSION CRITERIA
- Include: Verified or directly observed defects, failing checks, and gaps.
- Exclude:
  - Operational gotchas and non-defect tips (move to NOTES.md).
  - Fixed or obsolete issues (delete rather than marking done).
  - Unverified guesses (inspect relevant files before recording).

STRUCTURE & FORMATTING
- Top-level sections: `# Issues`, short preamble, this guide, then `## Open`.
- Always keep `## Open` present, even when empty (leave no entries beneath it).
  Never create a `## Closed` or `## Resolved` section.
- ID scheme: `ISS-NNN` using the next positive integer above every ID ever
  used (check git history if the current entries do not show it; start at `1`).
  Never reuse retired IDs or renumber existing entries.
- Entry order: Ascending `ISS-NNN` under `## Open`.
- Required fields per entry (exact order, four bullets):
  - `Symptom`: Observable error, failing command, or broken behavior.
  - `Where flagged`: `<session or task context>`.
  - `Cause`: Backticked `path/to/file:line` and concise root cause
    (write `Unknown (not yet inspected)` only if uninvestigated).
  - `Suggested fix`: Concrete command, code change, or doc update.
- Formatting: Use ISO dates (`YYYY-MM-DD`) and backticks for file paths,
  line references (`file:line`), commands, and symbols.

QUALITY & STYLE RULES
- Be brief, factual, and direct; keep each bullet to 1–2 short sentences.
- Inspect `docs/ISSUES.md` and the affected files before editing. Never guess
  `file:line` locations, symptoms, or fixes.
- Make surgical edits only: preserve unrelated open entries verbatim.

LIFECYCLE & WORKFLOW
- Read first: Check existing `## Open` entries to avoid duplicates and compute
  the next `ISS-NNN`.
- Reference & link: Refer to entries by `ISS-NNN` in commits or PRs (do not
  use GitHub `#<n>` syntax).
- Close by deleting: Local-markdown entries do NOT auto-close on PR merge.
  Delete the entire `### ISS-NNN` heading and its bullets once fixed (either
  in the fixing commit/PR or manually afterward).
- Verify: Re-read the diff after editing to confirm schema compliance and
  that no unrelated lines changed.

ANTI-PATTERNS
- Marking an entry done, struck through, or moved to `## Closed` instead of
  deleting it.
- Logging operational gotchas or workarounds here instead of `NOTES.md`.
- Assuming GitHub tracker behavior (`#<n>` references or PR auto-closing).
- Omitting required bullets, writing long narratives, or guessing `file:line`.
- Reordering or reformatting existing open entries without cause.

EXAMPLE LAYOUT (4-SPACE INDENTED)
    ## Open

    ### ISS-NNN (YYYY-MM-DD): <short, specific summary>

    - **Symptom**: `<command or action>` fails with `<brief observed error>`.
    - **Where flagged**: <task or check where discovered>.
    - **Cause**: `<path/to/file>:<line>` <concise explanation of defect>.
    - **Suggested fix**: <exact command or minimal change>, then re-run
      `<verification command>`.
-->

---

"""
HEADER_NOTES = r"""# Notes

Gotchas, oddities, and verified findings that are not open issues (`ISSUES.md`).
Read this before a live or coding session — the quirks below cost real time to rediscover.

<!--
NOTES.md MAINTENANCE GUIDE (FOR AGENTS & CONTRIBUTORS)

PURPOSE & SCOPE
- Audience: Future LLM agents and developers before coding, debugging, or running live sessions.
- Is: A dense operational reference of verified gotchas, non-obvious invariants, environment/tooling quirks, and fragile coupling that cost real time to rediscover.
- Is NOT: An issue tracker (`ISSUES.md`), architecture log (ADRs), changelog, TODO list, or general API tutorial.

UPDATE TRIGGERS
Update this file at the end of a session (or immediately during work) whenever you:
- Discover and verify a non-obvious failure mode, race, timeout, platform quirk, or workaround.
- Change a default, path, config key, ordering invariant, or constraint already documented here.
- Fix a bug whose regression prevention relies on preserving a hidden constraint (cite `(ISS-NNN)`).
- Retire a component, flag, or workaround, making its existing note obsolete.

INCLUSION / EXCLUSION CRITERIA
- Include:
  * Silent failure modes and ordering invariants ("must run X before Y because Z silently breaks").
  * Host/OS/tool/SDK version quirks, port/path/permissions traps, and test-harness constraints.
  * Intentional design traps where the "obvious" refactor breaks a subtle contract.
- Exclude:
  * Open bugs, unverified theories, or unresolved regressions (file in `ISSUES.md` instead).
  * Routine feature summaries, git-history narration, or facts obvious from reading one short function.
  * Speculative advice not directly observed in code, logs, or test runs.

STRUCTURE & FORMATTING
- Top-level structure: Keep `# Notes` and the short preamble visible; keep all entries under `## <component-or-area>` headings.
- Headings: Use short, lowercase component/area names (no `###` subheadings; omit empty `##` sections).
- Numbering/IDs: Do NOT assign numeric IDs (no `NOTE-01`). Use unnumbered `- ` bullets under each `##` heading.
- Sub-items: Keep bullets flat. Use indented numbered items (`  1. `) only for 2-4 tightly coupled consequences of a single root cause.
- Bullet anatomy:
  `- YYYY-MM-DD: **<Bold lead-in rule or quirk>** [(<ref>)]: <mechanism, what breaks if violated, exact symbol/path/workaround>.`
- Dates & versions: Prefix every entry with its ISO `YYYY-MM-DD` date; pin exact versions when version-specific (e.g., `SDK 2.x`).
- Cross-links: Put symbols, files, keys, and env vars in inline backticks; reference `(ISS-NNN)` or `(ADR-NNN)` inline when relevant.

QUALITY & STYLE RULES
- Tone & tense: Terse, factual, imperative or present tense for active invariants; past tense only for the observed failure/repro.
- Brevity: Target 1-4 sentences (one paragraph) per bullet.
- Evidence required: State concrete thresholds, paths, error behaviors, and symbols rather than vague adjectives ("slow", "broken"). Always pair a prohibition ("never do X") with its failure mode and the safe alternative.

LIFECYCLE & WORKFLOW
- Add: Append a new bullet under the most specific existing `## <component-or-area>` (or create a new `##` section). Merge closely related facts into one bullet instead of fragmenting.
- Edit in place: When behavior, defaults, or paths change, rewrite the existing bullet in place and update its date. Never append a second bullet that contradicts an older one.
- Promote/Migrate: Move unresolved defects to `ISSUES.md`. If an architectural choice gets an ADR, link `(ADR-NNN)` and keep only the operational footgun here.
- Retire: Delete bullets when the underlying component or quirk is removed, unless residual disk/state cleanup remains relevant (narrow the note to that residue).

ANTI-PATTERNS
- Dumping raw terminal logs, multi-paragraph essays, or fenced code blocks into bullets.
- Recording unverified guesses, open bugs, or personal workspace state irrelevant to other sessions.
- Writing "Do not change X" without explaining *what breaks* and *what to do instead*.
- Leaving stale bullets intact after refactoring, or leaving empty `##` sections behind.

EXAMPLE LAYOUT (4-SPACE INDENTED)

    ## worker-runtime

    - 2026-05-14: **Flush queue state before releasing the process lock** (`runtime.stop`): `clear_dirty_flags` is unscoped; releasing the lock first lets a newly spawned worker lose dirty state written concurrently. Always join background threads and flush while the lock is held.
    - 2026-06-02: **Loopback probes must target `127.0.0.1`, not `localhost`** (ISS-12): On dual-stack hosts where the service binds IPv4 only, `localhost` stalls on IPv6 connect timeouts (~1 s per request). Pass URLs through `net.ipv4_loopback` before calling the HTTP client.
-->

---

"""
HEADER_RUNBOOK = r"""# Runbook

Repeatable operational procedures for this repository, executed by operators or agents under time pressure. Each entry covers one verified task; see [Entries](#entries) below to locate a procedure.

**Risk legend:** `SAFE` (reads or disposable writes) · `OPERATOR` (recoverable state changes) · `MANUAL` (actions outside the terminal) · `DESTRUCTIVE` (deletion or irreversible change).

<!--
RUNBOOK MAINTENANCE GUIDE (FOR AGENTS & CONTRIBUTORS)

PURPOSE & SCOPE
- Repeatable, ordered operational procedures executed under time pressure (setup, probes, recovery, cleanup, release).
- Intended reader: an operator or agent executing a task mid-incident or mid-workflow.
- NOT for design rationale, architecture docs, API/config reference, or changelogs.

UPDATE TRIGGERS
Update this file before ending a session whenever you:
- Add a new repeatable operational workflow.
- Change commands, flags, paths, config keys, or expected output for an existing entry.
- Execute a [DRAFT] entry or branch in a real run (confirm steps and remove [DRAFT], or record observed failures).
- Confirm a new failure mode and its fix during a real run.
- Retire an obsolete workflow or step.

INCLUSION / EXCLUSION CRITERIA
- Include: one focused, repeatable task per entry; only steps and failures confirmed by a real run (or marked [DRAFT] if untested).
- Exclude: imagined procedures not marked [DRAFT], one-off commands, background prose, design rationale, and non-executable reference material.

STRUCTURE & FORMATTING
- Single H1: Keep `# Runbook` as the only H1 in the file.
- Summary Index Table: Maintain `| RUN | Procedure |` under `## Entries` in ascending numeric order. Every row must link to its section anchor (`[NNN](#run-nnn-yyyy-mm-dd-risk-kebab-case-title)`).
- File order: visible preamble -> this comment -> `## Entries` index table -> `## RUN-NNN ...` sections in ascending ID order.
- IDs: sequential 3-digit zero-padded IDs (`RUN-NNN`, starting at 001). Assign the next free ID. Never renumber entries or reuse retired IDs.
- Entry heading: `## RUN-NNN (YYYY-MM-DD) (<RISK>): <imperative task>` (append `[DRAFT]` if untested).
- Risk tags: `SAFE`, `OPERATOR`, `MANUAL`, `DESTRUCTIVE`. Combine with `, ` when multiple apply (e.g., `OPERATOR, MANUAL`).
- Summary paragraph (required): 1-2 sentences right under the heading stating what the procedure does and what it does NOT cover.
- Steps (required): numbered ordinal steps (`1.`, `2.`, ...), one action per step, copy-pasteable code block, and `Expected: <observable result>.` when it helps confirm success.
- Troubleshooting (optional; omit heading if no confirmed failures exist): `**Troubleshooting**`, followed by symptom-first bullets ordered from cheapest to most expensive diagnostic: ``- **`<verbatim symptom>`**: <cause>. Fix: `<command>`.``

QUALITY & STYLE RULES
- Voice & brevity: imperative or present tense, concise, high-signal; no filler or historical commentary.
- Truth & placeholders: record only steps and failures observed in a real run. Keep unknown values visibly bracketed as `[placeholder]` and explain how to obtain them; never invent values. Mark untested entries or branches `[DRAFT]` and ask the first real runner to report back.
- Commands: copy-pasteable with concrete values where known; label variants inside the code block (`# safe mode` / `# live mode`).
- Ordering & safety: state wrong-order consequences inline before hazardous steps. For `OPERATOR` or `DESTRUCTIVE` entries, state the rollback path (or plainly note that none exists) and end with a verification step proving the final observable state. Mark the preferred path `(recommended)` when alternatives exist.

LIFECYCLE & WORKFLOW
- Add: assign the next free `RUN-NNN`, add a row to `## Entries`, and append the entry using the Example Layout below.
- Update: edit commands, expected results, and troubleshooting inline when behavior changes; remove obsolete steps.
- Promote draft: after a real run confirms the steps, update observed outputs, fill resolved placeholders, and remove `[DRAFT]`.
- Retire: delete the `## RUN-NNN` section body and update its `## Entries` row to `| [NNN](#...) | Retired - <reason or replacement RUN-NNN> |` so the ID is never reused.

ANTI-PATTERNS
- Writing desk-imagined steps without `[DRAFT]`.
- Inventing tokens, ports, hostnames, or IDs instead of using `[bracketed placeholders]`.
- Renumbering entries or reusing retired `RUN-NNN` IDs.
- Putting multiple actions in one step, or using bullets instead of numbered steps.
- Writing vague troubleshooting ("check logs") instead of verbatim symptom + cause + exact fix.
- Leaving stale commands after changing code/tooling, or adding design rationale.

EXAMPLE LAYOUT (4-SPACE INDENTED)

    ## Entries

    | RUN | Procedure |
    |---|---|
    | [001](#run-001-yyyy-mm-dd-operator-imperative-task) | <imperative task> |

    ---

    ## RUN-001 (YYYY-MM-DD) (OPERATOR): <imperative task>

    <What this procedure does.> Does not <scope exclusion>. Rollback: <undo command, or "none; state change is irreversible">.

    1. <Perform one action (note wrong-order consequence if applicable)>:

       ```
       # safe mode (recommended)
       <command with [bracketed placeholder] - obtain via [how]>
       ```

       Expected: <observable result>.

    2. <Verify final observable state>:

       ```
       <verification command>
       ```

       Expected: <observable end state>.

    **Troubleshooting**

    - **`<verbatim error or log string>`**: <cause>. Fix: `<exact command>`.
-->

---

"""
HEADER_TECH_DEBT = r"""# Technical Debt Tracker

Canonical register of verified technical debt for this repository. Maintained autonomously by LLM agents and engineering contributors per the embedded specification below.

<!--
TECH_DEBT.md MAINTENANCE GUIDE (FOR AGENTS & CONTRIBUTORS)

PURPOSE & SCOPE
- Authoritative repo-local tracker for verified, actionable technical debt across code, security, architecture, dependencies, tests, performance, data, documentation, infrastructure, and process.
- Intended readers: autonomous coding/audit agents and engineers prioritizing, executing, or verifying debt paydown.
- NOT a product backlog, feature request list, functional user-bug tracker, ADR archive, sprint capacity planner, or refactoring tutorial.

UPDATE TRIGGERS
Update this file whenever ANY of the following occurs:
- Audit / Health Check: Asked to audit, inventory, assess code health, or rank what to refactor first (run applicable stack checks across scope and reconcile the full file).
- Debt Introduced: Before ending a session in which you add a workaround, TODO/FIXME/HACK, skipped test, suppressed lint/type check, pinned legacy dependency, or deferred design fix.
- Debt Discovered: Encountering qualifying, untracked debt in files read or modified during unrelated feature or bug work.
- Status / Scope Change: Starting, pausing, decomposing, re-scoping, reassigning, or moving/renaming files referenced by an active entry.
- Remediation Verified: After fixing debt AND confirming via re-scan/tests/build that the finding/metric dropped (never delete an entry on code edits alone).
- Component Retirement: When deleting or replacing code referenced by active entries.

STACK DETECTION & AUDIT CHECKS
Inspect root manifests before scanning to select applicable checks:
- Node / TypeScript / React (`package.json`): outdated/unused deps (`npm outdated`, `depcheck`/`knip`), CVEs (`npm audit`), strict typecheck (`tsc`), zero-warning lint (`eslint`), circular deps (`madge`), initial bundle size.
- PHP / Laravel (`composer.json`): outdated/unused deps (`composer outdated`), CVEs (`composer audit`), static analysis (`phpstan`), complexity/mess (`phpmd`), layer boundaries (`deptrac`).
- Database / MySQL (when schema/migrations/DB exist): migration-vs-schema drift, `EXPLAIN` / full table scans, unindexed FKs, missing FK constraints.
- Other Stacks (`pyproject.toml`, `go.mod`, `Cargo.toml`, etc.): run equivalent repo-native linters, typecheckers, complexity/coverage tools, and vulnerability scanners.
- Cross-Stack (all repos): secret scans (`gitleaks`/`trufflehog`), test coverage/runtime reports, git log aging on `TODO`/`FIXME`/`HACK` (>6 months), build/CI warnings, `CODEOWNERS`.

INCLUSION / EXCLUSION CRITERIA
INCLUDE an entry ONLY when directly observed in repo files or tool output and matching at least one category threshold below.

Canonical Category Slugs (normalize synonyms: `design`→`architecture`, `deps`→`dependency`, `perf`→`performance`, `docs`→`documentation`, `infra`→`infrastructure`):
- `code`:
  Subcategories: `large_function`, `high_complexity`, `deep_nesting`, `long_parameter_list`, `god_class`, `duplicate_code`, `dead_code`, `magic_numbers`, `commented_code`, `poor_naming`, `inconsistent_patterns`, `empty_catch_blocks`, `generic_exceptions`, `missing_error_handling`, `data_clumps`.
  Thresholds: functions >50 lines (>20 simple ops); cyclomatic complexity >10; nesting >4 levels; >4 params; class >300 lines or >15 public methods; duplicated blocks >30 lines or >3 similar blocks; unreachable/unused exports/commented-out blocks; magic numbers/hardcoded business literals; empty/generic/missing error handling.
- `security`:
  Subcategories: `secrets_in_code`, `missing_input_validation`, `weak_auth_hashing`, `unbounded_sessions`, `missing_rate_limiting`, `missing_security_headers`, `missing_authorization`.
  Thresholds: committed secrets/API keys/credentials (source or git history); public endpoints lacking schema/DTO/FormRequest validation; MD5/SHA-1 password hashing (require bcrypt/argon2id); unbounded sessions or un-rate-limited auth endpoints; missing CSP/HSTS/X-Content-Type-Options/Referrer-Policy; missing authorization checks on protected routes.
- `architecture`:
  Subcategories: `monolithic_design`, `circular_dependencies`, `god_object`, `inappropriate_intimacy`, `abstraction_inversion`, `leaky_abstractions`, `shotgun_surgery`, `broken_hierarchy`, `performance_bottlenecks`, `resource_contention`, `single_point_failure`.
  Thresholds: circular module dependencies; reversed layer dependencies (e.g., repository→service→UI); shotgun surgery (1 change requires edits in 5+ files); framework types leaking across layer boundaries; monolithic bottlenecks or single points of failure.
- `dependency`:
  Subcategories: `outdated_dependencies`, `vulnerable_dependencies`, `deprecated_dependencies`, `version_conflicts`, `license_violations`, `license_unknown`, `unused_dependencies`, `oversized_dependencies`, `redundant_dependencies`.
  Thresholds: >2 major versions behind; unmaintained/abandoned (>24 months without release); HIGH/CRITICAL CVEs; unused declared packages; version conflicts; incompatible/unknown licenses; unpinned or heavy single-purpose deps.
- `test`:
  Subcategories: `low_coverage`, `missing_unit_tests`, `missing_integration_tests`, `missing_end_to_end_tests`, `flaky_tests`, `slow_tests`, `brittle_tests`, `disabled_tests`, `unclear_test_intent`, `missing_test_data`, `environment_dependencies`.
  Thresholds: critical-path coverage <80%; missing unit/integration tests for critical logic/workflows; flaky tests on main; skipped/disabled tests without linked issue or removal date; test suite >10 min without documented budget; tests lacking meaningful assertions or test-data strategy.
- `performance`:
  Subcategories: `n_plus_one_queries`, `missing_pagination`, `bundle_bloat`, `missing_caching`.
  Thresholds: N+1 queries on list endpoints; unbounded list queries (missing pagination); initial frontend bundle >200 KB gzip or missing route-level code splitting; uncached expensive read/aggregation paths.
- `data`:
  Subcategories: `schema_drift`, `missing_indexes`, `orphaned_records`.
  Thresholds: production/actual schema diverging from migrations; unindexed FKs or hot-query columns causing sequential scans; unenforced FKs or orphaned child records.
- `documentation`:
  Subcategories: `missing_api_docs`, `outdated_api_docs`, `missing_comments`, `outdated_comments`, `missing_architecture_docs`, `missing_deployment_docs`, `missing_onboarding_docs`, `missing_docstring`.
  Thresholds: README contradicting current setup/dev workflow; comments contradicting code; public APIs/exports lacking docblocks or type hints; missing ADRs/architecture/deployment/onboarding docs; docs stale >3-6 months.
- `infrastructure`:
  Subcategories: `eol_runtime`, `deprecated_framework_api`, `build_warnings`, `secrets_management`, `missing_monitoring`, `inadequate_logging`, `missing_alerting`, `poor_observability`, `manual_deployment`, `missing_pipeline`, `environment_drift`, `hardcoded_config`, `missing_dr_plan`.
  Thresholds: EOL/near-EOL runtimes; deprecated framework APIs; non-zero build/compile/lint warnings; secrets outside a secret manager (plain env/long-lived shared creds); missing structured logs, error tracking, p95 latency metrics, SLO alerts, CI/CD, IaC, or DR plan; dev/staging/prod drift.
- `process`:
  Subcategories: `aging_todo_fixme`, `unscheduled_deprecation`, `untracked_debt`, `missing_codeowners`, `lingering_feature_flags`.
  Thresholds: `TODO`/`FIXME`/`HACK` >6 months old without owner/ticket; `@deprecated` without removal date/replacement; missing/stale `CODEOWNERS`; feature flags at 100% rollout >6 weeks without removal plan; ad-hoc untracked workarounds.

EXCLUDE:
- Unverified suspicions without observed `file:line`, symbol, or tool output.
- Cosmetic formatting already enforced by auto-formatters.
- Product feature requests or functional user-facing bugs unrelated to code/design/ops health.
- Speculative future-proofing without measurable current velocity, quality, reliability, or security cost.
- Trivial <15-min cleanups safe to fix immediately inline (fix now instead of logging overhead).
- Duplicate entries for the same root cause (consolidate systemic occurrences under one ID listing affected paths).

SCORING, EFFORT & PRIORITY MODEL
Impact Tiers (calibrated to 1-10 severity across velocity, quality, productivity, business):
- `CRITICAL` (9-10): Active security vulns/secrets, prod-breaking/data-loss risk, compliance/legal violations, team blockers.
- `HIGH` (7-8): Major velocity slowdown, regular prod defects, customer-facing quality/perf risk, severe arch/test gaps.
- `MEDIUM` (4-6): Moderate maintenance friction, localized complexity/duplication, partial observability/doc gaps.
- `LOW` (1-3): Minor doc/style/cleanup issues with negligible risk.

Effort Sizes:
- `XS`: 1-4 hours | `S`: 0.5-2 days | `M`: 3-5 days | `L`: 1-2 weeks | `XL`: 3+ weeks.
- Rule: Any `L` or `XL` entry MUST be decomposed into `XS`-`M` child items before entering `Planned` or `In Progress`.

Deterministic Priority Matrix (Effort x Impact):
- `P0`: `CRITICAL` + `XS`/`S`/`M`
- `P1`: `CRITICAL` + `L`/`XL` (decompose first), OR `HIGH` + `XS`/`S`/`M`
- `P2`: `HIGH` + `L`/`XL` (decompose first), OR `MEDIUM` + `XS`/`S`/`M`
- `P3`: `MEDIUM` + `L`/`XL` (decompose first), OR `LOW` (any effort)

Optional Quantitative Scoring (for `P0`/`P1` or tie-breaking when real telemetry exists; NEVER fabricate inputs):
- `Interest Rate = Impact (1-10) x Encounters per Sprint`
- `Cost of Delay = Interest Rate x Sprints Delayed x Team Multiplier`
- `WSJF = (Business Value [1-10] + Time Criticality [1-10] + Risk Reduction [1-10]) / EffortWeight (XS=1, S=2, M=5, L=8, XL=13)`
- `Quadrant`: `Reckless-Deliberate` (highest urgency), `Prudent-Deliberate`, `Reckless-Inadvertent`, `Prudent-Inadvertent`.

STRUCTURE & FORMATTING
Keep these exact 2 top-level `##` headings in order. Never delete a required heading; if a section has no entries, write `_None._` (and omit empty table headers):
1) `## Entries`
   - Markdown table of ALL active items (delete an item once it is resolved or
     declined; never keep terminal rows).
   - Exact columns: `| ID | Priority | Status | Category | Subcategory | Item | Location | Effort | Impact | Updated |`
   - Strict sort order: (1) Priority `P0`→`P3`, (2) Effort ascending `XS`→`XL` (break ties by higher CoD/WSJF if recorded, then ID ascending).
2) `## Debt Details`
   - One `### DEBT-NNN (YYYY-MM-DD): Short Title` subsection per active ledger row, in exact ledger sort order.
   - Required bullets: `**Category / Subcategory:**`, `**Status / Priority:**`, `**Location:**`, `**Evidence:**`, `**Impact Rationale:**`, `**Remediation Target:**`.
   - Optional bullets (omit if empty): `**Scoring:**` (`Quadrant` / `CoD` / `WSJF` / `Risk` / `Skill`), `**Dependencies / Ref:**` (parent/child IDs, PR/issue/ADR links, owner, tags).

Formatting Conventions:
- IDs: `DEBT-NNN` (zero-padded sequence >=3 digits starting at `001`; e.g., `DEBT-001`). Monotonic; NEVER reuse retired IDs.
- Dates: Strict ISO-8601 `YYYY-MM-DD`.
- Status Lifecycle: Active (`Identified`, `Analyzed`, `Prioritized`, `Planned`, `In Progress`, `Review`). Resolving or declining an item deletes it from the ledger; no terminal status is stored.
- Locations & Cross-links: Repo-relative paths with line ranges in backticks (e.g., `` `src/auth/login.ts:45-120` ``); cite only verified files, ADRs, or issue IDs.

QUALITY & STYLE RULES
- Tone & Brevity: Terse, objective, factual. Keep ledger `Item` titles <=70 chars; keep detail text to 1-3 crisp sentences.
- Evidence Mandate: Cite directly observed `file:line`, symbols, or command output. Never guess line numbers, CVEs, test timings, or coverage percentages.
- Targeted Update vs. Full Audit: When logging or closing individual items mid-task, update only the affected entries; reconcile the full file only during an audit.
- Verification Loop: Before deleting any item, re-run the relevant scan/test/lint/audit command to verify the finding disappeared or metric dropped. Rework that leaves debt metrics unchanged is not debt paydown.

LIFECYCLE & WORKFLOW
- Add: Assign next unused `DEBT-NNN`; set `Identified` (or `Analyzed`/`Prioritized` once scored); add row to `## Entries`, add block to `## Debt Details`.
- Promote / Edit: Advance `Status` (`Identified`→`Analyzed`→`Prioritized`→`Planned`→`In Progress`→`Review`); bump `Updated`; keep `## Entries` and `## Debt Details` synchronized.
- Decompose (`L`/`XL`): Create `XS`-`M` child `DEBT-NNN` entries referencing the parent ID; delete the oversized parent to avoid double-counting.
- Retire (resolved / declined): Local-markdown entries do NOT auto-close on PR merge. Delete the entire `### DEBT-NNN` block and its `## Entries` row once the fix is verified (or the item is declined), either in the fixing commit/PR or manually afterward.

ANTI-PATTERNS
- Logging speculative debt without inspecting code/output, or leaving stale `Location` paths after refactors.
- Deleting debt without post-fix verification confirming reduction.
- Marking an item done or struck through instead of deleting it, or reusing `DEBT-NNN` IDs.
- Fabricating `Interest Rate` / `Cost of Delay` scores when encounter/sprint data is missing.
- Scheduling unsplit `L`/`XL` items into `Planned` or `In Progress`.
- Adding refactoring tutorials, sprint velocity ratios, or general feature/bug tasks to this file.

EXAMPLE LAYOUT (4-SPACE INDENTED)

    ## Entries

    | ID | Priority | Status | Category | Subcategory | Item | Location | Effort | Impact | Updated |
    | :- | :- | :- | :- | :- | :- | :- | :- | :- | :- |
    | DEBT-002 | P0 | Prioritized | security | missing_input_validation | Public billing webhook skips schema/signature check | `src/api/webhook.ts:18-64` | S | CRITICAL | 2026-01-15 |

    ## Debt Details

    ### DEBT-002 (YYYY-MM-DD): Public billing webhook skips schema/signature check

    - **Category / Subcategory:** security / missing_input_validation
    - **Status / Priority:** Prioritized / P0 (Impact: CRITICAL, Effort: S)
    - **Location:** `src/api/webhook.ts:18-64`
    - **Evidence:** Route parses `req.body` directly without Zod schema or HMAC signature validation (`eslint`/manual audit).
    - **Impact Rationale:** Exposes billing state transitions to spoofed requests (9/10 security risk).
    - **Remediation Target:** Add HMAC verification middleware + strict DTO schema; verify with negative integration tests.
    - **Scoring:** Quadrant: Reckless-Deliberate | WSJF: 13.5 | Risk: low | Skill: mid
    - **Dependencies / Ref:** Tags: `security`, `api`
-->

---

"""
HEADER_TOOLS = r"""# Tools

Development helper scripts live in [`tools/`](../tools/) (top level). This file is their inventory.

<!--
TOOLS.md MAINTENANCE GUIDE (FOR AGENTS & CONTRIBUTORS)

PURPOSE & SCOPE
- Is: The canonical inventory of standalone developer/agent helper scripts in `tools/`
  and the mandatory pre-creation check before adding any new script.
- Is Not: A CLI flag manual, usage tutorial, changelog, or registry for application
  source code, build artifacts, or third-party binaries.
- Audience: LLM agents and developers maintaining this repository.

UPDATE TRIGGERS
- Check this file BEFORE writing any new helper script.
- Update this file IN THE SAME SESSION whenever a script in `tools/` is added,
  renamed, deleted, or modified in purpose, inputs/outputs, paths, or dependencies.

INCLUSION / EXCLUSION CRITERIA
- Include: Top-level standalone scripts/executables in `tools/` meant to be invoked
  directly.
- Exclude: Internal shared modules imported only by other scripts, uncommitted one-off
  scripts, generated artifacts, and exhaustive CLI flag lists (keep those in script
  help output or source docstrings).

STRUCTURE & FORMATTING
- Top-level structure: `# Tools`, short preamble linking [`tools/`](../tools/), this
  comment block, and `## Inventory`. Always keep `## Inventory` (if empty, put
  `_No tools registered._`); omit any extra sections.
- Ordering: Strictly alphabetical (case-insensitive) by exact filename.
- Entry format: Single-line bullet using ``- **`<Filename.ext>`** — <Summary>``
  (bold inline code filename, single space, em-dash `—`, single space).
- Metadata policy: No ID numbers, dates, versions, or inline status tags. Reference
  affected repo paths in inline code.

QUALITY & STYLE RULES
- Voice & Tense: Concise, third-person present tense starting with an action verb
  (e.g., "Validates...", "Exports...", "Cleans...").
- Brevity: 1 to 2 sentences on a single bullet line; no sub-bullets or code blocks.
- Verification: Read the actual script before writing or editing an entry. State what
  it does, key inputs/outputs or repo paths, and non-stdlib packages or external
  SDKs/tools required (note `Standard library only.` if none).

LIFECYCLE & WORKFLOW
- Add: Confirm no existing tool fits or can be extended; add script to `tools/`;
  insert entry in alphabetical order under `## Inventory`.
- Modify: Update the existing bullet in place if behavior, paths, or dependencies
  change.
- Rename: Update the backticked filename and re-sort alphabetically.
- Retire: Delete the bullet in the same session the script is removed from `tools/`
  (rely on git history; do not retain deprecated or struck-through entries).

ANTI-PATTERNS
- Adding a new script without first checking or extending existing tools.
- Documenting CLI flags, usage examples, or implementation internals here.
- Leaving stale/deleted entries, unsorted entries, or unverified claims.
- Using hyphens (`-`) instead of an em-dash (`—`), omitting bold/backticks on
  filenames, or adding sub-bullets.

EXAMPLE LAYOUT (4-SPACE INDENTED)

    ## Inventory

    - **`CheckAssets.py`** — Validates asset sizes under `assets/` against thresholds and exits non-zero on failure. Standard library only.
    - **`SyncSchemas.py`** — Regenerates bindings from `schemas/` into `include/generated/` via `codegen-cli` (Node.js).
-->

---

"""

SCAFFOLDS = {
    "arch": "",
    "decisions": "## Entries\n\n| ADR | Decision |\n|---|---|\n\n",
    "glossary": "## Language\n\n",
    "issues": "## Open\n\n",
    "notes": "",
    "runbook": "## Entries\n\n| RUN | Procedure |\n|---|---|\n\n",
    "tech-debt": "## Entries\n\n_None._\n\n## Debt Details\n\n_None._\n\n",
    "tools": "## Inventory\n\n_No tools registered._\n\n",
}

AGENTS_HEADING = "## Project Docs"
AGENTS_INTRO = "Read the relevant doc before planning or reporting work:"
AGENTS_AUTO_HEADING = "### Auto Update"
AGENTS_AUTO_SUBTEXT = (
    "These docs should be updated automatically according to the requirements of each doc."
)
AGENTS_MANUAL_HEADING = "### Manual Update"
AGENTS_MANUAL_SUBTEXT = (
    "These docs are manually updated by the user; do not modify them unless instructed to do so."
)
AGENTS_MANUAL_DEFAULT = "- None"
AGENTS_ENTRIES = {
    "arch": "- [docs/ARCH.md](docs/ARCH.md) — the live architecture overview (topology, data flow, domain/data model, component design, testing). **Update requirement:** update it whenever the project's structure, runtime topology, interfaces, schema, or behaviour changes; when the document and the code disagree, the code wins.",
    "decisions": '- [docs/DECISIONS.md](docs/DECISIONS.md) — architecture decision records (ADRs) in compressed form: the "why" behind structural, architectural, and dependency choices. **Update requirement:** read the relevant entry before changing behaviour that looks unusual, and add an entry for every new architectural decision.',
    "glossary": "- [docs/GLOSSARY.md](docs/GLOSSARY.md) — canonical domain terms. **Update requirement:** use its vocabulary in code, docs, and summaries, and add or update entries whenever a project-specific concept, tool, or name is introduced, renamed, or retired.",
    "issues": "- [docs/ISSUES.md](docs/ISSUES.md) — the ongoing issue tracker. **Update requirement:** add every issue, bug or defect flagged during an LLM session here — even if it is only mentioned in passing in the summary — and delete the entry once the fix is completed and verified.",
    "notes": "- [docs/NOTES.md](docs/NOTES.md) — gotchas, watch-outs and oddities. **Update requirement:** add anything a future session needs to know that is not an open issue here, and update or delete notes when the behavior or component they describe changes.",
    "runbook": "- [docs/RUNBOOK.md](docs/RUNBOOK.md) — numbered operator procedures. **Update requirement:** review it each session and update any procedures affected by the work.",
    "tech-debt": "- [docs/TECH_DEBT.md](docs/TECH_DEBT.md) — the verified technical debt ledger across code, security, architecture, dependency, test, performance, data, documentation, infrastructure, and process. **Update requirement:** record only directly observed, actionable debt that meets the embedded thresholds and evidence rules, and delete the entry only after its remediation is verified by the relevant re-scan or tests.",
    "tools": "- [docs/TOOLS.md](docs/TOOLS.md) — the inventory of development scripts in [tools/](tools/). **Update requirement:** check it before writing any new tool, and update it whenever a tool is created or modified.",
}
AGENTS_SKELETON_HEAD = r"""# {name}

## Project Overview

<Brief description of the project, its purpose, and how to run it.>

"""
AGENTS_SKELETON_TAIL = r"""## Conventions

<Code style guidelines, common workflows, and project-specific conventions.>
"""

DOCS_DIR = Path("docs")
AGENTS_FILE = Path("AGENTS.md")

DOCS = [
    ("arch", "ARCH.md", HEADER_ARCH),
    ("decisions", "DECISIONS.md", HEADER_DECISIONS),
    ("glossary", "GLOSSARY.md", HEADER_GLOSSARY),
    ("issues", "ISSUES.md", HEADER_ISSUES),
    ("notes", "NOTES.md", HEADER_NOTES),
    ("runbook", "RUNBOOK.md", HEADER_RUNBOOK),
    ("tech-debt", "TECH_DEBT.md", HEADER_TECH_DEBT),
    ("tools", "TOOLS.md", HEADER_TOOLS),
]


def build_parser():
    parser = argparse.ArgumentParser(
        prog="create_docs.py",
        description=(
            "Create or refresh the standard project docs in docs/ with their canonical "
            "headers, and register them in AGENTS.md. Use --<name> with no value to "
            "create a new doc; pass N (the last line of the old header, its --- "
            "separator) to replace the first N lines of an existing doc. --agents "
            "replaces the agent instruction file's lines BEGIN:END with the Project Docs "
            "section while preserving entries for unflagged docs; -1 creates a skeleton file. "
            "--agents-file PATH targets another file instead of AGENTS.md. "
            "--register-only with --agents registers existing docs without touching them; "
            "--dry-run previews planned actions and replacement boundaries without writing."
        ),
    )
    parser.add_argument(
        "--list", action="store_true", help="list existing standard docs in docs/"
    )
    parser.add_argument(
        "--register-only",
        action="store_true",
        help="register existing standard docs in the agent instruction file without "
        "creating or refreshing docs; optionally restrict the set with doc flags "
        "(requires --agents)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="validate arguments and print planned create/update actions plus replacement "
        "boundary lines without writing any files",
    )
    parser.add_argument(
        "--agents",
        metavar="BEGIN:END",
        default=_ABSENT,
        help="replace the agent instruction file's lines BEGIN:END with the Project Docs "
        "section (BEGIN:BEGIN-1 inserts without replacing), or -1 to create a skeleton file",
    )
    parser.add_argument(
        "--agents-file",
        metavar="PATH",
        default=None,
        type=Path,
        help="agent instruction file to update instead of AGENTS.md (requires --agents)",
    )
    for flag, filename, _header in DOCS:
        parser.add_argument(
            "--" + flag,
            nargs="?",
            const=None,
            default=_ABSENT,
            type=int,
            metavar="N",
            dest=flag.replace("-", "_"),
            help="create or refresh "
            + filename
            + " (N = last line of the old header, its --- separator)",
        )
    return parser


def _encode(text, eol):
    if eol != "\n":
        text = text.replace("\n", eol)
    return text.encode("utf-8")


def _preview_line(line, limit=100):
    text = line.strip()
    if not text:
        return "<blank line>"
    if len(text) > limit:
        return text[: limit - 3] + "..."
    return text


def _compose(header, rest, eol):
    if rest is None:
        text = header
    else:
        if header.endswith("\n\n"):
            while rest and not rest[0].strip():
                rest = rest[1:]
        text = header if not rest else header + "\n".join(rest) + "\n"
    return _encode(text, eol)


def _looks_like_header(prefix_lines):
    stripped = [line.strip() for line in prefix_lines if line.strip()]
    return (
        bool(stripped)
        and stripped[0].startswith("# ")
        and any(line == "---" for line in stripped)
        and any("<!--" in line for line in stripped)
    )


def _heading(line):
    stripped = line.strip()
    if not stripped.startswith("#"):
        return None, None
    level = len(stripped) - len(stripped.lstrip("#"))
    if level > 6 or (len(stripped) > level and not stripped[level].isspace()):
        return None, None
    return level, stripped[level:].strip()


def _find_subsection(lines, title):
    start = None
    for index, line in enumerate(lines):
        level, text = _heading(line)
        if level is None:
            continue
        if start is None:
            if level == 3 and text.casefold() == title.casefold():
                start = index
            continue
        if level <= 3:
            return start, index
    if start is not None:
        return start, len(lines)
    return None


def _doc_flags_in_lines(lines):
    flags = set()
    for line in lines or ():
        for flag, filename, _header in DOCS:
            if f"docs/{filename}" in line:
                flags.add(flag)
    return flags


def _agents_block_lines(flagset, preserved=None, extra=(), manual=None):
    preserved = preserved or {}
    manual_flags = _doc_flags_in_lines(manual)
    entries = []
    for flag, _filename, _header in DOCS:
        if flag in flagset:
            if flag not in manual_flags:
                entries.append(AGENTS_ENTRIES[flag])
        elif flag in preserved:
            entries.append(preserved[flag])
    entries.extend(extra)
    lines = [
        AGENTS_HEADING,
        "",
        AGENTS_INTRO,
        "",
        AGENTS_AUTO_HEADING,
        "",
        AGENTS_AUTO_SUBTEXT,
        "",
    ]
    if entries:
        lines.extend(entries)
        lines.append("")
    lines.extend([AGENTS_MANUAL_HEADING, ""])
    if manual is None:
        lines.extend([AGENTS_MANUAL_SUBTEXT, "", AGENTS_MANUAL_DEFAULT])
    elif manual:
        lines.extend(manual)
    else:
        lines.pop()
    return lines


def _extract_agent_entries(section_lines):
    auto_range = _find_subsection(section_lines, "Auto Update")
    manual_range = _find_subsection(section_lines, "Manual Update")
    if auto_range is not None:
        source = section_lines[auto_range[0] + 1 : auto_range[1]]
    else:
        excluded = set()
        if manual_range is not None:
            excluded = set(range(manual_range[0], manual_range[1]))
        source = [
            line for index, line in enumerate(section_lines) if index not in excluded
        ]
    preserved = {}
    extra = []
    for line in source:
        if not line.lstrip().startswith("- "):
            continue
        for flag, filename, _header in DOCS:
            if f"docs/{filename}" in line:
                preserved.setdefault(flag, line)
                break
        else:
            extra.append(line)
    manual = None
    if manual_range is not None:
        manual = list(section_lines[manual_range[0] + 1 : manual_range[1]])
        while manual and not manual[0].strip():
            manual.pop(0)
        while manual and not manual[-1].strip():
            manual.pop()
    return preserved, extra, manual


def _plan_agents(value, flagset, agents_file=AGENTS_FILE):
    target = agents_file.as_posix()
    if value == "-1":
        if agents_file.exists():
            print(
                f"error: {target} already exists; pass --agents BEGIN:END to update it",
                file=sys.stderr,
            )
            return None, 1
        if not flagset:
            print(
                "note: no document flags given; the Project Docs section will list no entries",
                file=sys.stderr,
            )
        block = _agents_block_lines(flagset)
        head = AGENTS_SKELETON_HEAD.format(name=agents_file.name)
        text = head + "\n".join(block) + "\n\n" + AGENTS_SKELETON_TAIL
        return (agents_file, _encode(text, "\n"), f"created {target}", []), 0
    begin_s, sep, end_s = value.partition(":")
    if not sep or not begin_s.isdigit() or not end_s.isdigit():
        print(f"error: --agents expects BEGIN:END or -1, got: {value}", file=sys.stderr)
        return None, 1
    begin, end = int(begin_s), int(end_s)
    if not agents_file.exists():
        print(
            f"error: {target} not found; pass --agents -1 to create it", file=sys.stderr
        )
        return None, 1
    try:
        raw = agents_file.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        print(f"error: {target} is not valid UTF-8", file=sys.stderr)
        return None, 1
    eol = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.splitlines()
    if begin < 1 or begin > len(lines) + 1 or end < begin - 1 or end > len(lines):
        print(
            f"error: --agents {value} is out of range: {target} has {len(lines)} lines",
            file=sys.stderr,
        )
        return None, 1
    existing_section = lines[begin - 1 : end] if end >= begin else []
    preserved, extra, manual = _extract_agent_entries(existing_section)
    manual_flags = _doc_flags_in_lines(manual)
    skipped_manual = [
        filename
        for flag, filename, _header in DOCS
        if flag in flagset and flag in manual_flags
    ]
    if skipped_manual:
        names = ", ".join(f"docs/{filename}" for filename in skipped_manual)
        print(
            f"note: {names} already listed under Manual Update; kept there and not added "
            "to Auto Update",
            file=sys.stderr,
        )
    if not flagset and not preserved and not extra:
        print(
            "note: no document flags given; the Project Docs section will list no entries",
            file=sys.stderr,
        )
    block = _agents_block_lines(flagset, preserved, extra, manual)
    out = lines[: begin - 1]
    if out and out[-1] != "":
        out.append("")
    out += block
    after = lines[end:]
    if after and after[0] != "":
        out.append("")
    out += after
    if end >= begin:
        details = [
            f"boundary line {begin} (first replaced): {_preview_line(lines[begin - 1])}",
            f"boundary line {end} (last replaced): {_preview_line(lines[end - 1])}",
        ]
        message = f"updated {target} (replaced lines {begin}:{end})"
    else:
        prev_text = (
            _preview_line(lines[begin - 2]) if begin > 1 else "<start of file>"
        )
        next_text = (
            _preview_line(lines[begin - 1])
            if begin - 1 < len(lines)
            else "<end of file>"
        )
        details = [
            f"insert point line {begin}: between line {begin - 1} ({prev_text}) and "
            f"line {begin} ({next_text})"
        ]
        message = f"updated {target} (inserted before line {begin})"
    return (agents_file, _encode("\n".join(out) + "\n", eol), message, details), 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    agents_file_arg = args.agents_file
    agents_file = agents_file_arg if agents_file_arg is not None else AGENTS_FILE
    doc_args = [
        (flag, filename, header, getattr(args, flag.replace("-", "_")))
        for flag, filename, header in DOCS
    ]
    selected = [d for d in doc_args if d[3] is not _ABSENT]
    agents_value = args.agents

    if args.list:
        if (
            selected
            or agents_value is not _ABSENT
            or agents_file_arg is not None
            or args.register_only
            or args.dry_run
        ):
            parser.error(
                "--list cannot be combined with document flags, --agents, --agents-file, "
                "--register-only, or --dry-run"
            )
        errors = 0
        for _flag, filename, _header, _n in doc_args:
            path = DOCS_DIR / filename
            if path.is_file():
                try:
                    count = len(path.read_bytes().decode("utf-8").splitlines())
                except UnicodeDecodeError:
                    print(
                        f"error: {path.as_posix()} is not valid UTF-8",
                        file=sys.stderr,
                    )
                    errors += 1
                    continue
                print(f"{path.as_posix()} ({count} lines)")
        return 1 if errors else 0

    if agents_file_arg is not None and agents_value is _ABSENT:
        parser.error("--agents-file requires --agents")

    if args.register_only and agents_value is _ABSENT:
        parser.error("--register-only requires --agents")

    if not selected and agents_value is _ABSENT:
        parser.error(
            "no document selected: use --list, --agents, or one of --arch ... --tools"
        )

    plan = []
    errors = 0
    if args.register_only:
        if any(n is not None for _flag, _filename, _header, n in selected):
            parser.error(
                "--register-only does not create or refresh docs; omit line arguments"
            )
        if selected:
            register_flags = set()
            for flag, filename, _header, _n in selected:
                path = DOCS_DIR / filename
                if path.is_file():
                    register_flags.add(flag)
                else:
                    print(
                        f"error: {path.as_posix()} does not exist; only existing docs "
                        "can be registered with --register-only",
                        file=sys.stderr,
                    )
                    errors += 1
        else:
            register_flags = {
                flag
                for flag, filename, _header in DOCS
                if (DOCS_DIR / filename).is_file()
            }
            if not register_flags:
                print(
                    f"error: no existing standard docs in {DOCS_DIR.as_posix()} to register",
                    file=sys.stderr,
                )
                errors += 1
    else:
        register_flags = {flag for flag, _filename, _header, _n in selected}
        for flag, filename, header, n in selected:
            path = DOCS_DIR / filename
            if not path.is_file():
                if n is not None:
                    print(
                        f"note: {path.as_posix()} does not exist; ignoring line argument {n}",
                        file=sys.stderr,
                    )
                data = _compose(header + SCAFFOLDS[flag], None, "\n")
                plan.append((path, data, f"created {path.as_posix()}", []))
                continue
            if n is None:
                print(
                    f"error: {path.as_posix()} already exists; pass the line where its header "
                    f"ends, e.g. --{flag} 20 (the first 20 lines are replaced)",
                    file=sys.stderr,
                )
                errors += 1
                continue
            try:
                raw = path.read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                print(
                    f"error: {path.as_posix()} is not valid UTF-8",
                    file=sys.stderr,
                )
                errors += 1
                continue
            eol = "\r\n" if "\r\n" in raw else "\n"
            lines = raw.splitlines()
            if n < 1 or n > len(lines):
                print(
                    f"error: --{flag} {n} is out of range: "
                    f"{path.as_posix()} has {len(lines)} lines",
                    file=sys.stderr,
                )
                errors += 1
                continue
            if not _looks_like_header(lines[:n]):
                print(
                    f"warning: {path.as_posix()} lines 1..{n} do not look like a generated "
                    "header (H1, maintenance guide comment, --- separator); double-check N",
                    file=sys.stderr,
                )
            data = _compose(header, lines[n:], eol)
            details = [
                f"boundary line {n} (last replaced): {_preview_line(lines[n - 1])}",
            ]
            if n < len(lines):
                details.append(
                    f"boundary line {n + 1} (first preserved): {_preview_line(lines[n])}"
                )
            else:
                details.append(f"boundary line {n + 1}: <end of file>")
            plan.append(
                (
                    path,
                    data,
                    f"updated {path.as_posix()} (replaced {n} lines)",
                    details,
                )
            )

    if agents_value is not _ABSENT:
        agents_plan, agents_errors = _plan_agents(
            agents_value, register_flags, agents_file
        )
        errors += agents_errors
        if agents_plan is not None:
            plan.append(agents_plan)

    if errors:
        return 1

    if args.dry_run:
        for _path, _data, message, details in plan:
            if message.startswith("created "):
                preview = "would create " + message[len("created ") :]
            elif message.startswith("updated "):
                preview = "would update " + message[len("updated ") :]
            else:
                preview = message
            print(f"dry-run: {preview}")
            for detail in details:
                print(f"  {detail}")
        return 0

    for path, data, message, _details in plan:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
