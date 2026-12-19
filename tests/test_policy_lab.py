import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from policy_lab.benchmark import evaluate, load_cases, score
from policy_lab.core import Decision, decide, first_match, load_rules, retrieve


class PolicyLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = Path(__file__).resolve().parent.parent / "data"
        cls.corpus = load_rules(data / "rules.json")
        cls.cases = load_cases(data / "cases.json")

    def test_retrieval_keeps_both_versions(self):
        hits = retrieve("advanced workshop duration", self.corpus)
        self.assertEqual([hit["source"] for hit in hits][:2], ["D-002", "D-003"])

    def test_no_token_match(self):
        self.assertEqual(retrieve("parking reimbursement", self.corpus), [])

    def test_retrieval_limit(self):
        self.assertEqual(len(retrieve("workshop", self.corpus, 1)), 1)
        with self.assertRaises(ValueError):
            retrieve("workshop", self.corpus, 0)

    def test_no_rule_yet_effective(self):
        by_date = decide("duration", "advanced", date(2026, 12, 31), self.corpus)
        self.assertEqual(by_date.status, "escalate")
        self.assertEqual(by_date.evidence, ())

    def test_rule_effective_on_its_start_date(self):
        on_date = decide("duration", "advanced", date(2027, 1, 15), self.corpus)
        self.assertEqual(on_date.evidence, ("D-003",))

    def test_unknown_audience_never_uses_another_tracks_rule(self):
        result = decide("duration", "unknown", date(2027, 1, 20), self.corpus)
        self.assertEqual(result.status, "escalate")
        self.assertEqual(result.evidence, ())

    def test_bad_replacement_is_rejected(self):
        rows = [{
            "source": "x", "topic": "duration", "audience": "intro",
            "effective": "2027-01-01", "title": "Duration", "text": "Fixture",
            "replaces": ["missing"],
        }]
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "rules.json"
            file.write_text(json.dumps(rows), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid replacement"):
                load_rules(file)

    def test_correct_text_from_wrong_source_fails(self):
        self.assertEqual(
            score(Decision("answer", "Intro runs for 90 minutes.", ("D-005",)), self.cases[0]),
            ("evidence",),
        )

    def test_benchmark_detects_expected_baseline_failures(self):
        baseline = evaluate(first_match, self.cases, self.corpus)
        self.assertEqual(sum(not errors for _, errors in baseline), 3)

    def test_all_candidate_cases_pass(self):
        self.assertTrue(all(not errors for _, errors in evaluate(decide, self.cases, self.corpus)))


if __name__ == "__main__":
    unittest.main()
