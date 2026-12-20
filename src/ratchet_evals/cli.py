"""Command line interface.

  ratchet run --name "shorter prompt" --direction max \
      --metric-cmd "python eval.py"     # eval.py prints metric=0.83
  ratchet eval examples/cases.json      # golden-dataset checks
  ratchet report                        # ledger summary

Exit codes: 0 = KEEP / all pass, 3 = revert / some fail, 2 = usage error.
"""
from __future__ import annotations

import argparse
import sys

from .core import (append_ledger, best_metric, decide, load_cases,
                   read_ledger, run_eval, run_metric_command)

DEFAULT_LEDGER = "ratchet-ledger.tsv"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="ratchet",
                                description="Keep only what the metric proves.")
    p.add_argument("--ledger", default=DEFAULT_LEDGER)
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run one experiment, keep or revert")
    r.add_argument("--name", required=True)
    r.add_argument("--direction", choices=["max", "min"], default="max")
    r.add_argument("--metric-cmd", required=True,
                   help="command that prints metric=<float>")
    r.add_argument("--note", default="")

    e = sub.add_parser("eval", help="run golden-dataset cases (JSON list)")
    e.add_argument("cases")

    sub.add_parser("report", help="summarize the ledger")

    args = p.parse_args(argv)

    if args.cmd == "run":
        metric = run_metric_command(args.metric_cmd)
        rows = read_ledger(args.ledger)
        d = decide(args.name, metric, args.direction, rows, args.note)
        append_ledger(args.ledger, d)
        best = "none" if d.best_before is None else d.best_before
        print(f"{d.word}: {args.name} metric={metric} "
              f"(best before: {best}, direction: {args.direction})")
        return 0 if d.keep else 3

    if args.cmd == "eval":
        cases = load_cases(args.cases)
        passed, total, failures = run_eval(cases)
        for name, bad in failures:
            print(f"FAIL {name}: {'; '.join(bad)}")
        rate = passed / total if total else 0.0
        print(f"{passed}/{total} pass")
        print(f"metric={rate:.4f}")
        return 0 if passed == total else 3

    if args.cmd == "report":
        rows = read_ledger(args.ledger)
        if not rows:
            print("ledger is empty; run your first experiment")
            return 0
        keeps = sum(1 for r in rows if r["decision"] == "KEEP")
        print(f"experiments: {len(rows)}  kept: {keeps}  "
              f"reverted: {len(rows) - keeps}")
        for direction in ("max", "min"):
            best = best_metric(rows, direction)
            if best is not None:
                print(f"best ({direction}): {best}")
        for r in rows[-10:]:
            print(f"  {r['decision']:<6} {r['metric']:>10}  {r['experiment']}")
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
