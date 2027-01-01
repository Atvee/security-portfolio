import itertools
import unittest
from allocator import allocate, certificate

class AllocationTests(unittest.TestCase):
    def test_exact_division(self):
        self.assertEqual(allocate(12, {"a": 1, "b": 2}), {"a": 4, "b": 8})

    def test_tie_break_and_order(self):
        self.assertEqual(allocate(2, {"c": 1, "b": 1, "a": 1}), {"a": 1, "b": 1, "c": 0})

    def test_zero_and_large_integer(self):
        self.assertEqual(allocate(0, {"a": 0, "b": 7}), {"a": 0, "b": 0})
        result = allocate(10**90 + 1, {"a": 3, "b": 0, "c": 7})
        self.assertEqual(sum(result.values()), 10**90 + 1)
        self.assertEqual(result["b"], 0)

    def test_scaled_weights(self):
        self.assertEqual(allocate(17, {"a": 3, "b": 7}), allocate(17, {"a": 300, "b": 700}))

    def test_invalid(self):
        for pool, w in [(-1, {"a": 1}), (True, {"a": 1}), (1, {}),
                        (1, {"a": 0}), (1, {"a": -1}), (1, {"a": True})]:
            with self.subTest(pool=pool, w=w), self.assertRaises(ValueError):
                allocate(pool, w)

    def test_certificate_rejects_wrong_tie(self):
        report = certificate(1, {"a": 1, "b": 1}, {"a": 0, "b": 1})
        self.assertTrue(report["conservation"])
        self.assertTrue(report["quota_bound"])
        self.assertFalse(report["remainder_priority"])

    def test_exhaustive_small_domain(self):
        for pool, values in itertools.product(range(21), itertools.product(range(5), repeat=3)):
            if not sum(values):
                continue
            weights = dict(zip("abc", values))
            got = allocate(pool, weights)
            report = certificate(pool, weights, got)
            self.assertTrue(all(v for k, v in report.items() if k != "absolute_errors"), (pool, weights, report))

if __name__ == "__main__":
    unittest.main()
