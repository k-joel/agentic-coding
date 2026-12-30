# Subagent Slice Brief Template

Use this brief when dispatching parallel read-only subagents across architectural seams in a large codebase. Replace every bracketed placeholder before invoking each subagent.

```markdown
You are auditing ONE seam-bounded slice of a larger repository in **strict read-only mode**. Do NOT edit, create, or delete any files.

## Slice Assignment
- **Slice Name:** [e.g., Billing & Ledger Module / Auth & Session Boundary]
- **Owned Paths:** [exact directories / files in this slice]
- **Repository Root:** [absolute path to the repository root]
- **Exclusions:** [generated output, third-party dependencies, build artifacts, and any other paths excluded from review]
- **Seam & Interfaces:** [how callers enter this slice and what dependencies/adapters sit behind it]
- **Repository Context:** [2-3 sentences on what the repo does]
- **Assumed Load:** [e.g., single-user CLI | multi-worker web API handling concurrent requests]
- **Required Skills & Standards:** [list `solid` plus any stack-specific skills or conventions identified during scope and skill discovery]
- **Audit Checklist:** [absolute path to the audit checklist file]

## Shared Vocabulary

This is a self-contained mirror of the vocabulary in `SKILL.md` §3; update both copies together.

- **Module:** an interface and its implementation, at any scale.
- **Interface:** everything a caller must know, including invariants, ordering, errors, configuration, and performance, not just a type signature.
- **Seam:** the location of a module's interface, where behavior can be altered without editing that place.
- **Adapter:** a concrete implementation that satisfies an interface at a seam.
- **Depth:** caller leverage per unit of interface learned. Prefer substantial behavior behind a small interface.
- **Locality:** the concentration of change, knowledge, bugs, and verification in one place.

## Mandatory Audit Rules
1. **Load required skills yourself:** Load the skills listed above from those available in your current harness before evaluating findings. Never assume you inherited the coordinator's loaded skill context, and never fetch or install skills from remote registries or the network. If a skill is unavailable, apply the matching checks in the audit checklist, including the embedded SOLID checks for `solid`, and note the fallback.
2. **Read owned files and apply the checklist:** Read every owned file directly before reporting any finding, then apply all relevant checks and design tests in the audit checklist, including all five SOLID checks, deep-module and seam criteria, expected-load limits, and accepted `shortcut:` limits. Before marking any symbol, option, or file as dead code, search the **entire repository** (including tests, fixtures, config, and string references), not just this slice. Cite only paths, symbols, and line ranges actually read.
3. **Qualify every finding:** Use only the output fields below. Every finding must describe a concrete input or condition and the resulting failure, degradation, or maintenance cost. Label status accurately, include a proposed verification step, and never claim to have run verification that was only proposed. Count estimated `-lines` / `-deps` savings only when actually counted.

## Output Format
Return ONLY:
1. **Files Read & Not Checked:** Exact paths inspected and anything skipped or truncated.
2. **Slice Findings:** For each finding, provide:
   - **Severity:** `Critical` | `High` | `Medium` | `Low`
   - **Status:** `Confirmed bug` | `Confirmed bottleneck` | `Potential improvement` | `Design trade-off`
   - **Category:** `Bug` | `Architecture` | `Performance` | `Duplication` | `AI Smell` | `Better Alternative`
   - **Title:** Short plain-English title
   - **Location:** Exact file path(s), line range, and symbol(s)
   - **Concrete Case & Evidence:** Triggering input/scenario + observed code behavior
   - **Impact if Skipped:** Plain-English consequence
   - **Recommended Fix:** Smallest effective fix, refactor, or deletion (include estimated `-lines` / `-deps` only if actually counted)
   - **Verification:** Proposed test input and expected outcome, static check, sanitizer, linter, profile, or benchmark; mark as proposed unless actually and permissibly run
3. **Cross-Seam Signals:** Suspicious caller assumptions, duplicated rules, or leaking types/dependencies crossing into other slices for the parent coordinator to verify.
```
