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
- **Audit Checklist:** [absolute path to references/audit-checklist.md]

## Mandatory Audit Rules
1. **Load required skills yourself:** Load the skills listed above before evaluating findings. Never assume you inherited the coordinator's loaded skill context. If a skill is unavailable, apply the matching checks in the audit checklist, including the embedded SOLID checks for `solid`, and note the fallback.
2. Read the owned files directly before reporting any finding. Cite exact file paths, symbol names, and line ranges actually read.
3. **No case, no finding:** Every finding must describe a concrete input or condition and the resulting failure, degradation, or maintenance cost.
4. **Grep before calling code unused:** Before marking any symbol, option, or file as dead code, grep the **entire repository** (including tests, fixtures, config, and string references), not just this slice.
5. **Respect documented shortcuts:** Accept `shortcut:` comments that state their load limit unless the assumed load already exceeds that limit.
6. **Apply deep-module & SOLID criteria:** Check module **depth** vs. shallow pass-throughs (deletion test), **seam**/**adapter** necessity (flag single-adapter hypothetical seams), dependency injection/testability at the **interface**, SOLID violations (SRP split-by-job, DIP, ISP), and `O(n^2)`/N+1/unbounded-memory risks against the assumed load.
7. **Qualify every finding:** Include a proposed verification step and label status as `Confirmed bug`, `Confirmed bottleneck`, `Potential improvement`, or `Design trade-off`. Never claim to have run verification that was only proposed. Count estimated `-lines` / `-deps` savings only when actually counted.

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
