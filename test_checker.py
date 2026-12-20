import unittest
from pathlib import Path

from checker import check_answer


ROOT = Path(__file__).parent
POLICY = (ROOT / "examples/policy.txt").read_text(encoding="utf-8")


class CheckerExamplesTest(unittest.TestCase):
    def test_four_example_verdicts(self):
        expected = {
            "supported.txt": "supported",
            "unsupported.txt": "unsupported",
            "uncertain.txt": "uncertain",
            "contradicted.txt": "contradicted",
        }
        for filename, verdict in expected.items():
            with self.subTest(filename=filename):
                result = check_answer(POLICY, (ROOT / "examples" / filename).read_text(encoding="utf-8"))
                self.assertIn(verdict, [item["verdict"] for item in result])

    def test_structured_result_has_evidence_and_reason(self):
        item = check_answer(POLICY, "Books are due 14 days after checkout.")[0]
        self.assertEqual(item["verdict"], "supported")
        self.assertIsNotNone(item["evidence"])
        self.assertTrue(item["reason"])
        self.assertGreater(item["score"], 0)


if __name__ == "__main__":
    unittest.main()
