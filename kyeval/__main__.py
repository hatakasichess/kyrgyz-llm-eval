"""Command line. See `python -m kyeval --help`."""

import argparse
import sys

from .cases import load, problems, unreviewed


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="kyeval")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", help="check the case files")
    parser.parse_args(argv)

    cases = load()
    found = problems(cases)
    if found:
        print("\n".join(found))
        return 1
    print(f"{len(cases)} cases are well formed; {unreviewed(cases)} still need review by a person.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
