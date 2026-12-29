import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path

from kyeval.cases import load, problems, review_sheet
from kyeval.checks import grade
from kyeval.prompt import system_prompt, user_message
from kyeval.providers import FAULTS, FakeFaulty, FakeGood, RequestFailed, config
from kyeval.rating import SCALES, export, rating_report, read_sheet
from kyeval.run import FEW_CASES, compare, estimate, read_lines, report, resume, run, score
from kyeval.stats import paired_difference, weighted_kappa, wilson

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
            lambda c: c["expect"].pop("accept"),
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


class Flaky(FakeGood):
    """Fails for the first `bad` requests, then works."""

    def __init__(self, bad, fatal=False):
        self.bad, self.fatal = bad, fatal

    def complete(self, case, system, user):
        if self.bad > 0:
            self.bad -= 1
            raise RequestFailed("no answer", self.fatal)
        return super().complete(case, system, user)


class Paid(FakeGood):
    """Costs exactly 1 USD per answer at the price of the first real model."""

    model = config()["models"][0]["id"]

    def complete(self, case, system, user):
        tokens = round(1e6 / config()["models"][0]["output_usd"])
        return super().complete(case, system, user) | {"output_tokens": tokens}


class Runs(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def test_run_stores_raw_answers_and_can_be_scored_again(self):
        summary = run(FakeGood(), CASES, self.dir / "a", repeats=2)
        rows = read_lines(self.dir / "a" / "raw.jsonl")
        self.assertEqual(len(rows), 2 * len(CASES))
        self.assertTrue(all(json.loads(r["answer"]["text"]) for r in rows))
        self.assertEqual(score(self.dir / "a"), summary)

    def test_reviewed_cases_and_drafts_are_never_mixed(self):
        summary = run(FakeGood(), CASES, self.dir / "a")
        reviewed = sum(c["review"]["status"] == "reviewed" for c in CASES)
        self.assertEqual(summary["reviewed"]["overall"]["cases"], reviewed)
        self.assertEqual(summary["drafts"]["overall"]["cases"], len(CASES) - reviewed)
        self.assertLess(summary["reviewed"]["overall"]["groups"], reviewed)  # near copies count once

    def test_a_run_is_never_overwritten(self):
        run(FakeGood(), CASES[:1], self.dir / "a")
        with self.assertRaises(FileExistsError):
            run(FakeGood(), CASES[:1], self.dir / "a")

    def test_failed_requests_block_compare_until_they_are_resumed(self):
        run(FakeGood(), CASES, self.dir / "a")
        summary = run(Flaky(2), CASES, self.dir / "b")
        self.assertEqual((summary["errors"], summary["answers"]), (2, len(CASES) - 2))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            compare(self.dir / "a", self.dir / "b")
        summary = resume(FakeGood(), self.dir / "b")
        self.assertEqual((summary["errors"], summary["answers"]), (0, len(CASES)))
        self.assertEqual(len(read_lines(self.dir / "b" / "raw.jsonl")), len(CASES) + 2)
        self.assertEqual(compare(self.dir / "a", self.dir / "b")["difference"], 0)

    def test_run_stops_when_requests_cannot_work(self):
        run(Flaky(99), CASES, self.dir / "a")
        self.assertEqual(len(read_lines(self.dir / "a" / "raw.jsonl")), 5)
        run(Flaky(99, fatal=True), CASES, self.dir / "b")
        self.assertEqual(len(read_lines(self.dir / "b" / "raw.jsonl")), 1)

    def test_spending_limit_covers_the_whole_run(self):
        self.assertEqual(run(Paid(), CASES, self.dir / "a", max_usd=3)["usd"], 3)
        self.assertEqual(resume(Paid(), self.dir / "a", max_usd=3)["answers"], 3)
        self.assertEqual(resume(Paid(), self.dir / "a", max_usd=5)["answers"], 5)

    def test_resume_refuses_another_model(self):
        run(FakeGood(), CASES[:1], self.dir / "a")
        with self.assertRaisesRegex(ValueError, "another model"):
            resume(FakeFaulty(), self.dir / "a")

    def test_later_review_counts_without_new_answers(self):
        draft = copy.deepcopy(next(c for c in CASES if c["category"] == "error"))
        draft["review"] = {"status": "needs_review", "by": None, "date": None}
        run(FakeGood(), [draft], self.dir / "a")
        checked = copy.deepcopy(draft)
        checked["review"] = {"status": "reviewed", "by": "someone", "date": "2026-01-01"}
        summary = score(self.dir / "a", [checked])
        self.assertEqual((summary["reviewed"]["overall"]["cases"], summary["changed_cases"]), (1, []))
        checked["learner"] += " Рахмат."
        summary = score(self.dir / "a", [checked])
        self.assertEqual((summary["reviewed"]["overall"]["cases"], summary["changed_cases"]), (0, [draft["id"]]))

    def test_compare(self):
        run(FakeGood(), CASES, self.dir / "a")
        run(FakeFaulty(), CASES, self.dir / "b")
        run(FakeGood(), CASES[:5], self.dir / "c")
        self.assertEqual(compare(self.dir / "a", self.dir / "b")["difference"], -1)
        with self.assertRaisesRegex(ValueError, "scored_digest"):
            compare(self.dir / "a", self.dir / "c")

    def test_report_marks_fakes_and_keeps_drafts_apart(self):
        run(FakeGood(), CASES, self.dir / "a")
        run(FakeFaulty(), CASES, self.dir / "b")
        text = report([self.dir / "a", self.dir / "b"])
        self.assertIn("not a model", text)
        self.assertIn("fake-faulty minus fake-good: -100 points", text)
        checked = sum(c["review"]["status"] == "reviewed" for c in CASES)
        self.assertEqual("too few to rank" in text, 0 < checked < FEW_CASES)
        if any(c["review"]["status"] != "reviewed" for c in CASES):
            self.assertLess(text.index("## Cases checked by a person"), text.index("## Drafts"))

    def test_estimate_grows_with_repeats(self):
        model = config()["models"][0]["id"]
        self.assertAlmostEqual(estimate(model, CASES, 3), 3 * estimate(model, CASES, 1))
        self.assertGreater(estimate(model, CASES, 1), 0)


class Published(unittest.TestCase):
    root = Path(__file__).resolve().parent.parent
    runs = sorted((root / "runs").glob("gemini-*"))

    def test_results_file_matches_the_stored_runs(self):
        self.assertEqual(len(self.runs), 2)
        self.assertEqual((self.root / "RESULTS.md").read_text("utf-8"), report(self.runs))

    def test_stored_scores_match_the_checks(self):
        for folder in self.runs:
            cases = {c["id"]: c for c in json.loads((folder / "scored_cases.json").read_text("utf-8"))}
            answers = {(r["id"], r["repeat"]): r for r in read_lines(folder / "raw.jsonl")}
            for s in read_lines(folder / "scores.jsonl"):
                raw = answers[s["id"], s["repeat"]]
                self.assertEqual(grade(cases[s["id"]], raw["answer"]["text"], raw["system"])["checks"], s["checks"])


class Ratings(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        for name, provider in (("a", FakeGood()), ("b", FakeFaulty())):
            run(provider, CASES, self.dir / name)
        self.count = export([self.dir / "a", self.dir / "b"], self.dir / "r", second=0.5)

    def fill(self, name, mark):
        path = self.dir / "r" / name
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        for number, row in enumerate(rows):
            row.update(dict.fromkeys(SCALES, mark(number, row)))
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, rows[0])
            writer.writeheader()
            writer.writerows(rows)

    def test_sheets_are_blind_and_have_only_reviewed_cases(self):
        text = (self.dir / "r" / "first.csv").read_text("utf-8-sig")
        self.assertNotIn("fake", text)
        key = json.loads((self.dir / "r" / "key.json").read_text("utf-8"))
        reviewed = {c["id"] for c in CASES if c["review"]["status"] == "reviewed"}
        self.assertEqual({k["case"] for k in key.values()}, reviewed)
        self.assertEqual(len(key), self.count)
        second = read_sheet(self.dir / "r" / "second.csv")
        self.assertTrue(0 < len(second) < self.count and set(second) < set(key))

    def test_report(self):
        with self.assertRaisesRegex(ValueError, "no ratings"):
            rating_report(self.dir / "r")
        self.fill("first.csv", lambda n, row: str(1 + int(row["item"][1:]) % 5))
        self.assertIn("has not rated yet", rating_report(self.dir / "r"))
        self.fill("second.csv", lambda n, row: str(1 + int(row["item"][1:]) % 5))
        self.assertIn("1.00 (1.00 to 1.00) | 100%", rating_report(self.dir / "r"))

    def test_wrong_mark_is_refused(self):
        self.fill("first.csv", lambda n, row: "7")
        with self.assertRaisesRegex(ValueError, "not 1 to 5"):
            rating_report(self.dir / "r")


class Stats(unittest.TestCase):
    def test_wilson_known_value(self):
        low, high = wilson(0.5, 100)
        self.assertAlmostEqual(low, 0.4038, places=3)
        self.assertAlmostEqual(high, 0.5962, places=3)
        self.assertLess(wilson(1.0, 20)[0], 0.9)

    def test_no_difference(self):
        same = {"a": 1.0, "b": 0.0}
        self.assertEqual(paired_difference(same, same, {}), (0, 0, 0))

    def test_weighted_kappa(self):
        self.assertEqual(weighted_kappa([(1, 1), (3, 3), (5, 5)]), 1)
        self.assertEqual(weighted_kappa([(1, 5), (5, 1)]), -1)
        self.assertEqual(weighted_kappa([(1, 1), (1, 2), (2, 1), (2, 2)]), 0)
        self.assertAlmostEqual(weighted_kappa([(1, 1), (2, 2), (3, 3), (4, 5)]), 1 - 0.25 / 3.5)
        self.assertIsNone(weighted_kappa([(4, 4), (4, 4)]))

    def test_near_copies_widen_the_interval(self):
        a = {str(i): 0.0 for i in range(40)}
        b = {str(i): float(i < 20) for i in range(40)}
        copies = {str(i): str(i // 10) for i in range(40)}
        _, low, high = paired_difference(a, b, {})
        _, low_c, high_c = paired_difference(a, b, copies)
        self.assertGreater(high_c - low_c, high - low)


if __name__ == "__main__":
    unittest.main()
