"""Usage: python cli.py evaluate RUBRIC RECORD or compare OLD NEW RECORD."""
import argparse
from dataclasses import asdict
import json
from schema import load, Rubric, Record, ValidationError
from evaluator import evaluate, compare

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("evaluate")
    one.add_argument("rubric")
    one.add_argument("record")
    two = sub.add_parser("compare")
    two.add_argument("old")
    two.add_argument("new")
    two.add_argument("record")
    args = parser.parse_args()
    try:
        if args.command == "evaluate":
            rubric = Rubric.parse(load(args.rubric))
            record = Record.parse(load(args.record), {c.id for c in rubric.criteria})
            result = asdict(evaluate(rubric, record))
        else:
            old, new = (Rubric.parse(load(path)) for path in (args.old, args.new))
            record = Record.parse(load(args.record), {c.id for r in (old, new) for c in r.criteria})
            result = compare(old, new, record)
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"invalid input: {exc}\n")

if __name__ == "__main__":
    main()
