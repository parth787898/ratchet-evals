"""Core logic. Pure standard library, no dependencies.

The ratchet loop, in one idea:
  propose a change -> measure one honest metric ->
  keep it only if the metric improves -> write every decision in a ledger.

Inspired by the experiment discipline in Andrej Karpathy's public work
(autoresearch, Zero to Hero). This is an independent implementation.
"""
from __future__ import annotations

import csv
import json
import os
import re
import subprocess
from dataclasses import dataclass

LEDGER_FIELDS = ["experiment", "metric", "direction", "decision", "note"]


@dataclass
class Decision:
    experiment: str
    metric: float
    direction: str  # "max" or "min"
    keep: bool
    best_before: float | None
    note: str = ""

    @property
    def word(self) -> str:
        return "KEEP" if self.keep else "revert"


def read_ledger(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def best_metric(rows: list[dict], direction: str) -> float | None:
    kept = [float(r["metric"]) for r in rows
            if r.get("decision") == "KEEP"
            and r.get("direction", direction) == direction]
    if not kept:
        return None
    return max(kept) if direction == "max" else min(kept)


def decide(experiment: str, metric: float, direction: str,
           rows: list[dict], note: str = "") -> Decision:
    if direction not in ("max", "min"):
        raise ValueError("direction must be 'max' or 'min'")
    best = best_metric(rows, direction)
    if best is None:
        keep = True  # first experiment sets the baseline
    elif direction == "max":
        keep = metric > best
    else:
        keep = metric < best
    return Decision(experiment, metric, direction, keep, best, note)


def append_ledger(path: str, d: Decision) -> None:
    exists = os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS, delimiter="\t")
        if not exists:
            w.writeheader()
        w.writerow({"experiment": d.experiment, "metric": d.metric,
                    "direction": d.direction, "decision": d.word,
                    "note": d.note})


def parse_metric(output: str) -> float:
    """Find `metric=<float>` in command output; else last float on last line."""
    m = re.findall(r"metric\s*=\s*(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)", output)
    if m:
        return float(m[-1])
    for line in reversed(output.strip().splitlines()):
        nums = re.findall(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", line)
        if nums:
            return float(nums[-1])
    raise ValueError("no metric found in command output; "
                     "print a line like: metric=0.83")


def run_metric_command(command: str) -> float:
    proc = subprocess.run(command, shell=True, capture_output=True,
                          text=True, timeout=3600)
    output = proc.stdout + proc.stderr
    if proc.returncode != 0:
        raise RuntimeError(f"metric command failed ({proc.returncode}):\n"
                           f"{output[-2000:]}")
    return parse_metric(output)


# ---------------------------------------------------------------- golden evals
def check_case(text: str, checks: list) -> list[str]:
    """Return list of failure reasons; empty means pass.

    Check types: contains, not_contains, regex, max_words, min_words,
    contains_number.
    """
    bad = []
    for chk in checks:
        kind = chk[0]
        val = chk[1] if len(chk) > 1 else None
        if kind == "contains" and str(val).lower() not in text.lower():
            bad.append(f"missing '{val}'")
        elif kind == "not_contains" and str(val).lower() in text.lower():
            bad.append(f"must not contain '{val}'")
        elif kind == "regex" and not re.search(str(val), text, re.I):
            bad.append(f"regex fail {val}")
        elif kind == "max_words" and len(text.split()) > int(val):
            bad.append(f"{len(text.split())} words > {val}")
        elif kind == "min_words" and len(text.split()) < int(val):
            bad.append(f"{len(text.split())} words < {val}")
        elif kind == "contains_number" and not re.search(r"\d", text):
            bad.append("no number")
        else:
            if kind not in ("contains", "not_contains", "regex",
                            "max_words", "min_words", "contains_number"):
                bad.append(f"unknown check '{kind}'")
    return bad


def run_eval(cases: list[dict]) -> tuple[int, int, list[tuple[str, list[str]]]]:
    """Each case: {name, text, checks}. Returns (passed, total, failures)."""
    passed, failures = 0, []
    for case in cases:
        bad = check_case(case["text"], case["checks"])
        if bad:
            failures.append((case["name"], bad))
        else:
            passed += 1
    return passed, len(cases), failures


def load_cases(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("cases file must be a JSON list")
    return data
