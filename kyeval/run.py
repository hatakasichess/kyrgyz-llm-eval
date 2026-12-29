"""Running a model over the cases, storing raw answers, scoring, comparing, reporting."""

import hashlib
import json
import subprocess
import time
from collections import defaultdict
from datetime import datetime, timezone
from functools import cache
from itertools import combinations
from pathlib import Path
from statistics import median

from .cases import digest, load, unreviewed
from .checks import CHECKS, grade
from .prompt import SCENES, system_prompt, user_message
from .providers import RequestFailed, price
from .stats import paired_difference, wilson

MAX_FAILURES_IN_A_ROW = 5


def _write_lines(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8", newline="\n")


def _write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8", newline="\n")


def read_json(path: Path):
    return json.loads(path.read_text("utf-8"))


def read_lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


@cache
def _commit() -> str:
    root = Path(__file__).resolve().parent.parent

    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()

    try:
        return git("rev-parse", "--short", "HEAD") + ("+changes" if git("status", "--porcelain", "--", ".", ":!runs") else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _prompt_digest() -> str:
    """Covers the template and all scenes, so any change of the prompt is visible in the run."""
    texts = [system_prompt({"scene": s, "help_lang": lang, "known_words": ["x"]}) for s in SCENES for lang in ("ru", "en")]
    return hashlib.sha256("\n".join(texts).encode()).hexdigest()[:12]


def cost(model: str, input_tokens: int, output_tokens: int) -> float:
    per_input, per_output = price(model)
    return (input_tokens * per_input + output_tokens * per_output) / 1e6


def estimate(model: str, cases: list[dict], repeats: int, output_tokens: int = 1000) -> float:
    """Expected cost in USD. Input: one token per 3 characters. Output: an assumption, thinking included."""
    chars = sum(len(system_prompt(c)) + len(user_message(c)) for c in cases)
    return repeats * cost(model, chars // 3, len(cases) * output_tokens)


def run(provider, cases: list[dict], out: Path, repeats: int = 1, max_usd: float = 0.0) -> dict:
    """Starts a run. Never overwrites one."""
    out.mkdir(parents=True, exist_ok=False)
    manifest = {
        "provider": provider.name,
        "model": provider.model,
        "settings": provider.settings,
        "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repeats": repeats,
        "cases": len(cases),
        "cases_digest": digest(cases),
        "prompt_digest": _prompt_digest(),
        "commit": _commit(),
    }
    _write_json(out / "manifest.json", manifest)
    _write_json(out / "cases.json", cases)
    (out / "raw.jsonl").touch()
    return resume(provider, out, max_usd)


def resume(provider, out: Path, max_usd: float = 0.0) -> dict:
    """Asks for every answer that is still missing, up to max_usd for the whole run."""
    manifest, cases = read_json(out / "manifest.json"), read_json(out / "cases.json")
    if (manifest["model"], manifest["settings"]) != (provider.model, provider.settings):
        raise ValueError("the run was started with another model or other settings")
    if manifest["prompt_digest"] != _prompt_digest():
        raise ValueError("the prompt has changed since the run started")
    rows = read_lines(out / "raw.jsonl")
    done = {(r["id"], r["repeat"]) for r in rows if not r["error"]}
    spent = sum(r["usd"] for r in rows)
    failures = 0
    with (out / "raw.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        for repeat in range(1, manifest["repeats"] + 1):
            for case in cases:
                if (case["id"], repeat) in done:
                    continue
                if (max_usd and spent >= max_usd) or failures >= MAX_FAILURES_IN_A_ROW:
                    return score(out)
                system, user = system_prompt(case), user_message(case)
                row = {"id": case["id"], "repeat": repeat, "system": system, "user": user, "error": None, "usd": 0.0}
                fatal = False
                start = time.perf_counter()
                try:
                    row["answer"] = provider.complete(case, system, user)
                    row["usd"] = cost(provider.model, row["answer"]["input_tokens"], row["answer"]["output_tokens"])
                    failures = 0
                except RequestFailed as err:  # recorded; the run goes on unless nothing can work
                    row["error"], fatal = str(err)[:300], err.fatal
                    failures += 1
                row["ms"] = round((time.perf_counter() - start) * 1000)
                spent += row["usd"]
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                if fatal:
                    return score(out)
    return score(out)


def score(folder: Path, current: list[dict] | None = None) -> dict:
    """Scores the stored answers of a run. Safe to repeat after a check or a case has changed.

    The latest version of a case is used when the model would still see exactly the same text.
    So a review, or one more accepted form, needs no new answers. Otherwise the version from
    the time of the run is kept and the case is listed in changed_cases.
    """
    manifest = read_json(folder / "manifest.json")
    latest = {c["id"]: c for c in (load() if current is None else current)}
    answers = {(r["id"], r["repeat"]): r for r in read_lines(folder / "raw.jsonl")}  # a later try wins
    cases, changed = [], []
    for old in read_json(folder / "cases.json"):
        new = latest.get(old["id"])
        same = new and (system_prompt(new), user_message(new)) == (system_prompt(old), user_message(old))
        cases.append(new if same else old)
        if not same:
            changed.append(old["id"])
    by_id = {c["id"]: c for c in cases}
    rows = []
    for (case_id, repeat), r in sorted(answers.items()):
        head = {"id": case_id, "repeat": repeat}
        rows.append(head | ({"error": r["error"]} if r["error"] else grade(by_id[case_id], r["answer"]["text"], r["system"])))
    _write_lines(folder / "scores.jsonl", rows)
    ok = [r for r in answers.values() if not r["error"]]
    summary = manifest | {
        "scored_digest": digest(cases),
        "changed_cases": changed,
        "unreviewed_cases": unreviewed(cases),
        "expected_answers": len(cases) * manifest["repeats"],
        "answers": len(ok),
        "errors": len(answers) - len(ok),
        "usd": round(sum(r["usd"] for r in read_lines(folder / "raw.jsonl")), 4),
        "median_ms": round(median(r["ms"] for r in ok)) if ok else None,
        "reviewed": summarize([c for c in cases if c["review"]["status"] == "reviewed"], rows),
        "drafts": summarize([c for c in cases if c["review"]["status"] != "reviewed"], rows),
    }
    _write_json(folder / "scored_cases.json", cases)
    _write_json(folder / "summary.json", summary)
    return summary


def case_scores(rows: list[dict]) -> dict[str, float]:
    """Mean pass rate per case over its repeats."""
    seen = defaultdict(list)
    for r in rows:
        if not r.get("error"):
            seen[r["id"]].append(r["passed"])
    return {k: sum(v) / len(v) for k, v in seen.items()}


def group_of(cases: list[dict]) -> dict[str, str]:
    return {c["id"]: c.get("group", c["id"]) for c in cases}


def summarize(cases: list[dict], rows: list[dict]) -> dict:
    groups = group_of(cases)
    rows = [r for r in rows if r["id"] in groups]
    scores = case_scores(rows)

    def rate(ids: list[str]) -> dict:
        done = [i for i in ids if i in scores]
        value = sum(scores[i] for i in done) / len(done) if done else None
        n = len({groups[i] for i in done})
        return {"rate": value, "ci95": wilson(value or 0.0, n), "cases": len(done), "groups": n}

    checks = {}
    for name in CHECKS:
        got = [r["checks"][name] for r in rows if name in r.get("checks", {})]
        checks[name] = {"passed": sum(x is None for x in got), "of": len(got)}
    categories = dict.fromkeys(c["category"] for c in cases)
    return {
        "overall": rate(list(groups)),
        "categories": {k: rate([c["id"] for c in cases if c["category"] == k]) for k in categories},
        "checks": checks,
    }


def compare(first: Path, second: Path, level: float = 0.95, status: str = "reviewed") -> dict:
    """Paired difference in pass rate over reviewed (or draft) cases: second minus first."""
    a, b = (read_json(p / "summary.json") for p in (first, second))
    for s in (a, b):
        if s["errors"] or s["answers"] != s["expected_answers"]:
            raise ValueError(f"{s['model']}: the run is incomplete")
    for key in ("scored_digest", "prompt_digest", "repeats"):
        if a[key] != b[key]:
            raise ValueError(f"the runs differ in {key}")
    cases = [c for c in read_json(first / "scored_cases.json") if (c["review"]["status"] == "reviewed") == (status == "reviewed")]
    if not cases:
        raise ValueError(f"no {status} cases in the runs")
    groups = group_of(cases)
    x, y = ({k: v for k, v in case_scores(read_lines(p / "scores.jsonl")).items() if k in groups} for p in (first, second))
    diff, low, high = paired_difference(x, y, groups, level)
    return {"first": a["model"], "second": b["model"], "difference": diff, "low": low, "high": high, "level": level}


def pct(r: dict) -> str:
    if r["rate"] is None:
        return "no answers"
    return f"{r['rate']:.0%} ({r['ci95'][0]:.0%} to {r['ci95'][1]:.0%})"


# Under this number of checked cases a report warns that it cannot rank models.
FEW_CASES = 30


def _tables(runs: list[dict], part: str) -> list[str]:
    names = [s["model"] for s in runs]
    head = ["| | " + " | ".join(names) + " |", "| --- |" + " --- |" * len(names)]
    n = runs[0][part]["overall"]["cases"]
    out = [*head, f"| All checks passed, {n} cases | " + " | ".join(pct(s[part]["overall"]) for s in runs) + " |"]
    for k in runs[0][part]["categories"]:
        rates = [s[part]["categories"][k] for s in runs]
        out.append(f"| `{k}`, {rates[0]['cases']} cases | " + " | ".join(map(pct, rates)) + " |")
    out += ["", "Answers that passed each check:", "", *head]
    for k in CHECKS:
        out.append(f"| `{k}` | " + " | ".join("{passed}/{of}".format(**s[part]["checks"][k]) for s in runs) + " |")
    return out


def report(folders: list[Path]) -> str:
    """Markdown with reviewed cases first and drafts kept apart."""
    runs = [read_json(f / "summary.json") for f in folders]
    if len({s["scored_digest"] for s in runs}) > 1:
        raise ValueError("the runs do not have the same cases")
    out = ["# Automatic checks", ""]
    if any(s["model"].startswith("fake") for s in runs):
        out += ["**Offline fakes: these numbers test the pipeline, not a model.**", ""]
    out += ["Pass rates with 95% intervals. They do not show that the Kyrgyz is good: only human ratings can.", ""]
    out += ["## Cases checked by a person", ""]
    checked = runs[0]["reviewed"]["overall"]["cases"]
    if checked:
        if checked < FEW_CASES:
            out += [f"**Only {checked} cases: too few to rank the models.** The numbers can change a lot as more cases are checked.", ""]
        out += _tables(runs, "reviewed")
        pairs = list(combinations(folders, 2))
        if pairs:
            level = 1 - 0.05 / len(pairs)
            out += ["", f"Differences on the same cases ({level:.1%} intervals, widened for {len(pairs)} comparison(s)):", ""]
            for a, b in pairs:
                try:
                    d = compare(a, b, level)
                except ValueError as err:
                    out.append(f"- Not compared: {err}")
                    continue
                verdict = "separated" if d["low"] > 0 or d["high"] < 0 else "not separated"
                out.append(
                    f"- {d['second']} minus {d['first']}: {100 * d['difference']:+.0f} points "
                    f"({100 * d['low']:+.0f} to {100 * d['high']:+.0f}), {verdict}"
                )
    else:
        out.append("None yet.")
    if runs[0]["drafts"]["overall"]["cases"]:
        out += ["", "## Drafts, not checked by a Kyrgyz speaker", ""]
        out += ["A failure here can be a mistake in the case. Do not quote these numbers as results.", ""]
        out += _tables(runs, "drafts")
    out += ["", "## Runs", "", "| Model | Started | Answers | Errors | Cost | Median time | Commit |", "| --- |" + " --- |" * 6]
    for s in runs:
        ms = "" if s["median_ms"] is None else f"{s['median_ms'] / 1000:.1f} s"
        out.append(
            f"| {s['model']} | {s['started']} | {s['answers']}/{s['expected_answers']} | {s['errors']} "
            f"| ${s['usd']:.2f} | {ms} | `{s['commit']}` |"
        )
    return "\n".join(out) + "\n"
