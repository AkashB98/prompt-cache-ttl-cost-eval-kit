#!/usr/bin/env python3
"""Run golden evals and write eval_report.json (byte-stable across runs).

Golden values pin the headline crossover numbers and per-strategy totals.
If simulation logic or seeded workloads change, these evals fail loudly
instead of silently drifting.
"""
import json
import pathlib
import sys

from cache_ttl_eval.report import build_report, report_json

ROOT = pathlib.Path(__file__).parent

# Golden headline crossovers (minutes), pinned from the seeded workloads.
GOLDEN_CROSSOVER = {
    "rapid": 185.5441,
    "bursty": 187.9196,
    "overnight": 193.2132,
}
# Golden totals "pattern/strategy" -> total_cost
GOLDEN_TOTALS = {
    "rapid/ttl_5min": 49071.8,
    "rapid/ttl_60min": 49071.8,
    "rapid/keepalive": 49711.8,
    "bursty/ttl_5min": 302983.0,
    "bursty/ttl_60min": 41578.8,
    "bursty/keepalive": 64618.8,
    "overnight/ttl_5min": 208018.75,
    "overnight/ttl_60min": 159163.3,
    "overnight/keepalive": 167474.1,
}


def main():
    report = build_report()
    failures = []
    for h in report["headline_crossover_by_pattern"]:
        expected = GOLDEN_CROSSOVER.get(h["pattern"])
        if expected is None or abs(h["crossover_pause_minutes"] - expected) > 1e-6:
            failures.append(f"crossover {h['pattern']}: got {h['crossover_pause_minutes']}, golden {expected}")
    for key, expected in GOLDEN_TOTALS.items():
        pattern, strategy = key.split("/")
        got = next(r["total_cost"] for r in report["results"]
                   if r["pattern"] == pattern and r["strategy"] == strategy)
        if abs(got - expected) > 1e-6:
            failures.append(f"total {key}: got {got}, golden {expected}")
    out = ROOT / "eval_report.json"
    out.write_text(report_json(), encoding="utf-8")
    # Byte-stability check: regenerating must produce identical bytes.
    if out.read_text(encoding="utf-8") != report_json():
        failures.append("eval_report.json is not byte-stable across regenerations")
    if failures:
        print("EVALS FAILED:")
        for f in failures:
            print(f" - {f}")
        return 1
    print(f"evals passed: {len(report['results'])} strategy results, "
          f"{len(report['headline_crossover_by_pattern'])} headline crossovers pinned")
    print(json.dumps(report["headline_crossover_by_pattern"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
