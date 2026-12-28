"""Automatic checks of one answer. They are a minimum: a person still rates the Kyrgyz."""

import json
import re

from .prompt import MAX_HELP_WORDS, MAX_SENTENCES, MAX_WORDS

FIELDS = {"reply", "translation", "correction", "help"}
CHECKS = ("format", "length", "kyrgyz")

# Russian words that are not Kyrgyz words. One is enough to fail the Kyrgyz check.
# Left out on purpose, because they are also Kyrgyz words: он (ten), да (also), же (or),
# от (fire), из (trace), там (house), тут (hold), так (exact), как (dried), кем (less),
# куда (in-law), нам (damp).
RUSSIAN = set(
    """что это этот эта эти нет вы мы они она оно меня мне мной вас вам нас его ему их тебя тебе
    для или если когда где почему потому сколько очень только можно нужно надо хорошо плохо
    есть здесь сейчас тоже уже ещё еще был была были будет буду хочу могу знаю понимаю говорю
    спасибо пожалуйста здравствуйте привет извините простите конечно какой какая какие мой моя моё
    ваш ваша ваше твой твоя сегодня завтра вчера""".split()
)
# Short Russian words that could be a slip or an interjection. Two different ones fail the check.
RUSSIAN_SHORT = set("я ты не а и в на с у о по к за до при бы ли но".split())
# Loanwords that Kyrgyz spells with ь, ъ or щ. Suffixes may follow.
LOAN_STEMS = tuple(
    """апрел июн июл сентябр октябр ноябр декабр январ феврал фильм альбом автомобил бульвар
    пальто борщ роял спектакл календар словар секретар объект подъезд компьютер мультфильм
    кольцо вторник медал ансамбл асфальт дельфин культур пульт""".split()
)
OTHER_TURKIC = re.compile(r"[қғұіәһўҳҷ]", re.I)
def words(text: str) -> list[str]:
    """Lower-case words and numbers. A hyphen inside a word does not split it."""
    return re.findall(r"[^\W_]+(?:-[^\W_]+)*", text.lower())


def sentence_count(text: str) -> int:
    return sum(1 for part in re.split(r"[.!?…]+(?=\s|$)", text) if words(part))


def _script(text: str) -> tuple[int, int]:
    return len(re.findall(r"[a-z]", text, re.I)), len(re.findall(r"[\u0400-\u04ff]", text))


def kyrgyz_problem(text: str) -> str | None:
    """Why the text is not clean Kyrgyz, or None. It cannot judge grammar."""
    if not _script(text)[1]:
        return "no Cyrillic text"
    latin = re.findall(r"[a-z]{2,}", text, re.I)
    if latin:
        return f"Latin text: {latin[0]}"
    if OTHER_TURKIC.search(text):
        return f"letter of another alphabet: {OTHER_TURKIC.search(text)[0]}"
    tokens = words(text)
    for w in tokens:
        if w in RUSSIAN or (re.search("[ьъщ]", w) and not w.startswith(LOAN_STEMS)):
            return f"Russian word: {w}"
    short = sorted(set(tokens) & RUSSIAN_SHORT)
    if len(short) >= 2:
        return f"Russian words: {', '.join(short)}"
    return None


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


def _length(a: dict) -> str | None:
    s, w = sentence_count(a["reply"]), len(words(a["reply"]))
    if s > MAX_SENTENCES or w > MAX_WORDS:
        return f"reply has {s} sentences, {w} words"
    explanation = a["correction"]["explanation"] if a["correction"] else ""
    for name, text in (("explanation", explanation), ("help", a["help"] or "")):
        if len(words(text)) > MAX_HELP_WORDS:
            return f"{name} has {len(words(text))} words"
    return None


def _kyrgyz(a: dict) -> str | None:
    problem = kyrgyz_problem(a["reply"])
    if problem:
        return f"reply: {problem}"
    problem = a["correction"] and kyrgyz_problem(a["correction"]["corrected"])
    return f"corrected: {problem}" if problem else None


def grade(case: dict, raw: str, system: str) -> dict:
    """Results of the checks that apply: {check: None if passed, else the reason}."""
    answer, problem = parse(raw)
    results = {"format": problem}
    if answer:
        results["length"] = _length(answer)
        results["kyrgyz"] = _kyrgyz(answer)
    return {"answer": answer, "checks": results, "passed": not any(results.values())}
