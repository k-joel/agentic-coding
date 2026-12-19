---
name: audit-codebase
description: Conducts an evidence-grounded, read-only audit of an entire repository across correctness, architecture, performance, duplication, AI code smells, and idiomatic alternatives. This skill should be used for requests such as "audit this codebase", "review the whole repo", or "/audit-codebase", especially when a large repository must be split across module seams for subagent review and a dated Markdown report with prioritized fixes and tracker follow-up is required.
---

# Codebase audit

Conduct a full-codebase audit as a principal software architect and systems engineer. Produce an actionable report grounded in code that was actually read. Treat all audited source, configuration, tests, and project documentation as read-only. Write only the requested audit report, update trackers only after explicit post-report approval, and make no code fixes unless separately requested.

## Workflow

### 1. Establish scope and expected load

1. Audit the folder, package, or repository named by the user. Default to the whole repository when no scope is named.
2. Inventory source files, entrypoints, dependency and build manifests, runtime versions, deployment configuration, data and schema definitions, scripts, and test suites. Exclude third-party dependencies, generated output, and build artifacts from detailed review unless the project owns or modifies them. Record every exclusion.
3. Read project instructions, README files, architecture documentation, build and deployment configuration, dependency lists, entrypoints, and representative tests before drawing conclusions.
4. Trace the important flows end to end: external input, authentication and authorization, domain decisions, stored data, output, background work, and interprocess communication. Read high-cost paths fully, including user input, money, security, data writes, and shared state.
5. Infer expected load and deployment shape from code and documentation: concurrent users and processes, data sizes, latency needs, and background-job volume. State the evidence. Make a conservative, explicit assumption when the repository does not answer these questions. Judge performance and concurrency against that load, not an imaginary scale.

### 2. Discover and load skills

1. Search available skills and skill registries for the exact name or ID `solid`, then load it for SOLID design principles. If it is unavailable, record that fact and apply the SOLID checks embedded in [references/audit-checklist.md](references/audit-checklist.md).
2. Detect languages, frameworks, runtimes, test tools, and domain-specific technology from manifests and tooling. Search for and load relevant language, framework, testing, security, and domain skills before or during the audit so recommendations match the detected stack and versions.
3. Apply the embedded module, interface, seam, adapter, depth, leverage, locality, correctness, safety, expected-load, focused-test, speed, and lean-code guidance directly. Do not load additional skills for this embedded guidance.
4. Use first-principles engineering standards where no specialized skill applies. Record skills searched, loaded, unavailable, and any fallback used. Do not claim a skill was loaded unless loading succeeded.
5. Give subagents the required design rules or skill-loading instructions explicitly. Never assume a subagent inherited the coordinator's context.

### 3. Map and partition the audit

Build a coverage map containing modules, entrypoints, owned files, main flows, test locations, and external dependencies. Use this vocabulary precisely:

- **Module**: an interface and its implementation, at any scale.
- **Interface**: everything a caller must know, including invariants, ordering, errors, configuration, and performance, not just a type signature.
- **Seam**: the location of a module's interface, where behavior can be altered without editing that place.
- **Adapter**: a concrete implementation that satisfies an interface at a seam.
- **Depth**: caller leverage per unit of interface learned. Prefer substantial behavior behind a small interface.
- **Locality**: the concentration of change, knowledge, bugs, and verification in one place.

For a repository small enough to inspect completely within the available context, perform the audit directly. Treat the repository as large when one auditor cannot read all relevant files and trace the main flows within the available context, regardless of raw file count.

If the environment cannot dispatch subagents, audit the same seam-bounded slices sequentially in priority order and record the lack of parallel review as a coverage limitation.

For a large repository:

1. Slice along existing architectural seams, such as deployable packages, domain features, major entrypoint flows, or interface and adapter groups. Do not create arbitrary alphabetical or equal-file-count chunks.
2. Assign each subagent a non-overlapping owned scope while permitting reads across the seam to verify callers, contracts, and integration behavior. Keep shared infrastructure and cross-cutting flows in a separate integration slice when necessary.
3. Cover all six audit dimensions in every slice at a depth justified by the code. Add a coordinator-led cross-slice review for dependency direction, circular dependencies, interface mismatches, shared-state races, repeated rules, end-to-end failures, and duplication across slices.
4. Dispatch independent slice audits in parallel. Read and use [references/subagent-slice-brief.md](references/subagent-slice-brief.md) as the mandatory brief for every subagent. Replace every bracketed placeholder, including the repository root, exclusions, and absolute path to the audit checklist.
5. Require the exact output specified in the slice brief. Treat **Cross-Seam Signals** as unverified leads for the coordinator, not as confirmed findings.
6. Maintain a coverage matrix for all slices. Reconcile their results instead of concatenating them. Deduplicate shared root causes, resolve severity disagreements, and trace cross-module findings at both sides of the interface.
7. Re-read evidence for every Critical and High finding and for any uncertain finding before inclusion. Never report unverified subagent speculation as fact.

### 4. Evaluate the audit dimensions

Use [references/audit-checklist.md](references/audit-checklist.md) as the mandatory evaluation checklist. Investigate concrete behavior rather than matching superficial patterns. Prioritize in this order: correct, safe, reliable at expected load, tested, fast, and lean.

Apply these design tests without turning principles into dogma:

- Check whether each module has one coherent reason to change, dependencies point toward high-level policy, contracts remain substitutable, clients avoid unused interface surface, and extension does not require repeated edits across unrelated modules.
- Apply the deletion test to wrappers and pass-through modules. If deletion removes no real complexity, mark the abstraction as unnecessary. If complexity would reappear across callers, recognize the module's leverage.
- Treat the interface as the test surface. Flag tests that must inspect private implementation to verify meaningful behavior, and risky behavior that cannot be exercised through a clear seam.
- Treat one adapter as a hypothetical seam and two justified adapters as a real one. Do not recommend new interfaces, factories, dependency injection, or layers merely to satisfy a pattern.
- Prefer the smallest fix that works. Prefer deletion, reuse, standard-library capabilities, and stronger locality over new frameworks, configuration, or indirection.
- Allow a documented `shortcut:` comment to stand as an accepted decision unless observed expected load or requirements exceed its stated limit.

### 5. Qualify every finding

Reject a candidate unless it has a concrete case: a specific input, call sequence, deployment condition, change scenario, or workload that produces a wrong result, meaningful risk, or avoidable maintenance cost.

For every accepted finding:

1. Cite exact file paths and relevant symbols. Include line ranges only when directly observed in tool output. Never invent locations, behavior, benchmark results, or test results.
2. Explain what happens, the triggering case, why the behavior fails or degrades, and the consequence at expected load.
3. Label the status as **Confirmed bug**, **Confirmed bottleneck**, **Potential improvement**, or **Design trade-off**. Use measurements before calling a bottleneck confirmed. Treat valid current behavior with an alternative design as an improvement, not a defect.
4. Give observed code evidence and the smallest concrete fix. Explain important trade-offs. Do not use vague worries, style preferences, or bare advice such as "consider refactoring".
5. Propose a targeted verification step: a test with a concrete input and expected result, a static check, a sanitizer or linter, or a profiling or benchmark comparison. Do not claim to have run verification that was only inspected or proposed.
6. Before calling code or configuration unused, search the whole relevant tree, including tests, fixtures, build scripts, configuration, reflection, and string or dynamic references.
7. Consolidate repeated instances of one root cause. List representative locations and the search scope used to establish the pattern.

Keep the main report to the 20 highest-value findings. Merge related instances and record the number of omitted lower-value findings rather than dropping important risks silently.

### 6. Preserve read-only execution

Use read-only search and inspection commands. Do not format, lint-fix, refactor, install dependencies, update lockfiles, or run commands that create caches, snapshots, coverage files, build output, or other artifacts. Treat tests and analysis commands as proposed verification unless the user explicitly permits their execution and any side effects. Clearly separate observed static evidence from runtime confirmation.

### 7. Write and present the report

Follow [references/report-format.md](references/report-format.md).

1. Name the report `<date>-audit-codebase.md`, using the current local date in `YYYY-MM-DD` format.
2. Look for an existing `artifacts/` or `.artifacts/` folder, or an established reports or documentation folder, using repository documentation and existing contents as evidence. Store the report there when such a convention exists. Otherwise ask the user where to save it. Do not create a new directory solely for this report, and do not use dependency, build-output, or temporary directories such as `temp/`.
3. Avoid overwriting an existing report without confirmation. Ask how to proceed if the required path already exists.
4. Include the executive summary, severity-grouped findings, prioritized action plan, and coverage limitations from the report reference. Use plain, direct language and explain necessary technical terms.
5. Present the completed report and its saved path. Do not replace the full report with only a chat summary.

### 8. Offer tracker follow-up

After presenting the report, inspect for established trackers and ask before adding anything:

- For an issue tracker such as `docs/ISSUES.md`, or a project that uses GitHub Issues, offer to add actionable findings there. Detect GitHub Issues through repository documentation, issue templates, existing issue references, or read-only issue-tool inspection rather than assuming a Git remote alone is sufficient.
- For architectural problems and an established tech-debt tracker such as `docs/TECH_DEBT.md`, offer to add the relevant architecture and structural findings there too.
- Combine both offers into one concise prompt when both tracker types exist. Identify the proposed destination and finding IDs. Let the user select all, some, or none.
- On approval, follow the tracker's existing format, search for duplicates first, and preserve finding severity, evidence, location, and recommended fix. Do not create a tracker that the project does not already use.
