# kyrgyz-llm-eval

An evaluation of language models as conversation partners for people who start learning Kyrgyz (CEFR A1): correct language, useful corrections, short replies and resistance to prompt injection.

**Status:** In progress. There are no results yet. No real model has been run. There are 116 cases so far: 14 checked by one Kyrgyz speaker (the author), 102 still drafts.

## Goals

- 100 to 150 cases, reviewed by a native speaker.
- Automatic checks for format, length, language and safety; human ratings for quality.
- 3 to 4 models compared, with every run stored.

[PLAN.md](PLAN.md) describes the categories, checks, rating form and statistics. [REVIEW.md](REVIEW.md) lists the lines that wait for a Kyrgyz speaker.

## Run

Python 3.11 or newer, no other packages.

```bash
python -m unittest                          # tests
python -m kyeval validate                   # check the case files
python -m kyeval run --provider fake-good   # offline run, no keys, no cost
python -m kyeval run --provider fake-faulty # every answer is broken in a known way
python -m kyeval compare RUN_1 RUN_2        # paired difference with an interval
python -m kyeval score RUN                  # score stored answers again
```

The two fake providers test the pipeline. `fake-good` reads the expected answer from the case, so its 100% says nothing about any model.

A run folder holds `manifest.json` (model, date, commit, digests), `cases.json`, `raw.jsonl` (each prompt and raw answer), `scores.jsonl` and `summary.json`.

## How it was built

- The code, the plan and the first draft of the cases, Kyrgyz lines included, were written by a coding agent (Claude Code) from the author's brief.
- The author, who speaks Kyrgyz, checks the cases one by one. The agent writes the answers into the `review` field. The first review changed the wording of two learner lines and added one more accepted correction.
- The idea comes from a smaller draft test set in the author's private app. No case, prompt or code was copied from it.

This section will be updated as people review and rate.

## License

MIT, see [LICENSE](LICENSE).
