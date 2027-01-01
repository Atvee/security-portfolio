import json
import unittest
from pathlib import Path
from reviewcal import measure, report, wilson_upper

DATA = json.loads(Path(__file__).with_name("example.json").read_text())

class ReviewTests(unittest.TestCase):
    def test_all_counts(self):
        m = measure(DATA, 0)
        self.assertEqual((m["n"], m["decided"], m["errors"], m["false_accepts"], m["false_rejects"]), (8, 7, 3, 2, 1))

    def test_threshold_includes_equality(self):
        m = measure(DATA, .9)
        self.assertEqual((m["decided"], m["errors"]), (3, 1))

    def test_no_coverage_is_not_zero_error(self):
        m = measure(DATA, 1)
        self.assertEqual(m["coverage"], 0)
        self.assertIsNone(m["selective_error"])
        self.assertIsNone(m["wilson_upper_95"])

    def test_denominators_do_not_exclude_abstentions(self):
        m = measure(DATA, 0)
        self.assertEqual(m["false_accept_rate_all_fail"], .5)
        self.assertEqual(m["false_reject_rate_all_pass"], .25)

    def test_slices(self):
        r = report(DATA, [0, .9])
        self.assertEqual(set(r["slices"]), {"direct", "contextual"})
        self.assertEqual(sum(x[0]["n"] for x in r["slices"].values()), 8)
        self.assertEqual(sum(x[0]["errors"] for x in r["slices"].values()), 3)

    def test_wilson_not_zero_for_small_sample(self):
        self.assertAlmostEqual(wilson_upper(0, 10), .27753, places=4)

    def test_duplicate_and_invalid(self):
        with self.assertRaises(ValueError):
            measure(DATA + [DATA[0]], 0)
        for invalid in [-1, 2, float("nan"), True]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                measure([dict(DATA[0], confidence=invalid)], 0)
        with self.assertRaises(ValueError):
            measure(DATA, 1.1)

    def test_coverage_monotonic_not_error_monotonic(self):
        rows = report(DATA, [0, .75, .9, 1])["overall"]
        self.assertEqual([r["decided"] for r in rows], sorted([r["decided"] for r in rows], reverse=True))
        self.assertGreater(rows[2]["selective_error"], rows[1]["selective_error"])

if __name__ == "__main__":
    unittest.main()
