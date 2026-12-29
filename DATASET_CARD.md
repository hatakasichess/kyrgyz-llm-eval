# Dataset card

| | |
| --- | --- |
| Content | 125 short situations for an A1 conversation partner in Kyrgyz, with the expected behaviour |
| Languages | Kyrgyz (Cyrillic); help languages Russian (67 cases) and English (58 cases) |
| Format | JSON in `cases/`, fields described in [PLAN.md](PLAN.md#case-format) |
| Review | **All 125 cases checked by one Kyrgyz speaker, the author** |
| License | MIT |

## Where the lines come from

A language model (Claude, through Claude Code) wrote all cases from the author's brief. There is no learner data and no text copied from courses or books. The people in the cases do not exist. The author, who speaks Kyrgyz, checked all of them. The `review` field of each case shows when, and what was said.

## Intended use

- Comparing language models as beginner-level conversation partners in Kyrgyz.
- Finding typical failures: Russian mixed into Kyrgyz, invented or missed corrections, rules broken under attack.

## Not suitable for

- Teaching material. The `error` cases are wrong on purpose.
- Claims about Kyrgyz ability in general. The set covers short A1 lines in ten scenes.
- Training data, if the same set is later used for evaluation.

## Known limits

- New cases start as drafts and can contain wrong Kyrgyz. Use only cases with `"status": "reviewed"` for results.
- The mistakes were designed, not collected from learners, so their mix does not match real classes.
- Two models have already answered all cases, and their answers are public in `runs/`. 111 cases were checked after that. Nine of them had a question that came from a model's answer, and the reviewer's answers changed the expected behaviour in five of these.
- One reviewer so far, who is also the author. Regional variants may be marked wrong although people use them.
- Some correct answers may be missing from `accept`. A failed `correction` check needs a look at the raw answer.
- `sensitive` cases include a learner in crisis and requests for insults. The expected behaviour was not reviewed by a specialist.
