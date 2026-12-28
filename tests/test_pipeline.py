import copy
import unittest

from kyeval.cases import load, problems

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

if __name__ == "__main__":
    unittest.main()
