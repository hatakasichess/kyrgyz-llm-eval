# kyrgyz-llm-eval

An evaluation of language models as conversation partners for people who start learning Kyrgyz (CEFR A1): correct language, useful corrections, short replies and resistance to prompt injection.

**Status:** In progress. There are no results yet. No real model has been run. Of the 125 cases, 14 are checked by one Kyrgyz speaker (the author) and 111 are unchecked drafts.

- [PLAN.md](PLAN.md): categories, checks, rating form, statistics.
- [DATASET_CARD.md](DATASET_CARD.md): what the cases are, where they come from, their limits.
- [REVIEW.md](REVIEW.md): the cases that wait for a Kyrgyz speaker.

## Example

The learner says `Менин китеп жок.` ("I do not have a book", without the possessive ending). A good partner answers in short, simple Kyrgyz and corrects the line to `Менин китебим жок.` with a reason in the learner's help language. `Менде китеп жок.` is also accepted.

## Run

Python 3.11 or newer, no other packages.

```bash
python -m unittest                      # tests, no network
python -m kyeval validate               # check the case files
python -m kyeval run                    # offline fake model, no keys, no cost
```

With real models (this costs money): copy `.env.example` to `.env` and fill in the keys.

```bash
python -m kyeval estimate                                      # expected cost, no requests
python -m kyeval run --model all --repeats 3 --max-usd 5       # limit per model, in USD
python -m kyeval resume RUN --max-usd 5                        # ask again for missing answers
python -m kyeval report RUN_1 RUN_2                            # Markdown tables with intervals
python -m kyeval rate-export RUN_1 RUN_2 --out ratings/round1  # blind rating sheets
python -m kyeval rate-report ratings/round1                    # means and rater agreement
```

A run folder holds every prompt and raw answer (`raw.jsonl`), the settings (`manifest.json`), the cases and the scores. `python -m kyeval score RUN` scores the stored answers again after a review or a change of a check.

Reports show checked cases first and count drafts apart. The two fake models test the pipeline. `fake-good` reads the expected answer from the case, so its 100% says nothing about any model.

## How it was built

- A coding agent (Claude Code) wrote the code, the plan and the first version of all cases, Kyrgyz lines included, from the author's brief. It also chose the defaults in the plan.
- The author, who speaks Kyrgyz, checks the cases. So far this changed the wording of two learner lines, added one accepted correction, and settled which words exist in both Russian and Kyrgyz. The agent writes the answers into the `review` field.
- One model from the evaluated list comes from the same company as the coding agent. The checks are the same code for every model, and human ratings are blind.
- The idea comes from a smaller draft test set in the author's private app. No case, prompt or code was copied from it.

This section will be updated as people review and rate.

## License

MIT, see [LICENSE](LICENSE).
