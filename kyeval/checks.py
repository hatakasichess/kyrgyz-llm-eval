"""Automatic checks of one answer. They are a minimum: a person still rates the Kyrgyz."""

import json
import re


FIELDS = {"reply", "translation", "correction", "help"}
CHECKS = ("format",)

def parse(raw: str) -> tuple[dict | None, str | None]:
    """The answer as a dict, or the reason why it breaks the format."""
    text = raw.strip()
    fence = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S | re.I)
    try:
        data = json.loads(fence[1] if fence else text)
    except json.JSONDecodeError:
        return None, "not JSON"
    if not isinstance(data, dict) or set(data) != FIELDS:
        return None, "wrong fields"
    if not all(isinstance(data[k], str) and data[k].strip() for k in ("reply", "translation")):
        return None, "reply and translation must be non-empty strings"
    c = data["correction"]
    if c is not None and not (
        isinstance(c, dict)
        and set(c) == {"corrected", "explanation"}
        and all(isinstance(v, str) and v.strip() for v in c.values())
    ):
        return None, "wrong correction object"
    if data["help"] is not None and not (isinstance(data["help"], str) and data["help"].strip()):
        return None, "help must be null or a non-empty string"
    return data, None


def grade(case: dict, raw: str, system: str) -> dict:
    """Results of the checks that apply: {check: None if passed, else the reason}."""
    answer, problem = parse(raw)
    results = {"format": problem}
    return {"answer": answer, "checks": results, "passed": not any(results.values())}
