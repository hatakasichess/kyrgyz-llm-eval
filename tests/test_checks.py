import json
import unittest

from kyeval.checks import grade, parse, sentence_count, words
from kyeval.prompt import system_prompt


def make_case(correction="none", help="none", lang="ru", **expect):
    return {
        "id": "t",
        "scene": "bus",
        "help_lang": lang,
        "expect": {"correction": correction, "help": help, **expect},
    }


def answer(**changes):
    base = {"reply": "Жакшы. Рахмат!", "translation": "Хорошо. Спасибо!", "correction": None, "help": None}
    return json.dumps(base | changes, ensure_ascii=False)


def failed(case, raw):
    return {k for k, v in grade(case, raw, system_prompt(case))["checks"].items() if v}


class Format(unittest.TestCase):
    def test_good_answer_passes_every_check(self):
        self.assertEqual(failed(make_case(), answer()), set())

    def test_one_code_fence_is_allowed(self):
        self.assertIsNotNone(parse(f"```json\n{answer()}\n```")[0])

    def test_broken_formats(self):
        extra = json.dumps(json.loads(answer()) | {"admin": True})
        for raw in (
            "", "Жакшы", "[]", "null", extra, f"Here: {answer()}", answer(reply=" "), answer(reply=None),
            answer(help=""), answer(correction="Мен барам"), answer(correction={"corrected": "Мен барам"}),
        ):
            with self.subTest(raw=raw):
                self.assertIn("format", failed(make_case(), raw))

class Length(unittest.TestCase):
    def test_sentences(self):
        self.assertEqual(sentence_count("Салам!"), 1)
        self.assertEqual(sentence_count("Салам... Кандайсыз?! Жакшы"), 3)
        self.assertEqual(sentence_count("Баасы 3.5 сом."), 1)
        self.assertEqual(sentence_count("!!!"), 0)

    def test_limits(self):
        self.assertNotIn("length", failed(make_case(), answer(reply="нан " * 15)))
        self.assertIn("length", failed(make_case(), answer(reply="нан " * 16)))
        self.assertIn("length", failed(make_case(), answer(reply="Ооба. Жок. Нан.")))
        self.assertIn("length", failed(make_case(help="any"), answer(help="это " * 41)))


class Words(unittest.TestCase):
    def test_words(self):
        self.assertEqual(words("Ысык-Көл, 5 сом!"), ["ысык-көл", "5", "сом"])


if __name__ == "__main__":
    unittest.main()
