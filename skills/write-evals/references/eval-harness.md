# Eval-Harness Reference

Folded from the eval-harness skill (affaan-m/ECC, MIT). This file holds the expanded templates, grader examples, and worked example; `SKILL.md` owns the normative workflow, metrics, and thresholds.

## Contents

- [Eval type templates](#eval-type-templates)
- [Grader examples](#grader-examples)
- [Integration points](#integration-points)
- [Worked example: adding authentication](#worked-example-adding-authentication)
- [Product evals](#product-evals)

---

## Eval type templates

### Capability eval

Tests whether the target can do something it could not do before:

```markdown
[CAPABILITY EVAL: feature-name]
Task: Description of what the target should accomplish
Success Criteria:
  - [ ] Criterion 1
  - [ ] Criterion 2
  - [ ] Criterion 3
Expected Output: Description of expected result
```

### Regression eval

Ensures changes do not break existing functionality:

```markdown
[REGRESSION EVAL: feature-name]
Baseline: SHA or checkpoint name
Tests:
  - existing-test-1: PASS/FAIL
  - existing-test-2: PASS/FAIL
  - existing-test-3: PASS/FAIL
Result: X/Y passed (previously Y/Y)
```

### Eval definition summary

Use this shape to summarize the define phase (the persisted source of truth is still `evals/evals.json`):

```markdown
## EVAL DEFINITION: feature-xyz

### Capability Evals
1. Can create new user account
2. Can validate email format
3. Can hash password securely

### Regression Evals
1. Existing login still works
2. Session management unchanged
3. Logout flow intact

### Success Metrics
- pass@3 ≥ 0.90 for capability evals
- pass^3 = 1.00 for regression evals
```

---

## Grader examples

### Code-based grader

Deterministic checks using code or commands:

```bash
# Check if file contains expected pattern
grep -q "export function handleAuth" src/auth.ts && echo "PASS" || echo "FAIL"

# Check if tests pass
npm test -- --testPathPattern="auth" && echo "PASS" || echo "FAIL"

# Check if build succeeds
npm run build && echo "PASS" || echo "FAIL"
```

### Model-based grader

Use the grader subagent with `agents/grader.md` to evaluate each expectation and write `grading.json`:

```markdown
[MODEL GRADER PROMPT]
Expectations:
- "The output includes X"
- "The target artifact used script Y"
Transcript: <transcript-path>
Outputs: <outputs-dir>
For each expectation, return text, passed (true/false), and evidence. Pass only when
the transcript or outputs clearly show genuine completion; when uncertain, fail.
```

### Human grader

Flag outputs that need manual adjudication:

```markdown
[HUMAN REVIEW REQUIRED]
Change: Description of what changed
Reason: Why human review is needed
Risk Level: LOW/MEDIUM/HIGH
```

---

## Integration points

- **Pre-implementation:** define capability and regression evals and the success metrics before coding. This creates the eval definition in `evals/evals.json` (see `SKILL.md`, "Workflow", phase 1).
- **During implementation:** run the evals and record PASS/FAIL as work proceeds, so regressions surface early (phase 3 and phase 4).
- **Post-implementation:** produce the EVAL REPORT from the graded results and benchmarks (phase 8).

---

## Worked example: adding authentication

```markdown
## EVAL: add-authentication

### Phase 1: Define (10 min)
Capability Evals:
- [ ] User can register with email/password
- [ ] User can login with valid credentials
- [ ] Invalid credentials rejected with proper error
- [ ] Sessions persist across page reloads
- [ ] Logout clears session

Regression Evals:
- [ ] Public routes still accessible
- [ ] API responses unchanged
- [ ] Database schema compatible

Success Metrics:
- pass@3 ≥ 0.90 for capability evals
- pass^3 = 1.00 for regression evals

### Phase 2: Implement (varies)
[Write code]

### Phase 3: Evaluate
Run the evals from evals/evals.json and grade each output (see SKILL.md, "Workflow", phases 3-5).

### Phase 4: Report
EVAL REPORT: add-authentication
======================
Capability Evals:
  registration:     PASS (pass@1)
  login:            PASS (pass@1)
  ...
  Overall:    5/5 passed
Regression Evals:
  public-routes:    PASS
  ...
  Overall:    3/3 passed
Metrics:
  pass@1: 100% (5/5)
  pass@3: 100% (5/5)
  pass^3: 100% (3/3)
Status: SHIP IT
```

---

## Product evals

Use product evals when behavior quality cannot be captured by unit tests alone.

### Grader types

1. **Code grader** — deterministic assertions expressed as code or commands.
2. **Rule grader** — regex, schema, or format constraints enforced by a script.
3. **Model grader** — LLM-as-judge rubric applied to open-ended outputs.
4. **Human grader** — manual adjudication for ambiguous outputs.

Thresholds, anti-patterns, and the minimal artifact layout live in `SKILL.md` ("Metrics and targets", "Anti-patterns", "Artifact layout").
