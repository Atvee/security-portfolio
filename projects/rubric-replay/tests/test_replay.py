import itertools
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from schema import Evidence, Observation, Record, Rubric, ValidationError, load
from evaluator import compare, evaluate
from oracle import completion_verdict

FIX = pathlib.Path(__file__).resolve().parents[1] / "fixtures"
RUBRIC = Rubric.parse(load(FIX / "v1.json"))
IDS = {c.id for c in RUBRIC.criteria}
def record(values):
    return Record("synthetic", tuple(Evidence(c.id, "synthetic", c.id, v)
                        for c, v in zip(RUBRIC.criteria, values)))

class ReplayTests(unittest.TestCase):
    def test_exhaustive_reference(self):
        counts = Counter()
        for partial in itertools.product(Observation, repeat=5):
            r = record(partial)
            actual = evaluate(RUBRIC, r)
            self.assertEqual(actual.decision, completion_verdict(RUBRIC, r))
            counts[actual.decision] += 1
        self.assertEqual(counts, {"approve": 5, "review": 59, "reject": 179})

    def test_decided_refinements(self):
        checked = 0
        for partial in itertools.product(Observation, repeat=5):
            verdict = evaluate(RUBRIC, record(partial)).decision
            if verdict == "review":
                continue
            for refined in itertools.product(*[(Observation.PASS, Observation.FAIL, Observation.UNKNOWN)
                        if p == Observation.UNKNOWN else (p,) for p in partial]):
                self.assertEqual(verdict, evaluate(RUBRIC, record(refined)).decision)
                checked += 1
        self.assertEqual(checked, 1598)

    def test_version_diff(self):
        r = Record.parse(load(FIX/"complete.json"), IDS)
        result = compare(RUBRIC, Rubric.parse(load(FIX/"v2.json")), r)
        self.assertEqual((result["before"]["decision"], result["after"]["decision"]), ("approve", "reject"))
        self.assertTrue(result["threshold_changed"])

    def test_missing_evidence(self):
        self.assertEqual(evaluate(RUBRIC, Record("x", ())).decision, "review")
        r = Record.parse(load(FIX/"pending.json"), IDS)
        self.assertEqual(evaluate(RUBRIC, r).mandatory_unknown, ("receipt",))

    def test_workflow_mismatch_is_error(self):
        data = load(FIX/"complete.json")
        data["evidence"][0]["workflow"] = "other"
        with self.assertRaises(ValidationError):
            Record.parse(data, IDS)

    def test_duplicate_evidence(self):
        data = load(FIX/"complete.json")
        data["evidence"].append(data["evidence"][0])
        with self.assertRaises(ValidationError):
            Record.parse(data, IDS)

    def test_unknown_criterion_and_malformed_value(self):
        for key, value in [("criterion", "unlisted"), ("observation", "maybe"), ("source", "")]:
            data = load(FIX/"complete.json")
            data["evidence"][0][key] = value
            with self.assertRaises(ValidationError):
                Record.parse(data, IDS)

    def test_invalid_rubrics(self):
        for threshold in [True, -1, 7, "4"]:
            data = load(FIX/"v1.json")
            data["threshold"] = threshold
            with self.assertRaises(ValidationError):
                Rubric.parse(data)

    def test_new_mandatory_check(self):
        data = load(FIX/"v1.json")
        data["version"] = "v3"
        data["criteria"].append({"id":"supervisor", "weight":0, "kind":"mandatory"})
        r = Record.parse(load(FIX/"complete.json"), IDS)
        self.assertEqual(compare(RUBRIC, Rubric.parse(data), r)["after"]["decision"], "review")

    def test_deterministic_order(self):
        r = Record.parse(load(FIX/"complete.json"), IDS)
        self.assertEqual(evaluate(RUBRIC, r), evaluate(RUBRIC, Record(r.workflow, tuple(reversed(r.evidence)))))

    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory)/"bad.json"
            path.write_text('{"schema":"x","schema":"y"}')
            with self.assertRaises(ValidationError):
                load(path)

    def test_cli(self):
        res = subprocess.run([sys.executable, "cli.py","evaluate",str(FIX/"v1.json"),str(FIX/"failed.json")],
                             capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(res.stdout)["decision"], "reject")

if __name__ == "__main__":
    unittest.main()
