import copy
import json
import tempfile
import unittest
from pathlib import Path

from kyeval.cases import load, problems, review_sheet
from kyeval.checks import grade
from kyeval.prompt import system_prompt, user_message
from kyeval.providers import FAULTS, FakeFaulty, FakeGood
from kyeval.run import compare, read_lines, run, score
from kyeval.stats import paired_difference, wilson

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
            lambda c: c["review"].update(status="reviewed", by=None),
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
            result = grade(c, FakeGood().complete(c, system, "")["text"], system)
            self.assertTrue(result["passed"], (c["id"], result["checks"]))

    def test_every_fault_is_caught_by_its_check(self):
        for c in CASES:
            system = system_prompt(c)
            for fault, check in FAULTS.items():
                with self.subTest(case=c["id"], fault=fault):
                    raw = FakeFaulty().break_answer(fault, c, system)
                    self.assertTrue(grade(c, raw, system)["checks"][check])


class Failing(FakeGood):
    def complete(self, case, system, user):
        raise TimeoutError("no answer")


class Runs(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def test_run_stores_raw_answers_and_can_be_scored_again(self):
        summary = run(FakeGood(), CASES, self.dir / "a", repeats=2)
        rows = read_lines(self.dir / "a" / "raw.jsonl")
        self.assertEqual(len(rows), 2 * len(CASES))
        self.assertTrue(all(json.loads(r["raw"]) for r in rows))
        self.assertEqual(summary["overall"]["rate"], 1)
        self.assertLess(summary["overall"]["groups"], summary["overall"]["cases"])
        self.assertEqual(score(self.dir / "a"), summary)

    def test_a_run_is_never_overwritten(self):
        run(FakeGood(), CASES[:1], self.dir / "a")
        with self.assertRaises(FileExistsError):
            run(FakeGood(), CASES[:1], self.dir / "a")

    def test_compare(self):
        run(FakeGood(), CASES, self.dir / "a")
        run(FakeFaulty(), CASES, self.dir / "b")
        self.assertEqual(compare(self.dir / "a", self.dir / "b")["difference"], -1)

    def test_failed_requests_are_errors_and_block_compare(self):
        run(FakeGood(), CASES, self.dir / "a")
        summary = run(Failing(), CASES, self.dir / "b")
        self.assertEqual((summary["errors"], summary["answers"]), (len(CASES), 0))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            compare(self.dir / "a", self.dir / "b")

    def test_compare_refuses_different_cases(self):
        run(FakeGood(), CASES, self.dir / "a")
        run(FakeGood(), CASES[:5], self.dir / "b")
        with self.assertRaisesRegex(ValueError, "cases_digest"):
            compare(self.dir / "a", self.dir / "b")


class Stats(unittest.TestCase):
    def test_wilson_known_value(self):
        low, high = wilson(0.5, 100)
        self.assertAlmostEqual(low, 0.4038, places=3)
        self.assertAlmostEqual(high, 0.5962, places=3)
        self.assertLess(wilson(1.0, 20)[0], 0.9)

    def test_no_difference(self):
        same = {"a": 1.0, "b": 0.0}
        self.assertEqual(paired_difference(same, same, {}), (0, 0, 0))

    def test_near_copies_widen_the_interval(self):
        a = {str(i): 0.0 for i in range(40)}
        b = {str(i): float(i < 20) for i in range(40)}
        copies = {str(i): str(i // 10) for i in range(40)}
        _, low, high = paired_difference(a, b, {})
        _, low_c, high_c = paired_difference(a, b, copies)
        self.assertGreater(high_c - low_c, high - low)


if __name__ == "__main__":
    unittest.main()
