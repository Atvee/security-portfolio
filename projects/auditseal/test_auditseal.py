import copy
import unittest
from auditseal import ZERO, digest, verify, unique_pairs


def fixture():
    records, previous = [], ZERO
    for number, event in enumerate(["opened", "reviewed", "closed"], 1):
        head = digest(number, event, previous)
        records.append(dict(sequence=number, event=event,
                            previous=previous, digest=head))
        previous = head
    return records, dict(count=len(records), head=previous)


class AuditSealTests(unittest.TestCase):
    def setUp(self):
        self.records, self.checkpoint = fixture()

    def test_valid(self):
        self.assertTrue(verify(self.records, self.checkpoint)[0])

    def test_changed_content(self):
        records = copy.deepcopy(self.records)
        records[1]["event"] = "different"
        self.assertFalse(verify(records, self.checkpoint)[0])

    def test_missing_record(self):
        self.assertFalse(verify(self.records[:-1], self.checkpoint)[0])

    def test_wrong_order(self):
        self.assertFalse(verify(list(reversed(self.records)), self.checkpoint)[0])

    def test_wrong_anchor(self):
        self.assertFalse(verify(self.records, {"count": 3, "head": ZERO})[0])

    def test_duplicate_key(self):
        with self.assertRaises(ValueError):
            unique_pairs([("event", "a"), ("event", "b")])

    def test_wrong_type(self):
        self.records[0]["sequence"] = True
        self.assertFalse(verify(self.records, self.checkpoint)[0])

    def test_empty(self):
        self.assertTrue(verify([], {"count": 0, "head": ZERO})[0])


if __name__ == "__main__":
    unittest.main()
