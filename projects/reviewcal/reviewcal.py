"""Offline calibration of a synthetic AI evaluator that may abstain."""
import argparse
import json
import math
from pathlib import Path

LABELS = {"pass", "fail"}
DECISIONS = LABELS | {"abstain"}

def validate(records):
    if not isinstance(records, list) or not records:
        raise ValueError("expected a nonempty list")
    seen = set()
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("id"), str) or not record["id"] or record["id"] in seen:
            raise ValueError("records require unique nonempty ids")
        seen.add(record["id"])
        if record.get("truth") not in LABELS or record.get("decision") not in DECISIONS:
            raise ValueError("invalid labels")
        c = record.get("confidence")
        if type(c) not in (float, int) or not math.isfinite(c) or not 0 <= c <= 1:
            raise ValueError("confidence must be finite and in [0,1]")
        if not isinstance(record.get("slice"), str) or not record["slice"]:
            raise ValueError("missing slice")

def ratio(numerator, denominator):
    return numerator / denominator if denominator else None

def wilson_upper(errors, count):
    """Upper endpoint of nominal 95% Wilson score interval; no guarantee for correlated data."""
    if not count:
        return None
    z = 1.959963984540054
    p = errors / count
    den = 1 + z*z/count
    return min(1.0, (p + z*z/(2*count) + z*math.sqrt(p*(1-p)/count + z*z/(4*count*count))) / den)

def measure(records, threshold):
    if type(threshold) not in (int, float) or not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("threshold must be in [0,1]")
    validate(records)
    decided = [r for r in records if r["decision"] != "abstain" and r["confidence"] >= threshold]
    disagreement = sum(r["truth"] != r["decision"] for r in decided)
    false_accepts = sum(r["truth"] == "fail" and r["decision"] == "pass" for r in decided)
    false_rejects = sum(r["truth"] == "pass" and r["decision"] == "fail" for r in decided)
    fails = sum(r["truth"] == "fail" for r in records)
    passes = len(records) - fails
    return {"n": len(records), "decided": len(decided), "abstained": len(records)-len(decided),
            "errors": disagreement, "coverage": ratio(len(decided), len(records)),
            "selective_error": ratio(disagreement, len(decided)), "wilson_upper_95": wilson_upper(disagreement, len(decided)),
            "false_accepts": false_accepts, "false_rejects": false_rejects,
            "fail_truth_n": fails, "pass_truth_n": passes,
            "false_accept_rate_all_fail": ratio(false_accepts, fails),
            "false_reject_rate_all_pass": ratio(false_rejects, passes)}

def report(records, thresholds):
    validate(records)
    groups = sorted({r["slice"] for r in records})
    return {"overall": [{"threshold": t, **measure(records, t)} for t in thresholds],
            "slices": {s: [{"threshold": t, **measure([r for r in records if r["slice"] == s], t)}
                           for t in thresholds] for s in groups}}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture", type=Path)
    p.add_argument("--thresholds", nargs="+", type=float, default=[0, 0.75, 0.9])
    args = p.parse_args()
    try:
        print(json.dumps(report(json.loads(args.fixture.read_text()), args.thresholds), indent=2))
    except (ValueError, TypeError, OSError) as e:
        p.exit(2, f"invalid fixture: {e}\n")

if __name__ == "__main__":
    main()
