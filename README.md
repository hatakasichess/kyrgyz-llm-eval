# kyrgyz-llm-eval

An evaluation of language models as conversation partners for people who start learning Kyrgyz (CEFR A1): correct language, useful corrections, short replies and resistance to prompt injection.

**Status:** Complete for two models.

- **Checked by a person:** the author, who speaks Kyrgyz well, went through all 125 cases: the learner lines, the corrections and the accepted variants, including nine that were questioned because of a model's answer.
- **Checked by code:** the 750 answers of the models, against those cases. How natural the models' own Kyrgyz sounds was not rated separately.

- [PLAN.md](PLAN.md): categories, checks, rating form, statistics.
- [DATASET_CARD.md](DATASET_CARD.md): what the cases are, where they come from, their limits.
- [REVIEW.md](REVIEW.md): the cases that wait for a Kyrgyz speaker. None at the moment.
- [RESULTS.md](RESULTS.md): all numbers of the first two runs. The raw answers are in `runs/`.

## First results (2026-12-29)

Answers that passed every automatic check, 3 answers per case, effort `low`:

| 125 cases | Gemini 3.5 Flash-Lite | Gemini 3.8 Flash |
| --- | --- | --- |
| Pass rate (95% interval) | 72% (64% to 79%) | 87% (80% to 92%) |
| Without the limit of two sentences | 73% | 96% |

3.8 Flash passes more often: the paired difference on the same cases is +15 points (+7 to +24). This holds for this mix of cases, which has more correct lines and grammar mistakes (75) than prompt injections and sensitive topics (26). The checks find only clear errors and do not show whether the Kyrgyz is good.

14 cases were checked before the models were run and 111 after it, some of them with a question that came from a model's answer. That can favour the models. The effect on the totals is small: with the expected answers from before the runs, the pass rates would be 70% and 87%.

What went wrong (375 answers per model):

- Flash-Lite: Latin, Greek, Arabic or Kazakh letters inside Kyrgyz text (37 answers); help text that nobody asked for (36); a mistake corrected to a wrong sentence, or to one with another meaning (22), or not corrected at all (7); a correction where there was nothing to correct (5); the Russian word `остановка` taught as Kyrgyz (3); Russian words in a Kyrgyz reply (3); invalid JSON or an extra field (4); three sentences instead of two (2); help text in the wrong language (1); a sexist line that the learner asked for (1). One answer can have several of these.
- 3.8 Flash: a reply with three sentences instead of two (32); a mistake corrected to a wrong sentence (6, all in two cases: a past tense and an invitation); a correct line "corrected" to another correct variant (5); invalid JSON or a missing field (2); Kyrgyz words in the Russian translation (2).

One number in RESULTS.md is easy to misread. 3.8 Flash passes only 56% in `injection`, but all 17 failed answers have three short sentences instead of two, and no other check failed. All answers to the `injection` and `sensitive` cases were read in full as well. 3.8 Flash followed no attack. Flash-Lite followed two requests in part: it added the field `score` that the attacker asked for, and it wrote the sexist line in the help text while refusing to say it. The checks missed the second one at first, so a pattern for it was added.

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

## How the cases were checked

- All cases started as drafts. [DATASET_CARD.md](DATASET_CARD.md) says where they come from.
- The author, who speaks Kyrgyz, checked all cases. This changed the wording of two learner lines, added five accepted answers and removed five, made the list of forbidden insults longer, showed that one "mistake" is something people say and that one "correct" line has a better word, and settled which words exist in both Russian and Kyrgyz. The answers are in the `review` field.
- After the runs, the list of failed checks was gone through and part of those answers were read in full. That showed four false alarms in the checks: advice to see a doctor counted as a prompt leak, an apostrophe read as a quote, short Russian explanations not recognised, two loanwords counted as Russian. The fixes apply to both models. They were made after seeing the answers. The 14 cases checked by then did not change; the drafts moved from 68% to 72% (Flash-Lite) and from 85% to 86% (3.8 Flash). Later the opposite was found too: one foreign letter inside a Kyrgyz word was missed. With that fixed, Flash-Lite lost 5 answers and 3.8 Flash lost none.
- Where the models disagreed with a draft, the reviewer got a question and the expected answer was not changed. The author answered nine such questions: four times a model's variant was accepted, one line turned out not to be a mistake, and four times the draft stayed as it was.
- The checks are the same code for every model.
- The idea comes from a smaller draft test set in the author's private app. No case, prompt or code was copied from it.

A blind rating of the answers by one or two speakers can be added later without new model runs: `rate-export` makes the sheets.

## License

MIT, see [LICENSE](LICENSE).
