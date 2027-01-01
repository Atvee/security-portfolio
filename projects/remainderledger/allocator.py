"""Exact integer allocation of a fictional pool among weighted beneficiaries."""
import argparse
import json
from fractions import Fraction
from pathlib import Path

def validate(pool, weights):
    if type(pool) is not int or pool < 0:
        raise ValueError("pool must be a nonnegative integer")
    if not isinstance(weights, dict) or not weights or any(
        not isinstance(k, str) or not k or type(v) is not int or v < 0
        for k, v in weights.items()
    ) or not sum(weights.values()):
        raise ValueError("weights require nonempty names, nonnegative integers and positive total")

def allocate(pool, weights):
    validate(pool, weights)
    total = sum(weights.values())
    parts = {k: divmod(pool * v, total) for k, v in weights.items()}
    result = {k: q for k, (q, _) in parts.items()}
    dust = pool - sum(result.values())
    order = sorted(parts, key=lambda k: (-parts[k][1], k))
    for k in order[:dust]:
        result[k] += 1
    return dict(sorted(result.items()))

def certificate(pool, weights, result):
    """Independent rational quotas, plus exact conservation, bounds and tie-break checks."""
    validate(pool, weights)
    if set(result) != set(weights) or any(type(x) is not int for x in result.values()):
        raise ValueError("result must contain exactly the named integer allocations")
    total = sum(weights.values())
    quotas = {k: Fraction(pool * v, total) for k, v in weights.items()}
    floors = {k: int(q) for k, q in quotas.items()}
    bonus = pool - sum(floors.values())
    ranked = sorted(quotas, key=lambda k: (-(quotas[k] - floors[k]), k))
    winners = set(ranked[:bonus])
    return {
        "conservation": sum(result.values()) == pool,
        "nonnegative": all(x >= 0 for x in result.values()),
        "zero_weight": all(result[k] == 0 for k, v in weights.items() if v == 0),
        "quota_bound": all(abs(result[k] - quotas[k]) < 1 for k in quotas),
        "remainder_priority": all(result[k] == floors[k] + int(k in winners) for k in quotas),
        "absolute_errors": {k: str(abs(result[k] - quotas[k])) for k in sorted(quotas)},
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path, help="JSON containing pool and weights")
    args = parser.parse_args()
    try:
        data = json.loads(args.fixture.read_text())
        result = allocate(data["pool"], data["weights"])
        print(json.dumps({"allocation": result, "certificate": certificate(data["pool"], data["weights"], result)}, indent=2))
    except (ValueError, KeyError, TypeError, OSError) as e:
        parser.exit(2, f"invalid fixture: {e}\n")

if __name__ == "__main__":
    main()
