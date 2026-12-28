"""Command line. See `python -m kyeval --help`."""

import argparse
import sys

from .cases import load, problems, review_sheet, unreviewed


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="kyeval")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", help="check the case files")
    sub.add_parser("review", help="print the lines a Kyrgyz speaker has to check")
    args = parser.parse_args(argv)

    cases = load()
    found = problems(cases)
    if found:
        print("\n".join(found))
        return 1
    if args.command == "review":
        print(review_sheet(cases), end="")
        return 0
    print(f"{len(cases)} cases are well formed; {unreviewed(cases)} still need review by a person.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
