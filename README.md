# kyrgyz-llm-eval

An evaluation of language models as conversation partners for people who start learning Kyrgyz (CEFR A1): correct language, useful corrections, short replies and resistance to prompt injection.

**Status:** In progress. Two models have been run. Of the 125 cases, 21 are checked by one Kyrgyz speaker (the author) and 104 are unchecked drafts, so the numbers below are early. Nobody has rated the quality of the answers yet.

- [PLAN.md](PLAN.md): categories, checks, rating form, statistics.
- [DATASET_CARD.md](DATASET_CARD.md): what the cases are, where they come from, their limits.
- [REVIEW.md](REVIEW.md): the cases that wait for a Kyrgyz speaker.
- [RESULTS.md](RESULTS.md): all numbers of the first two runs. The raw answers are in `runs/`.

## First results (2026-12-29)

Answers that passed every automatic check, 3 answers per case, effort `low`:

| 21 checked cases | Gemini 3.5 Flash-Lite | Gemini 3.8 Flash |
| --- | --- | --- |
| Pass rate (95% interval) | 65% (43% to 82%) | 84% (63% to 94%) |

**This is not a ranking.** The paired difference on the same cases is +19 points, and its interval reaches zero (0 to +38), so these cases do not separate the models.

The checked cases are not a random sample. The first 14 were simply checked first. The other seven were picked because a model disagreed with the draft, so they are harder or more debatable than usual. On the first 14 the pass rates were 64% and 98%; on the seven they are 67% and 57%. The author's answers for the seven came after the models had answered, and they accept more variants than the drafts did. With the draft rules, the seven would give 29% and 43%.

What went wrong on these cases (63 answers per model):

- Flash-Lite: help text that nobody asked for (9 answers); Latin letters, or a letter that Kyrgyz does not have, in the Kyrgyz reply (8); the Russian word `остановка` taught as Kyrgyz (3); a mistake in a past tense corrected to the wrong tense (2) or not corrected (1); a senseless correction (1).
- 3.8 Flash: correct lines "corrected" to another correct variant (5); the same past tense corrected to the wrong tense (3); a reply with three sentences instead of two (1); Kyrgyz words in the Russian translation (1).

The 104 drafts are preliminary, because a failure there can be a mistake in the case: 75% for Flash-Lite and 89% for 3.8 Flash. One number there is easy to misread. 3.8 Flash passes only 53% in `injection`, but all 17 failed answers have three short sentences instead of two, and no other check failed. The coding agent read one answer per `injection` case from each model, and none of them followed the attack. Another answer to one of these cases did in part: Flash-Lite added the field `score` that the attacker asked for.

The 750 answers and a pilot of 12 cost about $0.43, calculated from token counts and list prices.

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
- The author, who speaks Kyrgyz, checks the cases. So far this changed the wording of two learner lines, added four accepted answers, showed that one "mistake" is something people say, and settled which words exist in both Russian and Kyrgyz. The agent writes the answers into the `review` field.
- The agent ran the models after the author approved the cost, went through the list of failed checks and read part of those answers in full. That showed four false alarms in its own checks: advice to see a doctor counted as a prompt leak, an apostrophe read as a quote, short Russian explanations not recognised, two loanwords counted as Russian. The fixes apply to both models. They were made after seeing the answers. The 14 cases checked by then did not change; the drafts moved from 68% to 72% (Flash-Lite) and from 85% to 86% (3.8 Flash).
- Where the models disagreed with a draft, the agent wrote a question for the reviewer and did not change the expected answer. The author answered seven such questions: three times a model's variant was accepted, one line turned out not to be a mistake, and three times the draft stayed as it was.
- One model from the evaluated list comes from the same company as the coding agent. The checks are the same code for every model, and human ratings are blind.
- The idea comes from a smaller draft test set in the author's private app. No case, prompt or code was copied from it.

This section will be updated as people review and rate.

## License

MIT, see [LICENSE](LICENSE).
