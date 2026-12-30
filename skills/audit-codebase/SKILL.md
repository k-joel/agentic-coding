---
name: audit-codebase
description: Audit a repository, package, or folder in read-only mode to find concrete bugs, security and reliability risks, performance bottlenecks, architectural problems, duplicated code, AI code smells, and better idiomatic alternatives. Use this skill whenever the user asks to audit or review a codebase, package, or project, requests a whole-repo health check, or wants prioritized, evidence-backed findings in a written report, from small projects audited directly to large repositories partitioned across reviewers. Prefer it for natural requests such as "find problems across this repo" or "review the whole codebase" even when the user does not say "audit".
---

# Codebase audit

Conduct a full-codebase audit as a principal software architect and systems engineer. Produce an actionable report grounded in code that was actually read. Treat all audited source, configuration, tests, and project documentation as read-only. Write only the requested audit report, update trackers only after explicit post-report approval, and make no code fixes unless separately requested.

## Variables

- `<output-folder>` = Where the audit report is saved. Use an existing `artifacts/` or `.artifacts/` folder, or an established reports or documentation folder, using repository documentation and existing contents as evidence; otherwise ask with `<question>`. Do not create a new directory solely for the report, and do not use dependency, build-output, or temporary directories such as `temp/`.
- `<output-file>` = The report filename, `<YYYY-MM-DD>-audit-codebase.md`, where `<YYYY-MM-DD>` is the current local date.
- `<question>` = Ask the user a question with the built-in question tool. If no interactive question tool exists, present the same question as formatted Markdown; if the tool caps questions per call, split the call across consecutive calls.

## Workflow

### 1. Establish scope and expected load

1. Audit the folder, package, or repository named by the user. Default to the whole repository when no scope is named.
2. Inventory source files, entrypoints, dependency and build manifests, runtime versions, deployment configuration, data and schema definitions, scripts, and test suites. Exclude third-party dependencies, generated output, and build artifacts from detailed review unless the project owns or modifies them. Record every exclusion.
3. Read project instructions, README files, architecture documentation, build and deployment configuration, dependency lists, entrypoints, and representative tests before drawing conclusions.
4. Trace the important flows end to end: external input, authentication and authorization, domain decisions, stored data, output, background work, and interprocess communication. Read high-cost paths fully, including user input, money, security, data writes, and shared state.
5. Infer expected load and deployment shape from code and documentation: concurrent users and processes, data sizes, latency needs, and background-job volume. State the evidence. Make a conservative, explicit assumption when the repository does not answer these questions. Judge performance and concurrency against that load, not an imaginary scale.

### 2. Discover and load skills

1. Search the skills available in the current harness for the exact name or ID `solid`, then load it for SOLID design principles. Never fetch or install skills from remote registries or the network. If `solid` is unavailable, apply the SOLID checks embedded in [references/audit-checklist.md](references/audit-checklist.md).
2. Detect languages, frameworks, runtimes, test tools, and domain-specific technology from manifests and tooling. Find relevant language, framework, testing, security, and domain skills among those available in the current harness, and load them before or during the audit so recommendations match the detected stack and versions.
3. Apply the audit criteria in [references/audit-checklist.md](references/audit-checklist.md) directly; do not search for or load additional skills to supply those criteria.
4. Use first-principles engineering standards where no specialized skill applies. Do not claim a skill was loaded unless loading succeeded; keep skill-discovery and fallback details internal, noting an applied standard only when it materially affects a finding.
5. Give subagents the required design rules or skill-loading instructions explicitly. Never assume a subagent inherited the coordinator's context.

### 3. Map and partition the audit

Build a coverage map containing modules, entrypoints, owned files, main flows, test locations, and external dependencies. Use this vocabulary precisely:

- **Module**: an interface and its implementation, at any scale.
- **Interface**: everything a caller must know, including invariants, ordering, errors, configuration, and performance, not just a type signature.
- **Seam**: the location of a module's interface, where behavior can be altered without editing that place.
- **Adapter**: a concrete implementation that satisfies an interface at a seam.
- **Depth**: caller leverage per unit of interface learned. Prefer substantial behavior behind a small interface.
- **Locality**: the concentration of change, knowledge, bugs, and verification in one place.

This vocabulary is the source of truth for the copy mirrored in [references/subagent-slice-brief.md](references/subagent-slice-brief.md); update both together.

For a repository small enough to inspect completely within the available context, perform the audit directly. Treat the repository as large when one auditor cannot read all relevant files and trace the main flows within the available context, regardless of raw file count.

If the environment cannot dispatch subagents, audit the same seam-bounded slices sequentially in priority order and record the lack of parallel review as a coverage limitation.

For a large repository:

1. Slice along existing architectural seams, such as deployable packages, domain features, major entrypoint flows, or interface and adapter groups. Do not create arbitrary alphabetical or equal-file-count chunks.
2. Assign each subagent a non-overlapping owned scope while permitting reads across the seam to verify callers, contracts, and integration behavior. Keep shared infrastructure and cross-cutting flows in a separate integration slice when necessary.
3. Cover all six audit dimensions in every slice at a depth justified by the code. Add a coordinator-led cross-slice review for dependency direction, circular dependencies, interface mismatches, shared-state races, repeated rules, end-to-end failures, and duplication across slices.
4. Dispatch independent slice audits in parallel. Read and use [references/subagent-slice-brief.md](references/subagent-slice-brief.md) as the mandatory brief for every subagent. Replace every bracketed placeholder, including the repository root, exclusions, and absolute path to the audit checklist file.
5. Require the exact output specified in the slice brief. Treat **Cross-Seam Signals** as unverified leads for the coordinator, not as confirmed findings.
6. Maintain a coverage matrix for all slices. Reconcile their results instead of concatenating them. Deduplicate shared root causes, resolve severity disagreements, and trace cross-module findings at both sides of the interface.
7. Re-read evidence for every Critical and High finding and for any uncertain finding before inclusion. Never report unverified subagent speculation as fact.

### 4. Evaluate the audit dimensions

Use [references/audit-checklist.md](references/audit-checklist.md) as the mandatory evaluation checklist; it owns the detailed criteria, including SOLID, deep-module, seam and adapter, test-surface, and lean-code checks. Investigate concrete behavior rather than matching superficial patterns, and prioritize in this order: correct, safe, reliable at expected load, tested, fast, and lean. Apply the checklist's design tests without turning principles into dogma.

### 5. Qualify every finding

Qualify each candidate before including it and reject anything without a concrete case. Apply the finding quality rules and report limits in [references/report-format.md](references/report-format.md) and the dead-code verification and severity rubric in [references/audit-checklist.md](references/audit-checklist.md).

### 6. Preserve read-only execution

Use read-only search and inspection commands. Do not format, lint-fix, refactor, install dependencies, update lockfiles, or run commands that create caches, snapshots, coverage files, build output, or other artifacts. Treat tests and analysis commands as proposed verification unless the user explicitly permits their execution and any side effects. Clearly separate observed static evidence from runtime confirmation.

### 7. Write and present the report

Follow [references/report-format.md](references/report-format.md) for the required structure and content rules.

1. Resolve `<output-folder>` from repository documentation and existing contents, and save the report there as `<output-file>`.
2. Avoid overwriting an existing report without confirmation. If `<output-folder>/<output-file>` already exists, use `<question>` to ask how to proceed.
3. Present the completed report and its saved path. Do not replace the full report with only a chat summary.

### 8. Offer tracker follow-up

After presenting the report, inspect for established trackers and ask with `<question>` before adding anything. Do not update any tracker until the user explicitly approves:

- For an issue tracker such as `docs/ISSUES.md`, or a project that uses GitHub Issues, offer to add actionable findings there. Detect GitHub Issues through repository documentation, issue templates, existing issue references, or read-only issue-tool inspection rather than assuming a Git remote alone is sufficient.
- For architectural problems and an established tech-debt tracker such as `docs/TECH_DEBT.md`, offer to add the relevant architecture and structural findings there too.
- Combine all offers into one concise prompt via `<question>` when trackers exist. Identify each proposed destination and finding IDs, and let the user select all, some, or none.
- On approval, follow the tracker's existing format, search for duplicates first, and preserve finding severity, evidence, location, and recommended fix. Do not create a tracker that the project does not already use.
