"""Commands used in the three technical guides."""

import argparse
import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from .benchmark import evaluate, load_cases
from .core import decide, first_match, load_rules, retrieve


def main() -> int:
    data = Path(__file__).resolve().parent.parent / "data"
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    ground = sub.add_parser("ground", help="retrieve source excerpts")
    ground.add_argument("query")
    ground.add_argument("--limit", type=int, default=3)
    review = sub.add_parser("review", help="resolve a policy decision")
    review.add_argument("topic")
    review.add_argument("--audience")
    review.add_argument("--as-of", required=True, type=date.fromisoformat)
    sub.add_parser("evaluate", help="compare baseline and candidate")
    args = parser.parse_args()
    corpus = load_rules(data / "rules.json")

    if args.command == "ground":
        if args.limit < 1:
            ground.error("--limit must be positive")
        evidence = retrieve(args.query, corpus, args.limit)
        payload = {"status": "evidence" if evidence else "no_evidence", "excerpts": evidence}
        print(json.dumps(payload, indent=2))
    elif args.command == "review":
        print(json.dumps(asdict(decide(args.topic, args.audience, args.as_of, corpus)), indent=2))
    else:
        cases = load_cases(data / "cases.json")
        for label, engine in (("baseline", first_match), ("candidate", decide)):
            results = evaluate(engine, cases, corpus)
            for name, failures in results:
                print(f"{label:9} {name:25} {'PASS' if not failures else 'FAIL ' + ','.join(failures)}")
            print(f"{label}: {sum(not failures for _, failures in results)}/{len(results)} passed")
        return int(any(failures for _, failures in results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
