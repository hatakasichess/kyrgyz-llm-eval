"""Command line: python -m kyeval validate | review | run | score | compare"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from .cases import load, problems, review_sheet, unreviewed
from .providers import PROVIDERS
from .run import compare, run, score


def show(s: dict) -> None:
    pct = lambda r: f"{r['rate']:.0%} (95% CI {r['ci95'][0]:.0%} to {r['ci95'][1]:.0%}, {r['cases']} cases)"
    if s["provider"].startswith("fake"):
        print("OFFLINE FAKE: these numbers test the pipeline, not a model.")
    if s["unreviewed_cases"]:
        print(f"WARNING: {s['unreviewed_cases']} of {s['cases']} cases are not reviewed by a person.")
    if s["errors"]:
        print(f"INCOMPLETE: {s['errors']} requests failed.")
    print(f"{s['model']}: all checks passed {pct(s['overall'])}")
    for name, r in s["categories"].items():
        print(f"  {name:<14}{pct(r)}")
    for name, c in s["checks"].items():
        print(f"  check {name:<14}{c['passed']}/{c['of']}")


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="kyeval")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", help="check the case files")
    sub.add_parser("review", help="print the lines a Kyrgyz speaker has to check")
    p = sub.add_parser("run", help="ask a provider and score the answers")
    p.add_argument("--provider", choices=PROVIDERS, default="fake-good")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--only", help="comma-separated case ids")
    p.add_argument("--out", type=Path, help="new folder for the run")
    p = sub.add_parser("score", help="score a stored run again")
    p.add_argument("run", type=Path)
    p = sub.add_parser("compare", help="difference between two runs: second minus first")
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    p.add_argument("--level", type=float, default=0.95)
    args = parser.parse_args(argv)

    if args.command == "score":
        show(score(args.run))
        return 0
    if args.command == "compare":
        try:
            r = compare(args.first, args.second, args.level)
        except ValueError as err:
            print(f"Cannot compare: {err}")
            return 1
        print(
            f"{r['second']} minus {r['first']}: {r['difference']:+.1%} "
            f"({r['level']:.0%} CI {r['low']:+.1%} to {r['high']:+.1%})"
        )
        return 0

    cases = load()
    found = problems(cases)
    if found:
        print("\n".join(found))
        return 1
    if args.command == "validate":
        print(f"{len(cases)} cases are well formed; {unreviewed(cases)} still need review by a person.")
    elif args.command == "review":
        print(review_sheet(cases), end="")
    else:
        if args.only:
            wanted = set(args.only.split(","))
            cases = [c for c in cases if c["id"] in wanted]
            if len(cases) != len(wanted):
                print("Unknown case id in --only")
                return 1
        out = args.out or Path("runs") / f"{args.provider}-{datetime.now():%Y%m%d-%H%M%S}"
        show(run(PROVIDERS[args.provider](), cases, out, args.repeats))
        print(f"Saved in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
