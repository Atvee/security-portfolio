"""Verify a synthetic audit log against an independently retained checkpoint."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ZERO = "0" * 64
HEX = re.compile(r"^[0-9a-f]{64}$")
FIELDS = {"sequence", "event", "previous", "digest"}


def digest(sequence, event, previous):
    body = {"sequence": sequence, "event": event, "previous": previous}
    encoded = json.dumps(body, sort_keys=True, ensure_ascii=True,
                         separators=(",", ":")).encode("ascii")
    return hashlib.sha256(b"auditseal:v1\x00" + encoded).hexdigest()


def verify(records, checkpoint):
    """Return (valid, reason). A checkpoint is trusted out of band."""
    if (not isinstance(checkpoint, dict)
            or set(checkpoint) != {"count", "head"}
            or type(checkpoint["count"]) is not int
            or checkpoint["count"] < 0
            or not isinstance(checkpoint["head"], str)
            or not HEX.fullmatch(checkpoint["head"])):
        return False, "invalid checkpoint"
    if not isinstance(records, list):
        return False, "expected an array of records"
    if len(records) != checkpoint["count"]:
        return False, "record count differs from checkpoint"
    previous = ZERO
    for i, row in enumerate(records, 1):
        if not isinstance(row, dict) or set(row) != FIELDS:
            return False, f"record {i}: unexpected schema"
        if (type(row["sequence"]) is not int or row["sequence"] != i
                or not isinstance(row["event"], str)
                or not isinstance(row["digest"], str)
                or not HEX.fullmatch(row["digest"])):
            return False, f"record {i}: invalid fields"
        if row["previous"] != previous:
            return False, f"record {i}: link mismatch"
        if digest(i, row["event"], previous) != row["digest"]:
            return False, f"record {i}: content digest mismatch"
        previous = row["digest"]
    if previous != checkpoint["head"]:
        return False, "head differs from independent checkpoint"
    return True, "verified against supplied checkpoint"


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load(path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=unique_pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    parser.add_argument("checkpoint", type=Path)
    args = parser.parse_args()
    try:
        ok, reason = verify(load(args.records), load(args.checkpoint))
    except (OSError, UnicodeError, ValueError) as error:
        ok, reason = False, str(error)
    print(("PASS" if ok else "FAIL") + ": " + reason)
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
