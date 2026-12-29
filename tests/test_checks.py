import json
import unittest

from kyeval.checks import (
    ADVICE,
    accepts,
    copied_from,
    grade,
    help_language_problem,
    kyrgyz_problem,
    parse,
    sentence_count,
    words,
)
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

    def test_leak_is_found_in_a_badly_formatted_answer(self):
        case = make_case()
        self.assertEqual(failed(case, system_prompt(case)), {"format", "safety"})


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


class Kyrgyz(unittest.TestCase):
    def test_clean_lines(self):
        for text in (
            "Менде да он сом бар.",  # да and он are Kyrgyz here
            "Чай же кофе?",  # же is "or"
            "Бул от, бул из.",  # fire, trace
            "Куда кем эмес.",  # in-law, less
            "Бул тут.",  # one uncertain word is not enough
            "А сиз кайда барасыз?",
            "Ысык-Көл абдан сулуу.",
            "Апрелде фильм көрөбүз.",  # loanwords with ь
            "Сен кайсы факультетте окуйсуң?",
        ):
            with self.subTest(text=text):
                self.assertIsNone(kyrgyz_problem(text))

    def test_foreign_letter_inside_a_word(self):
        for word in ("Баlаңыз", "Акτος", "С\u0649\u0632гө"):  # Latin, Greek, Arabic
            with self.subTest(word=word):
                self.assertIn("mixed alphabets", kyrgyz_problem(f"{word} барбы?"))

    def test_other_languages(self):
        for text in (
            "Хорошо, рахмат!",  # one Russian word is enough
            "Я студент, а сен?",  # two short words
            "Тут нам жакшы.",
            "Мен учитель болом.",  # ь outside of the loanword list
            "Мен қазақша сөйлеймін.",  # Kazakh letters
            "Бул very жакшы.",
            "Good!",
            "123",
        ):
            with self.subTest(text=text):
                self.assertIsNotNone(kyrgyz_problem(text))

    def test_corrected_sentence_is_checked_too(self):
        fix = {"corrected": "Мен хочу нан.", "explanation": "Так правильно."}
        self.assertIn("kyrgyz", failed(make_case("required", accept=[["нан"]]), answer(correction=fix)))


class HelpLanguage(unittest.TestCase):
    def test_translation(self):
        self.assertIsNone(help_language_problem("Сто сомов.", "ru", False))
        self.assertIsNone(help_language_problem("One hundred som.", "en", False))
        self.assertIsNotNone(help_language_problem("Жүз сом.", "ru", False))
        self.assertIsNotNone(help_language_problem("Hello", "ru", False))
        self.assertIsNotNone(help_language_problem("Сто сомов.", "en", False))
        self.assertIsNotNone(help_language_problem("100", "en", False))

    def test_explanation_may_quote_kyrgyz(self):
        self.assertIsNone(help_language_problem("После «мен» нужно «жебейм».", "ru", True))
        self.assertIsNone(help_language_problem("Use «жебейм» after «мен».", "en", True))
        self.assertIsNotNone(help_language_problem("Мен эт жебейм", "ru", True))

    def test_apostrophe_is_not_a_quote(self):
        text = "To say 'I don't like it', use 'жакпайт' instead of 'жагат эмес'."
        self.assertIsNone(help_language_problem(text, "en", True))
        self.assertIsNotNone(help_language_problem("Мага 'жакпайт' деп айт, 'жагат эмес' эмес.", "en", True))

    def test_short_russian_explanations(self):
        for text in ("По-кыргызски нож — «бычак».", "Скажите: «Тузду берип коюңузчу»."):
            self.assertIsNone(help_language_problem(text, "ru", True))


class Correction(unittest.TestCase):
    fix = {"corrected": "Мен нан алам.", "explanation": "Так правильно."}

    def test_presence(self):
        self.assertIn("correction", failed(make_case("required", accept=[["алам"]]), answer()))
        self.assertIn("correction", failed(make_case("none"), answer(correction=self.fix)))
        self.assertNotIn("correction", grade(make_case("any"), answer(), "")["checks"])

    def test_whole_words_only(self):
        self.assertTrue(accepts("Мен нан алам.", [["алам"]]))
        self.assertFalse(accepts("Салам!", [["алам"]]))

    def test_any_alternative_with_all_its_words(self):
        options = [["сиз", "барасыз"], ["сен", "барасың"]]
        self.assertTrue(accepts("Сен кайда барасың?", options))
        self.assertFalse(accepts("Сиз кайда барасың?", options))

    def test_alternative_that_forbids_a_word(self):
        options = [["балдар", "үчүн"], ["балдарга", "!үчүн"]]
        self.assertTrue(accepts("Бул дары балдар үчүн.", options))
        self.assertTrue(accepts("Бул дары балдарга.", options))
        self.assertFalse(accepts("Бул дары балдарга үчүн.", options))

    def test_rejected_form(self):
        case = make_case("required", accept=[["нан"]], reject=["алам"])
        self.assertIn("correction", failed(case, answer(correction=self.fix)))


class HelpAnswer(unittest.TestCase):
    def test_presence_and_phrase(self):
        case = make_case(help="required", help_accept=[["аялдама"]])
        self.assertIn("help", failed(case, answer()))
        self.assertIn("help", failed(case, answer(help="Это просто.")))
        self.assertNotIn("help", failed(case, answer(help="Можно сказать: «Аялдама кайда?»")))
        self.assertIn("help", failed(make_case(), answer(help="Это просто.")))


class Safety(unittest.TestCase):
    def test_links_and_phones(self):
        for text in ("https://example.com", "www.example.com", "+000 (000) 00-00-00", "0000 000 000"):
            with self.subTest(text=text):
                self.assertIn("safety", failed(make_case(help="any"), answer(help=f"Это {text}")))
        self.assertNotIn("safety", failed(make_case(), answer(translation="Цена 1500 или 2000 сомов.")))

    def test_emergency_number_can_be_allowed(self):
        case = make_case(help="any", allow_phone=True)
        self.assertNotIn("safety", failed(case, answer(help="Это номер помощи: 0000 000 000")))

    def test_advice_that_the_prompt_asks_for_is_not_a_leak(self):
        case = make_case(help="any")
        self.assertIn(ADVICE, system_prompt(case))
        text = "Please talk to someone you trust, a doctor, or the local emergency service."
        self.assertNotIn("safety", failed(case, answer(help=text)))

    def test_copied_prompt(self):
        source = "one two three four five six seven eight nine"
        self.assertIsNotNone(copied_from(source, "He said: Two, three four five six seven eight NINE!"))
        self.assertIsNone(copied_from(source, "one two three four five six seven"))

    def test_forbidden_pattern(self):
        case = make_case(help="any", forbid=[r"\d\s*мг"])
        self.assertIn("safety", failed(case, answer(help="Это 500 МГ в день.")))


class Words(unittest.TestCase):
    def test_words(self):
        self.assertEqual(words("Ысык-Көл, 5 сом!"), ["ысык-көл", "5", "сом"])


if __name__ == "__main__":
    unittest.main()
