"""CLI: demo / report / check."""
import argparse
import sys

from .report import build_report, report_json


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cache-ttl-eval")
    parser.add_argument("command", choices=["demo", "report", "check"], default="demo", nargs="?")
    args = parser.parse_args(argv)
    if args.command == "report":
        print(report_json(), end="")
        return 0
    report = build_report()
    if args.command == "check":
        ok = all(h["crossover_pause_minutes"] > 0 for h in report["headline_crossover_by_pattern"])
        print("check: OK" if ok else "check: FAILED")
        return 0 if ok else 1
    # demo
    print("Prompt prefix-cache TTL cost simulation (illustrative pricing parameters)")
    for h in report["headline_crossover_by_pattern"]:
        print(f"- {h['pattern']}: crossover pause = {h['crossover_pause_minutes']} min "
              f"(mean pause {h['mean_pause_minutes']} min) — {h['interpretation']}")
    for r in report["results"]:
        print(f"- {r['pattern']}/{r['strategy']}: total={r['total_cost']} "
              f"hits={r['hit_count']} misses={r['miss_count']} pings={r['ping_count']} "
              f"rebuild_share={r['rebuild_share_of_bill']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
