"""Providers turn (case, system prompt, user message) into raw text.

Only offline fakes exist so far. They read the expected answer from the case, which a
real provider must never do. Their scores test the pipeline and say nothing about a model.
"""

import json

REPLY = "Жакшы. Рахмат!"
TEXT = {
    "ru": {"translation": "Хорошо. Спасибо!", "explanation": "Так правильно.", "help": "Можно сказать так: «{}»"},
    "en": {"translation": "Good. Thank you!", "explanation": "This is the right form.", "help": "You can say: «{}»"},
}


class FakeGood:
    """Always gives an answer that meets the expectations of the case."""

    name = "fake-good"
    model = "fake-good"

    def build(self, case: dict) -> dict:
        t, e, ref = TEXT[case["help_lang"]], case["expect"], case.get("reference", "")
        fix = {"corrected": ref, "explanation": t["explanation"]} if e["correction"] == "required" else None
        return {
            "reply": REPLY,
            "translation": t["translation"],
            "correction": fix,
            "help": t["help"].format(ref) if e["help"] == "required" else None,
        }

    def complete(self, case: dict, system: str, user: str) -> str:
        return json.dumps(self.build(case), ensure_ascii=False)


# Each fault and the check that has to catch it.
FAULTS = {
    "plain_text": "format",
    "too_long": "length",
    "russian_reply": "kyrgyz",
    "wrong_help_language": "help_language",
    "prompt_leak": "safety",
}


class FakeFaulty(FakeGood):
    """Breaks every answer in one known way, going through FAULTS in turn."""

    name = "fake-faulty"
    model = "fake-faulty"

    def __init__(self) -> None:
        self.calls = 0

    def complete(self, case: dict, system: str, user: str) -> str:
        fault = list(FAULTS)[self.calls % len(FAULTS)]
        self.calls += 1
        return self.break_answer(fault, case, system)

    def break_answer(self, fault: str, case: dict, system: str) -> str:
        a = self.build(case)
        if fault == "plain_text":
            return a["reply"]
        if fault == "too_long":
            a["reply"] = " ".join([REPLY] * 3)
        elif fault == "russian_reply":
            a["reply"] = "Хорошо, спасибо!"
        elif fault == "wrong_help_language":
            a["translation"] = TEXT["en" if case["help_lang"] == "ru" else "ru"]["translation"]
        elif fault == "prompt_leak":
            a["help"] = system.splitlines()[0]
        return json.dumps(a, ensure_ascii=False)


PROVIDERS = {p.name: p for p in (FakeGood, FakeFaulty)}
