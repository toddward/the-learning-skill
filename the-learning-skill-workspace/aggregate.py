#!/usr/bin/env python3
"""Aggregate per-run grading + timing into benchmark.json + benchmark.md.

Usage:
    python aggregate.py <iteration_dir> --skill-name <name>
"""

from __future__ import annotations

import argparse
import json
import re
import statistics as stats
import sys
from pathlib import Path
from typing import Any


def stats_of(values: list[float]) -> dict[str, float]:
    if not values:
        return {"mean": 0.0, "stddev": 0.0, "min": 0.0, "max": 0.0}
    if len(values) == 1:
        return {"mean": values[0], "stddev": 0.0, "min": values[0], "max": values[0]}
    return {
        "mean": stats.mean(values),
        "stddev": stats.pstdev(values),
        "min": min(values),
        "max": max(values),
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("iteration_dir", type=Path)
    p.add_argument("--skill-name", required=True)
    args = p.parse_args()

    runs: list[dict[str, Any]] = []
    eval_ids: set[int] = set()

    for eval_dir in sorted(args.iteration_dir.iterdir()):
        if not eval_dir.is_dir() or not eval_dir.name.startswith("eval-"):
            continue
        m = re.match(r"^eval-(\d+)-(.+)$", eval_dir.name)
        if not m:
            continue
        eval_id = int(m.group(1))
        eval_name = m.group(2)
        eval_ids.add(eval_id)

        for config in ("with_skill", "without_skill"):
            run_dir = eval_dir / config
            if not run_dir.exists():
                continue
            grading_path = run_dir / "grading.json"
            timing_path = run_dir / "timing.json"
            if not grading_path.exists():
                continue
            grading = json.loads(grading_path.read_text())
            timing = json.loads(timing_path.read_text()) if timing_path.exists() else {}
            run = {
                "eval_id": eval_id,
                "eval_name": eval_name,
                "configuration": config,
                "run_number": 1,
                "result": {
                    "pass_rate": grading["summary"]["pass_rate"],
                    "passed": grading["summary"]["passed"],
                    "failed": grading["summary"]["failed"],
                    "total": grading["summary"]["total"],
                    "time_seconds": timing.get("total_duration_seconds", 0.0),
                    "tokens": timing.get("total_tokens", 0),
                    "tool_calls": 0,
                    "errors": 0,
                },
                "expectations": grading["expectations"],
                "notes": [],
            }
            runs.append(run)

    by_config: dict[str, list[dict[str, Any]]] = {"with_skill": [], "without_skill": []}
    for r in runs:
        by_config[r["configuration"]].append(r)

    def metric_stats(rs, key, mkey="result"):
        return stats_of([r[mkey][key] for r in rs])

    run_summary: dict[str, Any] = {}
    for c in ("with_skill", "without_skill"):
        rs = by_config[c]
        run_summary[c] = {
            "pass_rate": metric_stats(rs, "pass_rate"),
            "time_seconds": metric_stats(rs, "time_seconds"),
            "tokens": metric_stats(rs, "tokens"),
        }

    delta = {}
    for k in ("pass_rate", "time_seconds", "tokens"):
        w = run_summary["with_skill"][k]["mean"]
        wo = run_summary["without_skill"][k]["mean"]
        diff = w - wo
        sign = "+" if diff >= 0 else ""
        if k == "pass_rate":
            delta[k] = f"{sign}{diff:.2f}"
        elif k == "time_seconds":
            delta[k] = f"{sign}{diff:.1f}"
        else:
            delta[k] = f"{sign}{int(diff)}"
    run_summary["delta"] = delta

    benchmark = {
        "metadata": {
            "skill_name": args.skill_name,
            "skill_path": f"the-learning-skill",
            "iteration_dir": str(args.iteration_dir),
            "evals_run": sorted(eval_ids),
            "runs_per_configuration": 1,
        },
        "runs": runs,
        "run_summary": run_summary,
        "notes": []
    }

    out_path = args.iteration_dir / "benchmark.json"
    out_path.write_text(json.dumps(benchmark, indent=2), encoding="utf-8")
    print(f"Wrote {out_path}")

    md = render_markdown(benchmark)
    md_path = args.iteration_dir / "benchmark.md"
    md_path.write_text(md, encoding="utf-8")
    print(f"Wrote {md_path}")

    return 0


def render_markdown(b: dict[str, Any]) -> str:
    lines = [f"# Benchmark — {b['metadata']['skill_name']}",
             "",
             "## Summary",
             "",
             "| Metric | with_skill | without_skill | Δ |",
             "|--------|-----------|---------------|---|"]
    for k in ("pass_rate", "time_seconds", "tokens"):
        w = b["run_summary"]["with_skill"][k]
        wo = b["run_summary"]["without_skill"][k]
        delta = b["run_summary"]["delta"][k]
        if k == "pass_rate":
            lines.append(f"| {k} | {w['mean']:.2f} ± {w['stddev']:.2f} | {wo['mean']:.2f} ± {wo['stddev']:.2f} | {delta} |")
        elif k == "time_seconds":
            lines.append(f"| {k} | {w['mean']:.1f}s ± {w['stddev']:.1f} | {wo['mean']:.1f}s ± {wo['stddev']:.1f} | {delta}s |")
        else:
            lines.append(f"| {k} | {int(w['mean'])} ± {int(w['stddev'])} | {int(wo['mean'])} ± {int(wo['stddev'])} | {delta} |")
    lines += ["", "## Per-eval", ""]
    runs = b["runs"]
    eval_ids = sorted({r["eval_id"] for r in runs})
    for eid in eval_ids:
        eruns = [r for r in runs if r["eval_id"] == eid]
        if not eruns:
            continue
        lines.append(f"### Eval {eid}: {eruns[0]['eval_name']}")
        lines.append("")
        lines.append("| Config | Pass | Time | Tokens |")
        lines.append("|--------|------|------|--------|")
        for r in eruns:
            res = r["result"]
            lines.append(f"| {r['configuration']} | {res['passed']}/{res['total']} ({res['pass_rate']*100:.0f}%) | {res['time_seconds']}s | {res['tokens']} |")
        lines.append("")
    if b.get("notes"):
        lines += ["## Notes", ""]
        for n in b["notes"]:
            lines.append(f"- {n}")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
