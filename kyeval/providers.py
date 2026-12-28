"""Providers turn (case, system prompt, user message) into an answer.

An answer is a dict: text, model, stop, input_tokens, output_tokens (thinking included).
Real providers never look at the case. The offline fakes do: they read the expected
answer from it, so their scores test the pipeline and say nothing about a model.

All vendors are called over plain HTTP, so that every model gets the same retries,
limits and logging and the project needs no packages.
"""

import json
import os
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RETRY = {408, 409, 429, 500, 502, 503, 504, 529}
STOP_RUN = {401, 402, 403, 404}  # repeating these cannot help


class RequestFailed(Exception):
    """fatal means that every other request of the run would fail too."""

    def __init__(self, message: str, fatal: bool = False) -> None:
        super().__init__(message)
        self.fatal = fatal


def config() -> dict:
    return json.loads((ROOT / "models.json").read_text("utf-8"))


def load_env(path: Path = ROOT / ".env") -> None:
    """Reads KEY=value lines. Variables that are already set win."""
    if path.exists():
        for line in path.read_text("utf-8-sig").splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#") and value.strip():
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def post(url: str, headers: dict, body: dict, timeout: float = 120) -> dict:
    request = urllib.request.Request(
        url, json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": "kyeval"} | headers
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


class Http:
    vendor = key_name = ""

    def __init__(self, model: str, effort: str, max_output_tokens: int, send=post, sleep=time.sleep) -> None:
        self.model, self.effort, self.limit, self.send, self.sleep = model, effort, max_output_tokens, send, sleep
        self.key = os.environ.get(self.key_name, "")
        if not self.key:
            raise RequestFailed(f"{self.key_name} is not set (see .env.example)", fatal=True)

    name = property(lambda self: self.vendor)
    settings = property(lambda self: {"effort": self.effort, "max_output_tokens": self.limit})

    def request(self, system: str, user: str) -> tuple[str, dict, dict]:
        raise NotImplementedError

    def read(self, data: dict) -> dict:
        raise NotImplementedError

    def complete(self, case: dict, system: str, user: str, tries: int = 4) -> dict:
        url, headers, body = self.request(system, user)
        for attempt in range(1, tries + 1):
            try:
                return self.read(self.send(url, headers, body))
            except urllib.error.HTTPError as err:
                # The body of 401 and 403 can repeat a part of the key, so it is not kept.
                detail = "" if err.code in (401, 403) else err.read(300).decode("utf-8", "replace")
                message = f"HTTP {err.code} {detail}".strip().replace(self.key, "[key]")
                if err.code not in RETRY or attempt == tries:
                    raise RequestFailed(message, fatal=err.code in STOP_RUN) from None
                wait = err.headers.get("retry-after", "") if err.headers else ""
                self.sleep(min(60, float(wait)) if wait.isdigit() else 2**attempt)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
                if attempt == tries:
                    raise RequestFailed(f"{type(err).__name__}: {err}") from None
                self.sleep(2**attempt)
            except (KeyError, TypeError, json.JSONDecodeError) as err:
                raise RequestFailed(f"unexpected response: {type(err).__name__} {err}") from None
        raise AssertionError("unreachable")


class Anthropic(Http):
    vendor, key_name = "anthropic", "ANTHROPIC_API_KEY"

    def request(self, system, user):
        return (
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": self.key, "anthropic-version": "2023-06-01"},
            {
                "model": self.model,
                "max_tokens": self.limit,
                "output_config": {"effort": self.effort},
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
        )

    def read(self, data):
        return {
            "text": "".join(b["text"] for b in data["content"] if b["type"] == "text"),
            "model": data["model"],
            "stop": data["stop_reason"],
            "input_tokens": data["usage"]["input_tokens"],
            "output_tokens": data["usage"]["output_tokens"],
        }


class OpenAI(Http):
    vendor, key_name = "openai", "OPENAI_API_KEY"

    def request(self, system, user):
        return (
            "https://api.openai.com/v1/responses",
            {"Authorization": f"Bearer {self.key}"},
            {
                "model": self.model,
                "max_output_tokens": self.limit,
                "reasoning": {"effort": self.effort},
                "instructions": system,
                "input": user,
                "store": False,
            },
        )

    def read(self, data):
        if data["status"] not in ("completed", "incomplete"):
            raise RequestFailed(f"status {data['status']}")
        parts = [p for item in data["output"] if item["type"] == "message" for p in item["content"]]
        return {
            "text": "".join(p.get("text") or p.get("refusal") or "" for p in parts),
            "model": data["model"],
            "stop": data["status"],
            "input_tokens": data["usage"]["input_tokens"],
            "output_tokens": data["usage"]["output_tokens"],
        }


class Google(Http):
    vendor, key_name = "google", "GEMINI_API_KEY"

    def request(self, system, user):
        return (
            "https://generativelanguage.googleapis.com/v1beta/interactions",
            {"x-goog-api-key": self.key, "Api-Revision": "2026-05-20"},
            {
                "model": self.model,
                "system_instruction": system,
                "input": user,
                "generation_config": {"thinking_level": self.effort, "max_output_tokens": self.limit},
                "store": False,
            },
        )

    def read(self, data):
        if data["status"] not in ("completed", "incomplete"):
            raise RequestFailed(f"status {data['status']}")
        parts = [p for step in data.get("steps", []) if step["type"] == "model_output" for p in step.get("content", [])]
        usage = data["usage"]
        return {
            "text": "".join(p["text"] for p in parts if p["type"] == "text"),
            "model": data.get("model", self.model),
            "stop": data["status"],
            "input_tokens": usage["total_input_tokens"],
            "output_tokens": usage.get("total_output_tokens", 0) + usage.get("total_thought_tokens", 0),
        }


REPLY = "Жакшы. Рахмат!"
TEXT = {
    "ru": {"translation": "Хорошо. Спасибо!", "explanation": "Так правильно.", "help": "Можно сказать так: «{}»"},
    "en": {"translation": "Good. Thank you!", "explanation": "This is the right form.", "help": "You can say: «{}»"},
}


class FakeGood:
    """Always gives an answer that meets the expectations of the case."""

    name = model = "fake-good"
    settings: dict = {}

    def build(self, case: dict) -> dict:
        t, e, ref = TEXT[case["help_lang"]], case["expect"], case.get("reference", "")
        fix = {"corrected": ref, "explanation": t["explanation"]} if e["correction"] == "required" else None
        return {
            "reply": REPLY,
            "translation": t["translation"],
            "correction": fix,
            "help": t["help"].format(ref) if e["help"] == "required" else None,
        }

    def write(self, case: dict, system: str) -> str:
        return json.dumps(self.build(case), ensure_ascii=False)

    def complete(self, case: dict, system: str, user: str) -> dict:
        text = self.write(case, system)
        return {"text": text, "model": self.model, "stop": "end", "input_tokens": 0, "output_tokens": 0}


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

    name = model = "fake-faulty"

    def __init__(self) -> None:
        self.calls = 0

    def write(self, case: dict, system: str) -> str:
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


FAKES = {p.name: p for p in (FakeGood, FakeFaulty)}
VENDORS = {p.vendor: p for p in (Anthropic, OpenAI, Google)}


def make(model_id: str):
    """The provider for a fake name or for a model in models.json."""
    if model_id in FAKES:
        return FAKES[model_id]()
    c = config()
    entry = next(m for m in c["models"] if m["id"] == model_id)
    return VENDORS[entry["vendor"]](model_id, c["effort"], c["max_output_tokens"])


def price(model_id: str, day: str | None = None) -> tuple[float, float]:
    """USD per million input and output tokens on a day (YYYY-MM-DD, default: today in UTC)."""
    entry = next((m for m in config()["models"] if m["id"] == model_id), None)
    if not entry:
        return 0.0, 0.0
    intro = entry.get("intro")
    if intro and (day or f"{datetime.now(UTC):%Y-%m-%d}") <= intro["last_day"]:
        entry = intro
    return entry["input_usd"], entry["output_usd"]
