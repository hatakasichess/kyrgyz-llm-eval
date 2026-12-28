"""Command line. See `python -m kyeval --help`."""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from .cases import load, problems, review_sheet, unreviewed
from .providers import FAKES, RequestFailed, config, load_env, make
from .rating import export, rating_report
from .run import compare, estimate, pct, read_json, report, resume, run, score


def show(s: dict) -> None:
    if s["model"].startswith("fake"):
        print("OFFLINE FAKE: these numbers test the pipeline, not a model.")
    if s["answers"] != s["expected_answers"]:
        print(f"INCOMPLETE: {s['answers']} of {s['expected_answers']} answers. Continue with: kyeval resume")
    print(f"{s['model']}: {s['answers']} answers, {s['errors']} errors, ${s['usd']:.4f}")
    for part, title in (("reviewed", "checked by a person"), ("drafts", "drafts, not results")):
        print(f"  {title}: {s[part]['overall']['cases']} cases, all checks passed {pct(s[part]['overall'])}")
    if s["changed_cases"]:
        print(f"  changed since the run, need new answers: {', '.join(s['changed_cases'])}")


def _parser() -> argparse.ArgumentParser:
    models = [m["id"] for m in config()["models"]]
    parser = argparse.ArgumentParser(prog="kyeval")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", help="check the case files")
    sub.add_parser("review", help="print the lines a Kyrgyz speaker has to check")
    p = sub.add_parser("estimate", help="expected cost of a run, no requests")
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--output-tokens", type=int, default=1000, help="assumed per answer, thinking included")
    p = sub.add_parser("run", help="ask a model and score the answers")
    p.add_argument("--model", choices=[*FAKES, *models, "all"], default="fake-good", help="all: every model in models.json")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--only", help="comma-separated case ids")
    p.add_argument("--reviewed", action="store_true", help="only cases checked by a person")
    p.add_argument("--max-usd", type=float, help="required for a real model: stop when a run has cost this much")
    p.add_argument("--out", type=Path, default=Path("runs"), help="folder for the run folders")
    p = sub.add_parser("resume", help="ask again for the missing answers of a run")
    p.add_argument("run", type=Path)
    p.add_argument("--max-usd", type=float, help="limit for the whole run, earlier answers included")
    p = sub.add_parser("score", help="score stored runs again, with the latest cases and checks")
    p.add_argument("runs", type=Path, nargs="+")
    p = sub.add_parser("compare", help="difference between two runs: second minus first")
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    p.add_argument("--level", type=float, default=0.95)
    p = sub.add_parser("report", help="Markdown report of one or more runs")
    p.add_argument("runs", type=Path, nargs="+")
    p = sub.add_parser("rate-export", help="blind rating sheets")
    p.add_argument("runs", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--share", type=float, default=1.0, help="share of the cases for the first rater")
    p.add_argument("--second", type=float, default=0.3, help="share of those cases for the second rater")
    p = sub.add_parser("rate-report", help="statistics of filled rating sheets")
    p.add_argument("folder", type=Path)
    return parser


def _run(args) -> int:
    cases = load()
    if args.reviewed:
        cases = [c for c in cases if c["review"]["status"] == "reviewed"]
    if args.only:
        wanted = set(args.only.split(","))
        cases = [c for c in cases if c["id"] in wanted]
        if len(cases) != len(wanted):
            raise ValueError("unknown case id in --only")
    models = [m["id"] for m in config()["models"]] if args.model == "all" else [args.model]
    if args.model not in FAKES and not args.max_usd:
        total = sum(estimate(m, cases, args.repeats) for m in models)
        raise ValueError(f"this run costs money, about ${total:.2f}. Set a limit per model with --max-usd")
    providers = [make(m) for m in models]  # a missing key stops here, before any request
    stamp = f"{datetime.now():%Y%m%d-%H%M%S}"
    for provider in providers:
        out = args.out / f"{provider.model}-{stamp}"
        show(run(provider, cases, out, args.repeats, args.max_usd or 0.0))
        print(f"  saved in {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    args = _parser().parse_args(argv)
    load_env()
    found = problems(load())
    if found:
        print("\n".join(found))
        return 1
    try:
        if args.command == "validate":
            print(f"{len(load())} cases are well formed; {unreviewed(load())} still need review by a person.")
        elif args.command == "review":
            print(review_sheet(load()), end="")
        elif args.command == "estimate":
            total = 0.0
            for m in config()["models"]:
                usd = estimate(m["id"], load(), args.repeats, args.output_tokens)
                total += usd
                print(f"{m['id']:<24}${usd:.2f}")
            print(f"{'total':<24}${total:.2f}")
            print(f"{len(load())} cases x {args.repeats}, {args.output_tokens} output tokens assumed per answer")
        elif args.command == "run":
            return _run(args)
        elif args.command == "resume":
            model = read_json(args.run / "manifest.json")["model"]
            if model not in FAKES and not args.max_usd:
                raise ValueError("this can cost money: set --max-usd")
            show(resume(make(model), args.run, args.max_usd or 0.0))
        elif args.command == "score":
            for folder in args.runs:
                show(score(folder))
        elif args.command == "compare":
            r = compare(args.first, args.second, args.level)
            print(
                f"{r['second']} minus {r['first']}: {100 * r['difference']:+.1f} points "
                f"({r['level']:.0%} interval {100 * r['low']:+.1f} to {100 * r['high']:+.1f}), reviewed cases only"
            )
        elif args.command == "report":
            print(report(args.runs), end="")
        elif args.command == "rate-export":
            n = export(args.runs, args.out, args.share, args.second)
            print(f"{n} answers in {args.out}. Do not open key.json before rating: it has the model names.")
        elif args.command == "rate-report":
            print(rating_report(args.folder), end="")
    except (ValueError, RequestFailed) as err:
        print(f"Stopped: {err}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
