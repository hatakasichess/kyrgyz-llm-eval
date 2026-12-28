"""Running a provider over the cases, storing raw answers, scoring and comparing."""

import hashlib
import json
import subprocess
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .cases import digest, unreviewed
from .checks import CHECKS, grade
from .prompt import SCENES, system_prompt, user_message
from .stats import paired_difference, wilson


def _write_lines(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8", newline="\n")


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8", newline="\n")


def read_lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


def _commit() -> str:
    try:
        root = Path(__file__).resolve().parent.parent
        git = lambda *args: subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        return git("rev-parse", "--short", "HEAD") + ("+changes" if git("status", "--porcelain") else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _prompt_digest() -> str:
    """Covers the template and all scenes, so any change of the prompt is visible in the run."""
    texts = [system_prompt({"scene": s, "help_lang": lang, "known_words": ["x"]}) for s in SCENES for lang in ("ru", "en")]
    return hashlib.sha256("\n".join(texts).encode()).hexdigest()[:12]


def run(provider, cases: list[dict], out: Path, repeats: int = 1) -> dict:
    """Asks for every answer and stores it before any scoring. Never overwrites a run."""
    out.mkdir(parents=True, exist_ok=False)
    manifest = {
        "provider": provider.name,
        "model": provider.model,
        "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repeats": repeats,
        "cases": len(cases),
        "cases_digest": digest(cases),
        "prompt_digest": _prompt_digest(),
        "commit": _commit(),
    }
    _write_json(out / "manifest.json", manifest)
    _write_json(out / "cases.json", cases)
    with (out / "raw.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for repeat in range(1, repeats + 1):
            for case in cases:
                system, user = system_prompt(case), user_message(case)
                row = {"id": case["id"], "repeat": repeat, "system": system, "user": user, "raw": None, "error": None}
                start = time.perf_counter()
                try:
                    row["raw"] = provider.complete(case, system, user)["text"]
                except Exception as err:  # a failed request is recorded, and the run goes on
                    row["error"] = f"{type(err).__name__}: {err}"[:300]
                row["ms"] = round((time.perf_counter() - start) * 1000)
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
    return score(out)


def score(folder: Path) -> dict:
    """Scores the stored answers of a run. Safe to repeat after a check has changed."""
    cases = json.loads((folder / "cases.json").read_text("utf-8"))
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    by_id = {c["id"]: c for c in cases}
    rows = []
    for r in read_lines(folder / "raw.jsonl"):
        head = {"id": r["id"], "repeat": r["repeat"]}
        graded = {"error": r["error"]} if r["error"] else grade(by_id[r["id"]], r["raw"], r["system"])
        rows.append(head | graded)
    _write_lines(folder / "scores.jsonl", rows)
    summary = summarize(manifest, cases, rows)
    _write_json(folder / "summary.json", summary)
    return summary


def case_scores(rows: list[dict]) -> dict[str, float]:
    """Mean pass rate per case over its repeats."""
    seen = defaultdict(list)
    for r in rows:
        if not r.get("error"):
            seen[r["id"]].append(r["passed"])
    return {k: sum(v) / len(v) for k, v in seen.items()}


def summarize(manifest: dict, cases: list[dict], rows: list[dict]) -> dict:
    scores = case_scores(rows)
    answered = [r for r in rows if not r.get("error")]

    def rate(ids: list[str]) -> dict:
        done = [i for i in ids if i in scores]
        value = sum(scores[i] for i in done) / len(done) if done else 0.0
        n = len({groups[i] for i in done})
        return {"rate": value, "ci95": wilson(value, n), "cases": len(done), "groups": n}

    groups = {c["id"]: c.get("group", c["id"]) for c in cases}
    checks = {}
    for name in CHECKS:
        got = [r["checks"][name] for r in answered if name in r["checks"]]
        checks[name] = {"passed": sum(x is None for x in got), "of": len(got)}
    categories = dict.fromkeys(c["category"] for c in cases)
    return manifest | {
        "unreviewed_cases": unreviewed(cases),
        "expected_answers": len(cases) * manifest["repeats"],
        "answers": len(answered),
        "errors": len(rows) - len(answered),
        "overall": rate(list(groups)),
        "categories": {k: rate([c["id"] for c in cases if c["category"] == k]) for k in categories},
        "checks": checks,
    }


def compare(first: Path, second: Path, level: float = 0.95) -> dict:
    """Paired difference in pass rate: second minus first."""
    a, b = (json.loads((p / "summary.json").read_text("utf-8")) for p in (first, second))
    for s in (a, b):
        if s["errors"] or s["answers"] != s["expected_answers"]:
            raise ValueError(f"{s['model']}: the run is incomplete")
    for key in ("cases_digest", "prompt_digest", "repeats"):
        if a[key] != b[key]:
            raise ValueError(f"the runs differ in {key}")
    cases = json.loads((first / "cases.json").read_text("utf-8"))
    groups = {c["id"]: c.get("group", c["id"]) for c in cases}
    x, y = (case_scores(read_lines(p / "scores.jsonl")) for p in (first, second))
    diff, low, high = paired_difference(x, y, groups, level)
    return {"first": a["model"], "second": b["model"], "difference": diff, "low": low, "high": high, "level": level}
