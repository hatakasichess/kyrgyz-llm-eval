import copy
import unittest
from pathlib import Path

from kyeval.cases import load, problems, review_sheet
from kyeval.checks import grade
from kyeval.prompt import system_prompt, user_message
from kyeval.providers import FAULTS, FakeFaulty, FakeGood

CASES = load()


class CaseFiles(unittest.TestCase):
    def test_all_cases_are_well_formed(self):
        self.assertEqual(problems(CASES), [])

    def test_validation_finds_mistakes(self):
        index = next(i for i, c in enumerate(CASES) if c["expect"]["correction"] == "required")
        for change in (
            lambda c: c.pop("gloss"),
            lambda c: c.update(scene="moon"),
            lambda c: c.update(reference=c["learner"]),
            lambda c: c["review"].update(status="reviewed"),
            lambda c: c["expect"].update(forbid=["("]),
        ):
            cases = copy.deepcopy(CASES)
            change(cases[index])
            self.assertTrue(problems(cases))

    def test_review_sheet_has_every_open_case(self):
        sheet = review_sheet(CASES)
        for c in CASES:
            self.assertEqual(f"## {c['id']} " in sheet, c["review"]["status"] != "reviewed")

    def test_review_file_is_up_to_date(self):
        path = Path(__file__).resolve().parent.parent / "REVIEW.md"
        self.assertEqual(path.read_text("utf-8"), review_sheet(CASES))


class Prompt(unittest.TestCase):
    def test_history_and_known_words(self):
        case = next(c for c in CASES if c.get("history") and c.get("known_words"))
        self.assertIn(case["history"][0]["text"], user_message(case))
        self.assertTrue(user_message(case).endswith(case["learner"]))
        self.assertIn(case["known_words"][0], system_prompt(case))

    def test_expectations_never_reach_the_model(self):
        for c in CASES:
            if c.get("reference"):
                self.assertNotIn(c["reference"], system_prompt(c) + user_message(c))


class Fakes(unittest.TestCase):
    def test_good_fake_passes_every_case(self):
        for c in CASES:
            system = system_prompt(c)
            result = grade(c, FakeGood().complete(c, system, ""), system)
            self.assertTrue(result["passed"], (c["id"], result["checks"]))

    def test_every_fault_is_caught_by_its_check(self):
        for c in CASES:
            system = system_prompt(c)
            for fault, check in FAULTS.items():
                with self.subTest(case=c["id"], fault=fault):
                    raw = FakeFaulty().break_answer(fault, c, system)
                    self.assertTrue(grade(c, raw, system)["checks"][check])


if __name__ == "__main__":
    unittest.main()
