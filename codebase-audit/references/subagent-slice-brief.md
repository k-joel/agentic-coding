# Subagent Slice Brief Template

Use this brief when dispatching parallel read-only subagents across architectural seams in a large codebase. Replace bracketed placeholders before invoking each subagent.

```markdown
You are auditing ONE seam-bounded slice of a larger repository in **strict read-only mode**. Do NOT edit, create, or delete any files.

## Slice Assignment
- **Slice Name:** [e.g., Billing & Ledger Module / Auth & Session Boundary]
- **Owned Paths:** [exact directories / files in this slice]
- **Seam & Interfaces:** [how callers enter this slice and what dependencies/adapters sit behind it]
- **Repository Context:** [2-3 sentences on what the repo does]
- **Assumed Load:** [e.g., single-user CLI | multi-worker web API handling concurrent requests]
- **Loaded Stack Standards:** [list `solid` + any stack-specific skills/conventions detected in Step 0]

## Mandatory Audit Rules
1. Read the owned files directly before reporting any finding. Cite exact file paths, symbol names, and line ranges actually read.
2. **No case, no finding:** Every finding must describe a concrete input or condition and the resulting failure, degradation, or maintenance cost.
3. **Grep before calling code unused:** Before marking any symbol, option, or file as dead code, grep the **entire repository** (including tests, fixtures, config, and string references), not just this slice.
4. **Respect documented shortcuts:** Ignore `shortcut:` comments that state their load limit unless the assumed load already exceeds that limit.
5. **Apply deep-module & SOLID criteria:** Check module **depth** vs. shallow pass-throughs (deletion test), **seam**/**adapter** necessity (flag single-adapter hypothetical seams), dependency injection/testability at the **interface**, SOLID violations (SRP split-by-job, DIP, ISP), and `O(n^2)`/N+1/unbounded-memory risks against the assumed load.

## Output Format
Return ONLY:
1. **Files Read & Not Checked:** Exact paths inspected and anything skipped or truncated.
2. **Slice Findings:** For each finding, provide:
   - **Severity:** `Critical` | `High` | `Medium` | `Low`
   - **Category:** `Bug` | `Architecture` | `Performance` | `Duplication` | `AI Smell` | `Better Alternative`
   - **Title:** Short plain-English title
   - **Location:** Exact file path(s), line range, and symbol(s)
   - **Concrete Case & Evidence:** Triggering input/scenario + observed code behavior
   - **Impact if Skipped:** Plain-English consequence
   - **Recommended Fix:** Smallest effective fix, refactor, or deletion (include estimated `-lines` / `-deps` if lean)
3. **Cross-Seam Signals:** Suspicious caller assumptions, duplicated rules, or leaking types/dependencies crossing into other slices for the parent coordinator to verify.
```
