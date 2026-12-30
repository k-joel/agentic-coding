---
name: write-evals
description: "Build, run, grade, and iterate evals — agent unit tests — for a skill, agent, prompt, workflow, or coding task. Defines capability and regression evals before coding, writes evals/evals.json cases, runs with-target vs baseline trials, grades outputs with code, rule, model, and human graders, aggregates benchmarks with pass@k/pass^k reliability metrics, and reviews results in the eval viewer before improving the target. Use when the user asks to create or run evals, write evals.json, test a skill or agent, benchmark a prompt or workflow, measure agent reliability, or set up eval-driven development."
---

# Write Evals — Agent Unit Tests

Build evals for a target artifact — a skill, agent, prompt, workflow, or coding task — and turn them into agent unit tests. Define expected behavior before implementation, run the evals continuously, track regressions as the target changes, and measure reliability with pass@k / pass^k metrics. The workflow is harness-neutral; OpenCode tool mappings and fallbacks are in "Harness notes and fallbacks". Not for ordinary application unit tests — use the project's test framework for those; this skill is for evals of agent behavior and artifacts.

## Variables

- `<skill-dir>` = this skill's directory (resolve it to the folder containing this `SKILL.md`).
- `<target>` = name of the target artifact being evaluated (skill, agent, prompt, workflow, or coding task).
- `<workspace>` = the target's eval workspace root, `.agents/evals/<target>` (or another gitignored local directory when `.agents/` is not ignored).
- `<iteration-dir>` = one iteration directory, `<workspace>/iteration-<N>`.
- `<N>` = iteration number (1, 2, 3, ...).
- `<ID>` = an eval's numeric identifier from `evals/evals.json`.
- `<name>` = an eval's kebab-case name.
- `<config>` = a run configuration name: `with_skill`, `without_skill`, `new_skill`, or `old_skill`.
- `<run-dir>` = a single run directory: `<iteration-dir>/eval-<ID>-<name>/<config>` (or its `run-<K>/` subdirectory in the multi-trial layout).
- `<K>` = trial number (1, 2, 3, ...) in the multi-trial `run-<K>` layout.
- `<version>` = release version identifier for the optional release snapshot.
- `<target-path>` = path to the target artifact, or `"none"` for baseline runs.
- `<eval-prompt>` = the eval's task prompt from `evals/evals.json`.
- `<input-files>` = the eval's input file paths, or `"none"`.
- `<outputs-to-save>` = deliverables the user cares about for the eval.
- `<outputs-dir>` = a run's outputs directory, `<run-dir>/outputs/`.
- `<output-path>` = path where an agent saves its JSON result.
- `<static-file>` = path for the standalone viewer HTML written by `--static`.
- `<expectations>` = list of expectation strings to grade for a run.
- `<transcript-path>` = path to a run's execution transcript (markdown file).
- `<executor-model>` = model identifier used for the executor runs.
- `<analyzer-model>` = model identifier used for the analyzer pass.

## Eval-driven development

Eval-driven development (EDD) treats evals as the "unit tests of AI development":

- Define expected behavior BEFORE implementation.
- Run evals continuously during development.
- Track regressions with each change.
- Use pass@k metrics for reliability measurement.

Workflow summary: **Define → Implement → Evaluate → Report**, expanded in "Workflow":

- **Define** (phase 1): turn intent into capability and regression evals with success criteria.
- **Implement** (phase 2): build or change the target against the defined evals.
- **Evaluate** (phases 3–5): run with-target and baseline trials, grade them, and aggregate the benchmark.
- **Report** (phases 6–8): review in the viewer, iterate on feedback, and produce the EVAL REPORT.

## Eval types

- **Capability evals** — test whether the target can do something it could not do before (a new capability). Define success criteria and the expected output.
- **Regression evals** — ensure changes do not break existing functionality. Record a baseline (SHA or checkpoint) and pass/fail per test; report the result as `X/Y passed (previously Y/Y)`.

In `evals/evals.json`, mark each eval with the optional `type` field (`capability` or `regression`). See `references/eval-harness.md` for the markdown templates.

## Grader types

| Grader | What it does |
|---|---|
| **Code-based grader** | Deterministic checks via code and commands (`grep`, tests, builds). Prefer scripted deterministic assertions to eyeballing. |
| **Rule grader** | Regex, schema, and format constraints checked by script. |
| **Model-based grader** | Spawn a grader subagent per run that grades expectations against the transcript and outputs and writes `grading.json`. It also extracts and verifies implicit claims and critiques the evals (`eval_feedback`). |
| **Human grader** | Manual adjudication for ambiguous outputs. Flag via the grader's `user_notes_summary.needs_review`; never fully automate security checks. |

Expectations are graded with `text` / `passed` / `evidence`. The burden of proof is on the expectation: when uncertain, fail.

## Metrics and targets

- **pass@k** — at least one success in k attempts. `pass@1` is direct reliability; `pass@3` is practical reliability under controlled retries. Target `pass@3 ≥ 0.90` for capability evals.
- **pass^k** — all k trials succeed. `pass^3` means three consecutive successes; target `pass^3 = 1.00` for release-critical regression paths.
- **Benchmark metrics** — `pass_rate` (mean ± stddev), `time_seconds`, `tokens`, `delta` between configurations, and `reliability` (`pass@1`, `pass@k`, `pass^k`) when k trials were run. Use the optional `run-<K>` layout for k trials (`runs_per_configuration` records how many runs each configuration had).

## Artifact layout

`evals/evals.json` is the single eval definition. It lives in the target's directory (for example `skills/<name>/evals/evals.json`); for prompts, workflows, or project-wide targets, use `evals/evals.json` at the repo root. Eval input files live under `evals/files/...` paths relative to the target root. Full schema: `references/schemas.md`.

Workspace tree:

```
.agents/evals/<target>/
  iteration-<N>/
    eval-<ID>-<name>/
      eval_metadata.json
      with_skill/                # config: with_skill | without_skill | new_skill | old_skill
        transcript.md
        outputs/                 # deliverables + user_notes.md + metrics.json
        grading.json
        timing.json
      without_skill/
        ...
    benchmark.json
    benchmark.md
    feedback.json
    report.md
```

- `.agents/` is a local gitignored directory. If a project lacks one, use any gitignored local directory.
- **Viewer-recognized config names:** `with_skill` / `without_skill` / `new_skill` / `old_skill`. Use canonical pairs: new targets compare `with_skill` (with the target) against `without_skill` (baseline); existing targets compare `new_skill` (new version) against `old_skill` (previous version snapshot). Keep these directory names — the viewer only recognizes these strings.
- **Optional k-trial layout:** `eval-<ID>-<name>/<config>/run-<K>/{transcript.md,outputs/,grading.json,timing.json}` with `eval_metadata.json` copied into each `run-<K>/` (the viewer reads metadata from the run directory or its parent).
- **Optional release snapshot:** if the project keeps release docs, copy `report.md` to `docs/releases/<version>/eval-summary.md`.

## Workflow

Commands use the variables defined in `## Variables`; replace them with concrete paths before running anything. The scripts are stdlib-only Python; run them with `python` (or `py` / `python3`).

### 1. Define evals (before coding)

- Capture intent: what is the target artifact, what capability or regression must it satisfy, and what is the expected output?
- Draft 2–3 realistic, substantive test prompts — what a real user would actually say, not simple one-step requests.
- Identify capability and regression evals and define success metrics and thresholds (for example `pass@3 ≥ 0.90` for capability evals and `pass^3 = 1.00` for release-critical regression paths).
- Write any input files under `evals/files/...`.
- Write `evals/evals.json` with `prompt`, `expected_output`, `files`, and preliminary or empty `expectations` for each eval.
- Share the test prompts with the user for confirmation.

### 2. Implement

If the target is being built or changed, implement it against the defined evals and run its own checks. Pin the baseline revision or snapshot for comparison: use `new_skill` vs `old_skill` when improving an existing target, or `with_skill` vs `without_skill` for a new target.

### 3. Run evals (with-target + baseline in the same turn)

For each eval, spawn a **with-target** run and a **baseline** run in the same turn (in parallel where the harness supports it). Use the canonical pairs from "Artifact layout": `with_skill` vs `without_skill` for a new target, or `new_skill` vs `old_skill` for an existing target (with-target first).

Executor prompt template:

```
Execute this task:
- Target path: <target-path>
- Task: <eval-prompt>
- Input files: <input-files>
- Save outputs to: <run-dir>/outputs/
- Save transcript to: <run-dir>/transcript.md (include "## Eval Prompt" section)
- Save notes to: <run-dir>/outputs/user_notes.md
- Save metrics to: <run-dir>/outputs/metrics.json
- Outputs to save: <outputs-to-save>
```

Use `<run-dir>` = `<iteration-dir>/eval-<ID>-<name>/<config>` for a single trial, or `<iteration-dir>/eval-<ID>-<name>/<config>/run-<K>` for the optional k-trial layout; in the k-trial layout, copy `eval_metadata.json` into each `run-<K>/` directory.

Write `eval_metadata.json` for each eval (`eval_id`, `eval_name`, `prompt`, `expectations: []`) at `<iteration-dir>/eval-<ID>-<name>/eval_metadata.json`.

When each subagent completes, save `timing.json` in its run directory immediately (`total_tokens`, `duration_ms`, `total_duration_seconds`) — that data only comes through the completion notification and is unrecoverable later. Process each notification as it arrives rather than batching.

While runs are in flight, finalize the `expectations` list in `evals.json` and `eval_metadata.json`: objectively verifiable, discriminating statements that pass only when the work is genuinely done and fail on surface compliance. Explain the assertions to the user.

### 4. Grade

Run deterministic code and rule checks via scripts first. Then, for each run, spawn a grader subagent with `<expectations>`, `<transcript-path>`, `<outputs-dir>`, and the instructions in `agents/grader.md`. It writes `<run-dir>/grading.json` containing `expectations[]` (`text`/`passed`/`evidence`), `summary`, `execution_metrics`, `timing`, `claims`, `user_notes_summary`, and `eval_feedback`. Review its `eval_feedback` suggestions and surface any `needs_review` flags to the user.

### 5. Aggregate and analyze

```bash
python <skill-dir>/scripts/aggregate_benchmark.py <iteration-dir> --skill-name <target> --executor-model <executor-model> --analyzer-model <analyzer-model>
```

This writes `benchmark.json` and `benchmark.md` in the iteration directory, including `reliability` pass@1/pass@k/pass^k summaries when k trials were run. Then do the analyst pass using `agents/analyzer.md` ("Analyzing Benchmark Results"): read `benchmark.json`, write a JSON array of data-grounded notes, set `benchmark.json` `notes`, and fill in the Notes section of `benchmark.md`. Report pass@k / pass^k when k trials were run; otherwise write `n/a`.

### 6. Review with the eval viewer

```bash
python <skill-dir>/eval-viewer/generate_review.py <iteration-dir> --skill-name <target> --benchmark <iteration-dir>/benchmark.json
```

From iteration 2 on, add `--previous-workspace <workspace>/iteration-<N-1>`. When no browser or display is available, add `--static <static-file>` to write a standalone HTML file and point the user at it.

Tell the user about the two tabs — Outputs (each eval's outputs and feedback) and Benchmark (quantitative comparison). In server mode, feedback auto-saves to `<iteration-dir>/feedback.json`; when the user is done, read `feedback.json` (`reviews[]` entries with `run_id` and `feedback`; empty feedback means the output looked fine) and stop the viewer process. In `--static` mode there is no server: clicking Submit All Reviews downloads `feedback.json` in the browser. Ask the user to save that downloaded file to `<iteration-dir>/feedback.json` (or paste its contents), read it the same way, and continue.

### 7. Improve and iterate

Act on the feedback: generalize instead of overfitting to the examples, remove instructions that do not pull their weight, explain why instead of writing ALL-CAPS rules, and bundle helper scripts that repeat across runs into the target's `scripts/` directory. Rerun all evals (with-target + baseline) into iteration `<N+1>`, pass `--previous-workspace`, and repeat until the user is satisfied, the feedback is all empty, or changes stop improving results.

**Optional blind comparison:** have `agents/comparator.md` judge two outputs labeled A/B and write `<workspace>/comparison-<N>.json`; then run the post-hoc analysis with `agents/analyzer.md` to write `<workspace>/analysis.json`.

### 8. Report

Print and save `report.md` in the iteration directory using this exact template:

```
EVAL REPORT: <target>
======================
Capability Evals:
  <name>:     PASS (pass@1)
  ...
  Overall:    X/Y passed
Regression Evals:
  <name>:     PASS
  ...
  Overall:    X/Y passed
Metrics:
  pass@1: XX% (X/Y)
  pass@3: XX% (X/Y)
  pass^3: XX% (X/Y)
Status: READY FOR REVIEW
```

When fewer than 3 trials were run, write `n/a` in place of the pass@3 and pass^3 values and counts. Set `Status: SHIP IT` when the thresholds are met, and mark failures explicitly.

## Best practices

1. Keep evals fast.
2. Version evals with code — they are first-class artifacts.
3. Make expectations discriminate genuine completion; a passing grade on a weak assertion is worse than useless.
4. Use `expectations` (not "assertions") in JSON.

## Anti-patterns

- Overfitting prompts to known eval examples.
- Measuring only happy-path outputs.
- Ignoring cost and latency drift while chasing pass rates.
- Allowing flaky graders in release gates.

## Harness notes and fallbacks

- **Tool mapping (OpenCode):** interactive questions via the question tool (fallback: concise numbered Markdown questions in chat); subagents via the subagent tool, using an implementation-capable general role for executors and a read-only review-capable role for graders when available; file inspection via read/glob/grep; file edits via write/edit/patch; shell for running the Python scripts (read-only inspection is allowed, and script runs are expected to write workspace artifacts).
- **No subagents available:** run evals sequentially in a fresh context and record the limitation — never invent results.
- **No browser or display:** use `--static` and point the user at the HTML file.
- **Scripts:** stdlib-only Python; run them with `python` (or `py` / `python3`) and resolve `<skill-dir>` to this skill's directory so they work without installation.

## Reference files

| File | When to read it |
|---|---|
| `agents/grader.md` | Before grading runs (model grader instructions and the `grading.json` contract). |
| `agents/comparator.md` | For blind A/B comparison. |
| `agents/analyzer.md` | Benchmark analysis pass and post-hoc comparison analysis. |
| `references/schemas.md` | Before writing or reading any JSON artifact. |
| `references/eval-harness.md` | Eval type templates, grader examples, worked EDD example. |
| `scripts/aggregate_benchmark.py` | Run to aggregate benchmark stats. |
| `eval-viewer/generate_review.py` (+ `viewer.html`, `xlsx.full.min.js`) | Run to serve or static-render the eval viewer. |
