# Report format

Save the complete report as `<date>-audit-codebase.md`, where `<date>` is the current local date in `YYYY-MM-DD` form. Use the destination rules in `SKILL.md`.

Use plain English and short, direct sentences. Explain technical terms that a reader new to the repository needs. Keep findings numbered continuously across severity groups so they can be referenced unambiguously. Skip empty severity groups. Include at most 20 main findings, consolidate repeated root causes, and state how many lower-value findings were omitted.

## Required structure

```markdown
# Codebase audit - YYYY-MM-DD

## Executive summary

**What this repo does:** <Two or three sentences describing observed purpose and main flows.>

**Scope:** <Repository or named scope, slice count, and important exclusions.>

**Assumed load:** <Users, processes, data sizes, latency or throughput assumptions, with evidence or an explicit assumption.>

**Skills loaded:** <Successfully loaded skills and relevant stack guidance.>

**Skill gaps:** <Searches with no applicable skill, unavailable `solid` skill if applicable, and first-principles fallback used.>

**Overall health:** <Healthy, or a concise verdict naming the first risk to address.>

**Highest-severity risks:** <Finding IDs and one-line consequences, or "None found".>

**Systemic themes:** <Repeated root causes across modules, or "No dominant systemic theme".>

**Lean opportunities:** <Observed deletion, reuse, or dependency reductions. Include line or dependency counts only if actually counted. Omit when none exist.>

## Critical

### 1. <Finding title>

- **Category:** Bug | Architecture | Performance | Duplication | AI Smell | Better Alternative
- **Status:** Confirmed bug | Confirmed bottleneck | Potential improvement | Design trade-off
- **Location:** `<exact/path>`: `<symbol>`; add only directly observed line ranges.
- **Issue and evidence:** <Concrete trigger, observed behavior, why it fails or degrades, and the specific code evidence read.>
- **Impact if skipped:** <User, data, security, load, or maintenance consequence.>
- **Recommended fix:** <Smallest concrete fix or design direction, including important trade-offs.>
- **Verification:** <Specific test input and expected outcome, static check, sanitizer, linter, profile, or benchmark. Mark it as proposed unless actually and permissibly run.>

## High

<Repeat the finding structure with continuous numbering.>

## Medium

<Repeat the finding structure with continuous numbering.>

## Low

<Repeat the finding structure with continuous numbering.>

## Prioritized action plan

### Immediate bug fixes and quick wins

<Ordered finding IDs and actions. Include low-risk deletions and focused fixes.>

### Structural refactors

<Ordered finding IDs and design directions. Explain sequencing and dependencies between changes.>

### Verification steps

<Ordered tests and checks mapped to finding IDs. Name the target behavior or metric and expected result. Do not imply execution unless it occurred with permission.>

## Coverage and limitations

**Reviewed:** <Slices, source areas, entrypoints, configuration, schemas, scripts, and test suites read.>

**Cross-slice checks:** <Integration flows and shared contracts reviewed, or "Not applicable".>

**Not checked:** <Unread files or flows, excluded generated or third-party code, unavailable tools, and unexecuted tests or analysis.>

**Omitted findings:** <Count and general severity of lower-value items omitted from the main report, or "None".>

## Suggested tracker routing

**Issue tracker:** <Detected tracker and finding IDs suitable for actionable issues, or "None detected".>

**Tech-debt tracker:** <Detected tracker and architectural finding IDs suitable for tech-debt entries, or "None detected or no architectural findings".>
```

## Finding quality rules

- Give every finding a concrete case. State the input, call sequence, change, or workload and its result.
- Anchor every claim in exact paths, symbols, and behavior actually read. Never invent line numbers, runtime results, or test outcomes.
- Distinguish defects and measured bottlenecks from potential improvements and valid design trade-offs.
- State why skipping the item matters. Remove candidates whose only consequence is a style preference.
- Recommend the smallest effective change. Prefer deletion, reuse, standard capabilities, and locality over new layers or frameworks.
- For architecture recommendations, describe the affected module, interface, seam, adapters, leverage, and locality where those terms add precision. Do not add an interface for its own sake.
- For duplication, name the proposed owner of the shared rule and explain why the duplicated code represents the same invariant.
- For performance, state the assumed workload. Call a bottleneck confirmed only when measurements support it.
- For missing tests, describe the exact test that would fail when the risky behavior breaks.

## Empty-result case

When no actionable findings survive qualification, use the required filename and include:

```markdown
# Codebase audit - YYYY-MM-DD

## Executive summary

**What this repo does:** <Two or three sentences.>

**Assumed load:** <Load and basis.>

**Skills loaded:** <Loaded skills and any fallback.>

Healthy. Nothing to fix.

## Coverage and limitations

<What was checked and anything not checked. Do not imply runtime verification that was not performed.>
```

## Post-report tracker prompt

After presenting the report, ask a single concise question when applicable trackers exist. Name each destination and the finding IDs proposed for it. Offer all, selected, or no findings. Do not update `docs/ISSUES.md`, GitHub Issues, `docs/TECH_DEBT.md`, or any other tracker until the user explicitly approves. When approved, preserve the tracker's format and check for duplicates first.
