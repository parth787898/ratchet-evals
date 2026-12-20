import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ratchet_evals.cli import main
from ratchet_evals.core import (append_ledger, check_case, decide,
                                parse_metric, read_ledger, run_eval)


class TestDecide(unittest.TestCase):
    def test_first_experiment_keeps_baseline(self):
        d = decide("baseline", 0.5, "max", [])
        self.assertTrue(d.keep)

    def test_max_keeps_only_improvement(self):
        rows = [{"metric": "0.5", "decision": "KEEP"}]
        self.assertTrue(decide("better", 0.6, "max", rows).keep)
        self.assertFalse(decide("same", 0.5, "max", rows).keep)
        self.assertFalse(decide("worse", 0.4, "max", rows).keep)

    def test_min_direction_for_loss(self):
        rows = [{"metric": "2.5", "decision": "KEEP"}]
        self.assertTrue(decide("lower loss", 2.4, "min", rows).keep)
        self.assertFalse(decide("higher loss", 2.6, "min", rows).keep)

    def test_reverted_rows_do_not_raise_best(self):
        rows = [{"metric": "0.5", "decision": "KEEP"},
                {"metric": "0.9", "decision": "revert"}]
        self.assertTrue(decide("real", 0.6, "max", rows).keep)


class TestParseMetric(unittest.TestCase):
    def test_metric_equals(self):
        self.assertEqual(parse_metric("noise\nmetric=0.83\n"), 0.83)

    def test_last_float_fallback(self):
        self.assertEqual(parse_metric("loss went to 2.539"), 2.539)

    def test_no_metric_raises(self):
        with self.assertRaises(ValueError):
            parse_metric("no numbers here")


class TestEval(unittest.TestCase):
    def test_good_case_passes(self):
        bad = check_case("Occupancy 72%, ADR $118",
                         [["contains", "ADR"], ["contains_number"]])
        self.assertEqual(bad, [])

    def test_bad_case_caught_with_reasons(self):
        bad = check_case("revenue was fine [TODO]",
                         [["contains", "ADR"], ["not_contains", "TODO"]])
        self.assertEqual(len(bad), 2)

    def test_run_eval_counts(self):
        cases = [
            {"name": "ok", "text": "box in 1849",
             "checks": [["max_words", 12], ["contains_number"]]},
            {"name": "bad", "text": "shocking story",
             "checks": [["contains_number"]]},
        ]
        passed, total, failures = run_eval(cases)
        self.assertEqual((passed, total), (1, 2))
        self.assertEqual(failures[0][0], "bad")


class TestLedgerAndCli(unittest.TestCase):
    def test_ledger_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ledger.tsv")
            append_ledger(path, decide("a", 0.5, "max", []))
            rows = read_ledger(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["decision"], "KEEP")

    def test_cli_run_keep_then_revert(self):
        with tempfile.TemporaryDirectory() as td:
            ledger = os.path.join(td, "ledger.tsv")
            code1 = main(["--ledger", ledger, "run", "--name", "base",
                          "--metric-cmd", "echo metric=0.5"])
            code2 = main(["--ledger", ledger, "run", "--name", "worse",
                          "--metric-cmd", "echo metric=0.4"])
            code3 = main(["--ledger", ledger, "run", "--name", "better",
                          "--metric-cmd", "echo metric=0.7"])
            self.assertEqual((code1, code2, code3), (0, 3, 0))
            self.assertEqual(main(["--ledger", ledger, "report"]), 0)


if __name__ == "__main__":
    unittest.main()
