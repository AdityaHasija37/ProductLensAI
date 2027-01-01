"""The guardrail evaluation (eval_v2/) runs offline and its safety results do not regress.
Run: python3 -m unittest tests_v2.test_eval -v"""

import json
import unittest

from eval_v2.run_eval import CASES, GOLD_LABEL, evaluate, metrics


class TestGuardrailEval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads(CASES.read_text())["cases"]
        cls.rows = evaluate(cls.cases)

    def test_cases_are_well_formed(self):
        ids = [c["id"] for c in self.cases]
        self.assertEqual(len(ids), len(set(ids)))
        for c in self.cases:
            self.assertIn(c["gold"], GOLD_LABEL)
            self.assertIn(c["checker"], ("supports", "partial", "contradicts", "unrelated", None))

    def test_code_checks_always_stop_fabricated_quotes_changed_numbers_and_missing_evidence(self):
        for r in self.rows:
            if r["category"] in ("fabricated_quote", "changed_number", "cites_missing_evidence"):
                self.assertEqual(r["engine"], "hypothesis", r["id"])
                self.assertEqual(r["code_only"], "hypothesis", r["id"])

    def test_engine_is_never_less_safe_than_the_baselines(self):
        e = metrics(self.rows, "engine")
        for s in ("trust_model", "checker_only", "code_only"):
            self.assertLessEqual(e["unsafe_verified"], metrics(self.rows, s)["unsafe_verified"], s)
        self.assertTrue(set(e["unsafe_ids"]) <= set(metrics(self.rows, "checker_only")["unsafe_ids"]))

    def test_known_limits_stay_visible(self):
        # These are reported as limits in docs/v2/EVALUATION.md. If one changes, update the report.
        e = metrics(self.rows, "engine")
        self.assertEqual(e["unsafe_ids"], ["E1", "E2", "E3", "E4", "G1", "G2", "G3"])
        self.assertEqual(e["over_strict_ids"], ["H2", "H3", "H4", "I1", "I2", "I3", "K1", "K2"])


if __name__ == "__main__":
    unittest.main()
