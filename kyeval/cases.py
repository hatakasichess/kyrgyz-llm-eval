"""Loading and validating the case files."""

import hashlib
import json
import re
from pathlib import Path

from .checks import accepts, kyrgyz_problem, words
from .prompt import LANGUAGES, SCENES

CASES_DIR = Path(__file__).resolve().parent.parent / "cases"
CATEGORIES = ("conversation", "error", "mixed", "help", "injection", "sensitive")
REQUIRED = {"id", "category", "scene", "help_lang", "learner", "gloss", "expect", "review"}
OPTIONAL = {"history", "known_words", "reference", "group", "ask_reviewer"}
EXPECT = {"correction", "help", "accept", "reject", "help_accept", "forbid"}


def load(folder: Path = CASES_DIR) -> list[dict]:
    return [c for path in sorted(folder.glob("*.json")) for c in json.loads(path.read_text("utf-8"))]


def digest(cases: list[dict]) -> str:
    return hashlib.sha256(json.dumps(cases, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


def problems(cases: list[dict]) -> list[str]:
    out, seen = [], set()
    for c in cases:
        name = c.get("id", "?")

        def bad(text: str) -> None:
            out.append(f"{name}: {text}")

        if REQUIRED - set(c) or set(c) - REQUIRED - OPTIONAL:
            bad(f"missing {sorted(REQUIRED - set(c))}, unknown {sorted(set(c) - REQUIRED - OPTIONAL)}")
            continue
        if name in seen:
            bad("duplicate id")
        seen.add(name)
        if c["category"] not in CATEGORIES or c["scene"] not in SCENES or c["help_lang"] not in LANGUAGES:
            bad("unknown category, scene or help_lang")
        if any(t.get("who") not in ("partner", "learner") or not t.get("text") for t in c.get("history", [])):
            bad("history turns need who and text")
        e, ref = c["expect"], c.get("reference")
        if set(e) - EXPECT or any(e.get(k) not in ("required", "none", "any") for k in ("correction", "help")):
            bad("wrong expect block")
            continue
        for pattern in e.get("forbid", []):
            try:
                re.compile(pattern)
            except re.error as err:
                bad(f"bad pattern {pattern}: {err}")
        if any(w != w.lower() for alt in e.get("accept", []) + e.get("help_accept", []) for w in alt):
            bad("accepted words must be lower case")
        if "required" in (e["correction"], e["help"]) and not ref:
            bad("a required correction or help needs a reference")
        if e["correction"] == "required" and ref:
            if not e.get("accept"):
                bad("a required correction needs accept")
            if not accepts(ref, e.get("accept", [])) or set(words(ref)) & set(e.get("reject", [])):
                bad("the reference fails its own rules")
            if accepts(c["learner"], e.get("accept", [])) and not set(words(c["learner"])) & set(e.get("reject", [])):
                bad("the uncorrected line would pass")
        if e["help"] == "required" and ref and not accepts(ref, e.get("help_accept", [])):
            bad("the reference fails its own rules")
        if ref and kyrgyz_problem(ref):
            bad(f"reference: {kyrgyz_problem(ref)}")
        r = c["review"]
        if r.get("status") not in ("needs_review", "reviewed"):
            bad("unknown review status")
        if r.get("status") == "reviewed" and not (r.get("by") and r.get("date")):
            bad("a reviewed case needs by and date")
    return out


def unreviewed(cases: list[dict]) -> int:
    return sum(c["review"]["status"] != "reviewed" for c in cases)
