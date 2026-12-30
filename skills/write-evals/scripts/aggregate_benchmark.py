#!/usr/bin/env python3
"""
Aggregate individual run results into benchmark summary statistics.

Reads grading.json files from run directories and produces:
- run_summary with mean, stddev, min, max for each metric
- delta between the first two configurations (e.g. with_skill vs without_skill)

Usage:
    python aggregate_benchmark.py <benchmark_dir> [--skill-name NAME] [--skill-path PATH]
                                  [--executor-model MODEL] [--analyzer-model MODEL]
                                  [--output FILE]

Example:
    python aggregate_benchmark.py .agents/evals/my-skill/iteration-1/ \
        --skill-name my-skill --executor-model sonnet --analyzer-model opus

The script supports three directory layouts:

    Flat layout (single trial per eval/config, e.g. the main workflow):
    <benchmark_dir>/
    └── eval-<ID>-<name>/
        ├── eval_metadata.json
        ├── with_skill/
        │   ├── grading.json
        │   ├── timing.json
        │   └── outputs/
        └── without_skill/
            ├── grading.json
            ├── timing.json
            └── outputs/
        (each config dir counts as run_number 1)

    Multi-trial layout (k trials per eval/config):
    <benchmark_dir>/
    └── eval-<ID>-<name>/
        ├── eval_metadata.json
        ├── with_skill/
        │   ├── run-1/grading.json
        │   ├── run-1/timing.json
        │   └── run-2/grading.json
        └── without_skill/
            ├── run-1/grading.json
            └── run-2/grading.json
        (run_number is parsed from the run-K directory name)

    Legacy layout (with runs/ subdirectory):
    <benchmark_dir>/
    └── runs/
        └── eval-N/
            ├── with_skill/
            │   └── run-1/grading.json
            └── without_skill/
                └── run-1/grading.json
"""

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path


# Canonical configuration order: primary (with-target) before baseline.
CONFIG_PRIORITY = {"with_skill": 0, "new_skill": 0, "without_skill": 1, "old_skill": 1}


def _config_sort_key(config: str) -> tuple[int, str]:
    return (CONFIG_PRIORITY.get(config, 2), config)


def calculate_stats(values: list[float]) -> dict:
    """Calculate mean, stddev, min, max for a list of values."""
    if not values:
        return {"mean": 0.0, "stddev": 0.0, "min": 0.0, "max": 0.0}

    n = len(values)
    mean = sum(values) / n

    if n > 1:
        variance = sum((x - mean) ** 2 for x in values) / (n - 1)
        stddev = math.sqrt(variance)
    else:
        stddev = 0.0

    return {
        "mean": round(mean, 4),
        "stddev": round(stddev, 4),
        "min": round(min(values), 4),
        "max": round(max(values), 4)
    }


def _parse_eval_dir_name(eval_dir: Path, eval_idx: int) -> tuple[int, str]:
    """Derive fallback eval_id and eval_name from an eval directory name.

    Directory names look like ``eval-<ID>-<name>`` or ``eval-<ID>``.
    """
    parts = eval_dir.name.split("-", 2)
    try:
        eval_id = int(parts[1])
    except (IndexError, ValueError):
        eval_id = eval_idx
    eval_name = parts[2] if len(parts) > 2 and parts[2] else eval_dir.name
    return eval_id, eval_name


def load_run_results(benchmark_dir: Path) -> dict:
    """
    Load all run results from a benchmark directory.

    Returns dict keyed by config name (e.g. "with_skill"/"without_skill",
    or "new_skill"/"old_skill"), each containing a list of run results.
    """
    # Support both layouts: eval dirs directly under benchmark_dir, or under runs/
    runs_dir = benchmark_dir / "runs"
    if runs_dir.exists():
        search_dir = runs_dir
    elif list(benchmark_dir.glob("eval-*")):
        search_dir = benchmark_dir
    else:
        print(f"No eval directories found in {benchmark_dir} or {benchmark_dir / 'runs'}")
        return {}

    results: dict[str, list] = {}

    for eval_idx, eval_dir in enumerate(sorted(search_dir.glob("eval-*"))):
        eval_id, eval_name = _parse_eval_dir_name(eval_dir, eval_idx)
        metadata_path = eval_dir / "eval_metadata.json"
        if metadata_path.exists():
            try:
                with open(metadata_path, encoding="utf-8") as mf:
                    metadata = json.load(mf)
                eval_id = metadata.get("eval_id", eval_id)
                eval_name = metadata.get("eval_name", eval_name)
            except (json.JSONDecodeError, UnicodeDecodeError, OSError):
                pass

        # Discover config directories dynamically rather than hardcoding names
        for config_dir in sorted(eval_dir.iterdir()):
            if not config_dir.is_dir():
                continue

            # Multi-trial: run-K subdirectories; flat: grading.json directly in the config dir
            run_dirs: list[tuple[Path, int]] = []
            for run_dir in sorted(config_dir.glob("run-*")):
                if not run_dir.is_dir():
                    continue
                try:
                    run_number = int(run_dir.name.split("-", 1)[1])
                except (IndexError, ValueError):
                    print(f"Warning: could not parse run number from {run_dir}")
                    continue
                run_dirs.append((run_dir, run_number))
            if not run_dirs:
                if (config_dir / "grading.json").exists():
                    run_dirs = [(config_dir, 1)]
                else:
                    # Skip non-config directories (inputs, outputs, etc.)
                    continue

            config = config_dir.name
            if config not in results:
                results[config] = []

            for run_dir, run_number in run_dirs:
                grading_file = run_dir / "grading.json"

                if not grading_file.exists():
                    print(f"Warning: grading.json not found in {run_dir}")
                    continue

                try:
                    with open(grading_file, encoding="utf-8") as f:
                        grading = json.load(f)
                except (json.JSONDecodeError, UnicodeDecodeError) as e:
                    print(f"Warning: Invalid JSON in {grading_file}: {e}")
                    continue

                # Extract metrics
                result = {
                    "eval_id": eval_id,
                    "eval_name": eval_name,
                    "run_number": run_number,
                    "pass_rate": grading.get("summary", {}).get("pass_rate", 0.0),
                    "passed": grading.get("summary", {}).get("passed", 0),
                    "failed": grading.get("summary", {}).get("failed", 0),
                    "total": grading.get("summary", {}).get("total", 0),
                }

                # Extract timing — grading.json first, then sibling timing.json
                timing = grading.get("timing", {})
                result["time_seconds"] = timing.get("total_duration_seconds", 0.0)
                tokens = 0
                timing_file = run_dir / "timing.json"
                if timing_file.exists():
                    try:
                        with open(timing_file, encoding="utf-8") as tf:
                            timing_data = json.load(tf)
                        if not result["time_seconds"]:
                            result["time_seconds"] = timing_data.get("total_duration_seconds", 0.0)
                        tokens = timing_data.get("total_tokens", 0)
                    except (json.JSONDecodeError, UnicodeDecodeError, OSError):
                        pass
                result["tokens"] = tokens

                # Extract metrics if available
                metrics = grading.get("execution_metrics", {})
                result["tool_calls"] = metrics.get("total_tool_calls", 0)
                if not result.get("tokens"):
                    result["tokens"] = metrics.get("output_chars", 0)
                result["errors"] = metrics.get("errors_encountered", 0)

                # Extract expectations — viewer requires fields: text, passed, evidence
                raw_expectations = grading.get("expectations", [])
                for exp in raw_expectations:
                    if "text" not in exp or "passed" not in exp:
                        print(f"Warning: expectation in {grading_file} missing required fields (text, passed, evidence): {exp}")
                result["expectations"] = raw_expectations

                # Extract notes from user_notes_summary
                notes_summary = grading.get("user_notes_summary", {})
                notes = []
                notes.extend(notes_summary.get("uncertainties", []))
                notes.extend(notes_summary.get("needs_review", []))
                notes.extend(notes_summary.get("workarounds", []))
                result["notes"] = notes

                results[config].append(result)

    return results


def aggregate_results(results: dict) -> dict:
    """
    Aggregate run results into summary statistics.

    Returns run_summary with stats for each configuration and delta.
    """
    run_summary = {}
    configs = sorted(results.keys(), key=_config_sort_key)

    for config in configs:
        runs = results.get(config, [])

        if not runs:
            run_summary[config] = {
                "pass_rate": {"mean": 0.0, "stddev": 0.0, "min": 0.0, "max": 0.0},
                "time_seconds": {"mean": 0.0, "stddev": 0.0, "min": 0.0, "max": 0.0},
                "tokens": {"mean": 0, "stddev": 0, "min": 0, "max": 0}
            }
            continue

        pass_rates = [r["pass_rate"] for r in runs]
        times = [r["time_seconds"] for r in runs]
        tokens = [r.get("tokens", 0) for r in runs]

        run_summary[config] = {
            "pass_rate": calculate_stats(pass_rates),
            "time_seconds": calculate_stats(times),
            "tokens": calculate_stats(tokens)
        }

    # Calculate delta between the first two configs (if two exist)
    if len(configs) >= 2:
        primary = run_summary.get(configs[0], {})
        baseline = run_summary.get(configs[1], {})
    else:
        primary = run_summary.get(configs[0], {}) if configs else {}
        baseline = {}

    delta_pass_rate = primary.get("pass_rate", {}).get("mean", 0) - baseline.get("pass_rate", {}).get("mean", 0)
    delta_time = primary.get("time_seconds", {}).get("mean", 0) - baseline.get("time_seconds", {}).get("mean", 0)
    delta_tokens = primary.get("tokens", {}).get("mean", 0) - baseline.get("tokens", {}).get("mean", 0)

    run_summary["delta"] = {
        "pass_rate": f"{delta_pass_rate:+.2f}",
        "time_seconds": f"{delta_time:+.1f}",
        "tokens": f"{delta_tokens:+.0f}"
    }

    return run_summary


def compute_reliability(results: dict, k: int = 3) -> dict:
    """
    Compute pass@1, pass@k, and pass^k reliability per configuration.

    A trial succeeds when every expectation passes (pass_rate == 1.0).
    pass@k is the unbiased estimate of at least one success in k attempts:
    1 - C(n - c, k) / C(n, k). pass^k is the probability that all k attempts
    succeed: C(c, k) / C(n, k). Both require an eval to have at least k trials.
    """
    reliability = {"k": k, "pass_at_1": {}, "pass_at_k": {}, "pass_pow_k": {}}

    for config in sorted(results.keys(), key=_config_sort_key):
        runs = results[config]
        by_eval: dict = {}
        for result in runs:
            by_eval.setdefault(result["eval_id"], []).append(result)

        p1_values: list[float] = []
        pk_values: list[float] = []
        powk_values: list[float] = []
        p1_passed = pk_passed = powk_passed = 0

        for eval_runs in by_eval.values():
            n = len(eval_runs)
            c = sum(1 for r in eval_runs if r.get("pass_rate", 0) >= 1.0)
            p1 = c / n if n else 0.0
            p1_values.append(p1)
            if p1 >= 1.0:
                p1_passed += 1

            if n >= k:
                denom = math.comb(n, k)
                pk = 1.0 - (math.comb(n - c, k) / denom if n - c >= k else 0.0)
                powk = math.comb(c, k) / denom if c >= k else 0.0
                pk_values.append(pk)
                powk_values.append(powk)
                if pk >= 1.0:
                    pk_passed += 1
                if powk >= 1.0:
                    powk_passed += 1

        reliability["pass_at_1"][config] = {
            "mean": round(sum(p1_values) / len(p1_values), 4) if p1_values else 0.0,
            "evals_passed": p1_passed,
            "evals_total": len(p1_values),
        }
        reliability["pass_at_k"][config] = {
            "available": bool(pk_values),
            "mean": round(sum(pk_values) / len(pk_values), 4) if pk_values else None,
            "evals_passed": pk_passed,
            "evals_total": len(pk_values),
        }
        reliability["pass_pow_k"][config] = {
            "available": bool(powk_values),
            "mean": round(sum(powk_values) / len(powk_values), 4) if powk_values else None,
            "evals_passed": powk_passed,
            "evals_total": len(powk_values),
        }

    return reliability


def generate_benchmark(
    benchmark_dir: Path,
    skill_name: str = "",
    skill_path: str = "",
    executor_model: str = "unknown",
    analyzer_model: str = "unknown",
) -> dict:
    """
    Generate complete benchmark.json from run results.
    """
    results = load_run_results(benchmark_dir)
    run_summary = aggregate_results(results)
    reliability = compute_reliability(results)

    # Build runs array for benchmark.json
    runs = []
    for config in sorted(results.keys(), key=_config_sort_key):
        for result in results[config]:
            runs.append({
                "eval_id": result["eval_id"],
                "eval_name": result["eval_name"],
                "configuration": config,
                "run_number": result["run_number"],
                "result": {
                    "pass_rate": result["pass_rate"],
                    "passed": result["passed"],
                    "failed": result["failed"],
                    "total": result["total"],
                    "time_seconds": result["time_seconds"],
                    "tokens": result.get("tokens", 0),
                    "tool_calls": result.get("tool_calls", 0),
                    "errors": result.get("errors", 0)
                },
                "expectations": result["expectations"],
                "notes": result["notes"]
            })

    # Determine eval IDs from results
    eval_ids = sorted(set(
        r["eval_id"]
        for config in results.values()
        for r in config
    ))

    # Actual number of runs observed for any single (eval_id, configuration) pair
    run_counts: dict[tuple, int] = {}
    for config, config_results in results.items():
        for result in config_results:
            key = (result["eval_id"], config)
            run_counts[key] = run_counts.get(key, 0) + 1
    runs_per_configuration = max(run_counts.values(), default=1)

    benchmark = {
        "metadata": {
            "skill_name": skill_name or "unknown",
            "skill_path": skill_path or "unknown",
            "executor_model": executor_model or "unknown",
            "analyzer_model": analyzer_model or "unknown",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "evals_run": eval_ids,
            "runs_per_configuration": runs_per_configuration
        },
        "runs": runs,
        "run_summary": run_summary,
        "reliability": reliability,
        "notes": []  # To be filled by analyzer
    }

    return benchmark


def generate_markdown(benchmark: dict) -> str:
    """Generate human-readable benchmark.md from benchmark data."""
    metadata = benchmark["metadata"]
    run_summary = benchmark["run_summary"]

    # Determine config names (excluding "delta")
    configs = sorted((k for k in run_summary if k != "delta"), key=_config_sort_key)
    config_a = configs[0] if len(configs) >= 1 else "config_a"
    config_b = configs[1] if len(configs) >= 2 else "config_b"
    label_a = config_a.replace("_", " ").title()
    label_b = config_b.replace("_", " ").title()

    lines = [
        f"# Eval Benchmark: {metadata['skill_name']}",
        "",
        f"**Model**: {metadata['executor_model']}",
        f"**Date**: {metadata['timestamp']}",
        f"**Evals**: {', '.join(map(str, metadata['evals_run']))} ({metadata['runs_per_configuration']} runs each per configuration)",
        "",
        "## Summary",
        "",
        f"| Metric | {label_a} | {label_b} | Delta |",
        "|--------|------------|---------------|-------|",
    ]

    a_summary = run_summary.get(config_a, {})
    b_summary = run_summary.get(config_b, {})
    delta = run_summary.get("delta", {})

    # Format pass rate
    a_pr = a_summary.get("pass_rate", {})
    b_pr = b_summary.get("pass_rate", {})
    lines.append(f"| Pass Rate | {a_pr.get('mean', 0)*100:.0f}% ± {a_pr.get('stddev', 0)*100:.0f}% | {b_pr.get('mean', 0)*100:.0f}% ± {b_pr.get('stddev', 0)*100:.0f}% | {delta.get('pass_rate', '—')} |")

    # Format time
    a_time = a_summary.get("time_seconds", {})
    b_time = b_summary.get("time_seconds", {})
    lines.append(f"| Time | {a_time.get('mean', 0):.1f}s ± {a_time.get('stddev', 0):.1f}s | {b_time.get('mean', 0):.1f}s ± {b_time.get('stddev', 0):.1f}s | {delta.get('time_seconds', '—')}s |")

    # Format tokens
    a_tokens = a_summary.get("tokens", {})
    b_tokens = b_summary.get("tokens", {})
    lines.append(f"| Tokens | {a_tokens.get('mean', 0):.0f} ± {a_tokens.get('stddev', 0):.0f} | {b_tokens.get('mean', 0):.0f} ± {b_tokens.get('stddev', 0):.0f} | {delta.get('tokens', '—')} |")

    # Reliability section (pass@1 / pass@k / pass^k)
    reliability = benchmark.get("reliability")
    if reliability:
        k = reliability.get("k", 3)

        def fmt_reliability(entry: dict | None) -> str:
            if not entry or entry.get("available") is False or entry.get("mean") is None:
                return "n/a"
            return (
                f"{entry.get('mean', 0) * 100:.0f}% "
                f"({entry.get('evals_passed', 0)}/{entry.get('evals_total', 0)})"
            )

        lines.extend([
            "",
            "## Reliability",
            "",
            f"| Config | pass@1 | pass@{k} | pass^{k} |",
            "|--------|--------|---------|---------|",
        ])
        for config in configs:
            label = config.replace("_", " ").title()
            p1 = reliability.get("pass_at_1", {}).get(config)
            pk = reliability.get("pass_at_k", {}).get(config)
            powk = reliability.get("pass_pow_k", {}).get(config)
            lines.append(
                f"| {label} | {fmt_reliability(p1)} | {fmt_reliability(pk)} | {fmt_reliability(powk)} |"
            )

    # Notes section (always present; the analyzer pass fills it in)
    lines.extend([
        "",
        "## Notes",
        ""
    ])
    for note in benchmark.get("notes", []):
        lines.append(f"- {note}")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Aggregate benchmark run results into summary statistics"
    )
    parser.add_argument(
        "benchmark_dir",
        type=Path,
        help="Path to the benchmark directory"
    )
    parser.add_argument(
        "--skill-name",
        default="",
        help="Name of the target artifact being benchmarked (skill, agent, prompt, or workflow)"
    )
    parser.add_argument(
        "--skill-path",
        default="",
        help="Path to the target artifact being benchmarked"
    )
    parser.add_argument(
        "--executor-model",
        default="unknown",
        help="Model used for the executor runs (default: unknown)"
    )
    parser.add_argument(
        "--analyzer-model",
        default="unknown",
        help="Model used for the analyzer pass (default: unknown)"
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        help="Output path for benchmark.json (default: <benchmark_dir>/benchmark.json)"
    )

    args = parser.parse_args()

    if not args.benchmark_dir.exists():
        print(f"Directory not found: {args.benchmark_dir}", file=sys.stderr)
        sys.exit(1)

    # Generate benchmark
    benchmark = generate_benchmark(
        args.benchmark_dir,
        args.skill_name,
        args.skill_path,
        args.executor_model,
        args.analyzer_model,
    )
    if not benchmark["runs"]:
        print(
            f"Error: no eval runs with valid grading.json found in {args.benchmark_dir}; nothing written.",
            file=sys.stderr,
        )
        sys.exit(1)

    # Determine output paths
    output_json = args.output or (args.benchmark_dir / "benchmark.json")
    output_md = output_json.with_suffix(".md")

    # Write benchmark.json
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(benchmark, f, indent=2)
    print(f"Generated: {output_json}")

    # Write benchmark.md
    markdown = generate_markdown(benchmark)
    with open(output_md, "w", encoding="utf-8") as f:
        f.write(markdown)
    print(f"Generated: {output_md}")

    # Print summary
    run_summary = benchmark["run_summary"]
    configs = [k for k in run_summary if k != "delta"]
    delta = run_summary.get("delta", {})

    print(f"\nSummary:")
    for config in configs:
        pr = run_summary[config]["pass_rate"]["mean"]
        label = config.replace("_", " ").title()
        print(f"  {label}: {pr*100:.1f}% pass rate")
    print(f"  Delta:         {delta.get('pass_rate', '—')}")


if __name__ == "__main__":
    main()
