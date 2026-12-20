# ratchet-evals

**Keep only what the metric proves.**

A tiny, zero-dependency experiment ratchet and golden-dataset eval runner.
Propose a change, measure one honest metric, keep the change only if the
metric improves, revert otherwise, and write every decision in a ledger.

Inspired by the experiment discipline in Andrej Karpathy's public work
(autoresearch, Neural Networks: Zero to Hero): one file you may edit, one
metric you may not argue with, a ledger that remembers. This is an
independent implementation, written from scratch.

## Why

Agents and humans both claim improvements. Claims are cheap; measurements
are not. ratchet-evals gives any project — prompts, hooks, recaps, training
scripts, agent workflows — the same discipline:

1. A golden dataset of cases that must pass.
2. One metric, printed by your own command.
3. A ratchet: improvements are kept, everything else is reverted.
4. A ledger (`ratchet-ledger.tsv`) that records every experiment forever.

## Install

```bash
pip install git+https://github.com/parth787898/ratchet-evals
```

Or run it without installing, from a clone:

```bash
PYTHONPATH=src python -m ratchet_evals.cli --help
```

Python 3.10+, standard library only.

## Use

Golden-dataset evals — cases are JSON, checks are explicit:

```bash
ratchet eval examples/cases.json
# 2/2 pass
# metric=1.0000
```

Experiment ratchet — your command prints `metric=<float>`:

```bash
ratchet run --name "baseline prompt" --metric-cmd "ratchet eval cases.json"
ratchet run --name "shorter prompt"  --metric-cmd "ratchet eval cases.json"
# KEEP or revert, decided by the number, written to the ledger
ratchet report
```

Loss-style metrics work too: `--direction min`.

Exit codes: `0` keep / all pass, `3` revert / some fail, `2` usage error —
so shell scripts and CI can gate on the ratchet.

## Check types

`contains`, `not_contains`, `regex`, `max_words`, `min_words`,
`contains_number`. Failures are reported with reasons, never silently.

## Honest limits

- A small golden set saturates: once everything passes, the metric stops
  teaching you anything. Grow cases from real failures and real corrections.
- The ratchet trusts your metric. A gamed metric keeps gamed changes.
  Choose a metric that is expensive to fake.
- v0.1 does not edit your files or manage git for you. It decides and
  records; you (or your agent) apply the keep/revert. That boundary is
  deliberate: the tool stays small enough to read end to end.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Status

v0.1.0, December 2026. Built and maintained in the open. Issues and pull
requests welcome; please include a failing case or a metric that proves the
change helps — the ratchet applies to this repo too.

## License

MIT. See [LICENSE](LICENSE).
