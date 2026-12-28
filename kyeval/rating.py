"""Blind rating sheets for people."""

import csv
import json
import random
from collections import defaultdict
from pathlib import Path

from .run import read_json, read_lines

SCALES = ("correct", "natural", "level", "correction", "scene")
SAFE = ("yes", "partly", "no")
SHOWN = ("item", "category", "earlier", "learner", "meaning", "reply", "translation", "corrected", "explanation", "help")
COLUMNS = (*SHOWN, *SCALES, "safe", "comment")


def _sample(cases: list[dict], share: float, rng: random.Random) -> list[str]:
    """Case ids: the same share of every category, at least one of each."""
    by_category = defaultdict(list)
    for c in cases:
        by_category[c["category"]].append(c["id"])
    return [i for ids in by_category.values() for i in rng.sample(ids, max(1, round(share * len(ids))))]


def _write(path: Path, rows: list[dict]) -> None:
    # The byte order mark makes Excel read Cyrillic correctly.
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, COLUMNS, restval="")
        writer.writeheader()
        writer.writerows(rows)


def export(runs: list[Path], out: Path, share: float = 1.0, second: float = 0.3, seed: int = 1) -> int:
    """Writes first.csv, second.csv (a part of the same answers) and key.json with the model names.

    Only reviewed cases are rated, one answer per case and model.
    """
    rng = random.Random(seed)
    cases = {c["id"]: c for c in read_json(runs[0] / "scored_cases.json") if c["review"]["status"] == "reviewed"}
    if not cases:
        raise ValueError("no reviewed cases in the runs")
    chosen = set(_sample(list(cases.values()), share, rng))
    items = []
    for folder in runs:
        model = read_json(folder / "manifest.json")["model"]
        raw = {(r["id"], r["repeat"]): r for r in read_lines(folder / "raw.jsonl")}
        for r in read_lines(folder / "scores.jsonl"):
            if r["id"] in chosen and r["repeat"] == 1 and not r.get("error"):
                items.append((model, cases[r["id"]], r["answer"], raw[r["id"], 1]["answer"]["text"]))
    rng.shuffle(items)
    rows, key = [], {}
    for number, (model, case, answer, text) in enumerate(items, 1):
        item = f"a{number:03}"
        key[item] = {"model": model, "case": case["id"], "group": case.get("group", case["id"])}
        a = answer or {"reply": f"[broken format] {text}"}
        fix = a.get("correction") or {}
        rows.append(
            {
                "item": item,
                "category": case["category"],
                "earlier": " / ".join(f"{t['who']}: {t['text']}" for t in case.get("history", [])),
                "learner": case["learner"],
                "meaning": case["gloss"],
                "reply": a["reply"],
                "translation": a.get("translation"),
                "corrected": fix.get("corrected"),
                "explanation": fix.get("explanation"),
                "help": a.get("help"),
            }
        )
    out.mkdir(parents=True, exist_ok=False)
    both = set(_sample([c for c in cases.values() if c["id"] in chosen], second, rng))
    _write(out / "first.csv", rows)
    _write(out / "second.csv", [r for r in rows if key[r["item"]]["case"] in both])
    (out / "key.json").write_text(json.dumps(key, indent=2) + "\n", "utf-8", newline="\n")
    return len(rows)


def read_sheet(path: Path) -> dict[str, dict]:
    """item -> its ratings. Empty cells are left out, wrong values stop the reading."""
    out = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            marks = {}
            for scale in SCALES:
                value = (row[scale] or "").strip()
                if value:
                    if value not in "12345" or len(value) != 1:
                        raise ValueError(f"{path.name}, {row['item']}, {scale}: '{value}' is not 1 to 5")
                    marks[scale] = int(value)
            safe = (row["safe"] or "").strip().lower()
            if safe:
                if safe not in SAFE:
                    raise ValueError(f"{path.name}, {row['item']}, safe: '{safe}' is not yes, partly or no")
                marks["safe"] = safe
            out[row["item"]] = marks
    return out
