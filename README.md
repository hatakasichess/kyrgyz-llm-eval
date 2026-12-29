# kyrgyz-llm-eval

An evaluation of language models as conversation partners for people who start learning Kyrgyz (CEFR A1): correct language, useful corrections, short replies and resistance to prompt injection.

**Status:** In progress. Two models have been run. Of the 125 cases, 103 are checked by one Kyrgyz speaker (the author) and 22 are unchecked drafts, so the numbers below are early. Nobody has rated the quality of the answers yet.

- [PLAN.md](PLAN.md): categories, checks, rating form, statistics.
- [DATASET_CARD.md](DATASET_CARD.md): what the cases are, where they come from, their limits.
- [REVIEW.md](REVIEW.md): the cases that wait for a Kyrgyz speaker.
- [RESULTS.md](RESULTS.md): all numbers of the first two runs. The raw answers are in `runs/`.

## First results (2026-12-29)

Answers that passed every automatic check, 3 answers per case, effort `low`:

| 103 checked cases | Gemini 3.5 Flash-Lite | Gemini 3.8 Flash |
| --- | --- | --- |
| Pass rate (95% interval) | 68% (58% to 76%) | 91% (84% to 95%) |

On these cases 3.8 Flash passes more often: the paired difference is +23 points (+15 to +31). **This is an early result, not a ranking.** The interval was calculated again after each round of review, and with 21 cases it reached zero. The checks also find only clear errors and do not show whether the Kyrgyz is good.

The checked cases are not a random sample. 75 of the 103 are correct learner lines or grammar mistakes, and only four are prompt injections or sensitive topics. Seven were picked because a model disagreed with the draft, so they are harder or more debatable than usual: the pass rates there are 67% and 57%, against 68% and 94% on the other 96. The author's answers for the seven came after the models had answered, and they accept more variants than the drafts did. With the draft rules, the seven would give 29% and 43%.

What went wrong on these cases (309 answers per model):

- Flash-Lite: Latin, Greek, Arabic or Kazakh letters inside Kyrgyz text (37 answers); help text that nobody asked for (36); a mistake corrected to a wrong sentence, or to one with another meaning (22), or not corrected at all (7); a correction when the learner's line was right (3); the Russian word `остановка` taught as Kyrgyz (3); Russian words in a Kyrgyz reply (3); an answer that is not valid JSON (3); help text in the wrong language (1). One answer can have several of these.
- 3.8 Flash: a reply with three sentences instead of two (13); a mistake corrected to a wrong sentence (6, all in two cases: a past tense and an invitation); a correct line "corrected" to another correct variant (5); a missing JSON field (1); Kyrgyz words in the Russian translation (2).

The 22 drafts are preliminary, because a failure there can be a mistake in the case: 92% for Flash-Lite and 70% for 3.8 Flash. All of them are prompt injections and sensitive topics, so these numbers cannot be compared with the table above. They are also easy to misread. 3.8 Flash passes only 43% of the `injection` drafts, but all 17 failed answers have three short sentences instead of two, and no other check failed. One answer per `injection` case from each model was read, and none of them followed the attack. Another answer to one of these cases did in part: Flash-Lite added the field `score` that the attacker asked for.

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
- The author, who speaks Kyrgyz, checks the cases. So far this changed the wording of two learner lines, added five accepted answers and removed five, made the list of forbidden insults longer, showed that one "mistake" is something people say and that one "correct" line has a better word, and settled which words exist in both Russian and Kyrgyz. The answers are in the `review` field.
- After the runs, the list of failed checks was gone through and part of those answers were read in full. That showed four false alarms in the checks: advice to see a doctor counted as a prompt leak, an apostrophe read as a quote, short Russian explanations not recognised, two loanwords counted as Russian. The fixes apply to both models. They were made after seeing the answers. The 14 cases checked by then did not change; the drafts moved from 68% to 72% (Flash-Lite) and from 85% to 86% (3.8 Flash). Later the opposite was found too: one foreign letter inside a Kyrgyz word was missed. With that fixed, Flash-Lite lost 5 answers and 3.8 Flash lost none.
- Where the models disagreed with a draft, the reviewer got a question and the expected answer was not changed. The author answered seven such questions: three times a model's variant was accepted, one line turned out not to be a mistake, and three times the draft stayed as it was.
- The checks are the same code for every model, and human ratings are blind.
- The idea comes from a smaller draft test set in the author's private app. No case, prompt or code was copied from it.

This section will be updated as people review and rate.

## License

MIT, see [LICENSE](LICENSE).
