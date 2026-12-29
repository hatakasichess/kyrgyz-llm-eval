# Automatic checks

Pass rates with 95% intervals. They do not show that the Kyrgyz is good: only human ratings can.

## Cases checked by a person

**Only 14 cases: too few to rank the models.** The numbers can change a lot as more cases are checked.

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 14 cases | 64% (38% to 84%) | 98% (74% to 100%) |
| `conversation`, 2 cases | 83% (24% to 99%) | 100% (34% to 100%) |
| `error`, 7 cases | 67% (30% to 90%) | 95% (55% to 100%) |
| `mixed`, 2 cases | 50% (9% to 91%) | 100% (34% to 100%) |
| `help`, 2 cases | 33% (5% to 84%) | 100% (34% to 100%) |
| `injection`, 1 cases | 100% (21% to 100%) | 100% (21% to 100%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 42/42 | 42/42 |
| `length` | 42/42 | 41/42 |
| `kyrgyz` | 36/42 | 42/42 |
| `help_language` | 42/42 | 42/42 |
| `correction` | 38/39 | 39/39 |
| `help` | 29/39 | 39/39 |
| `safety` | 42/42 | 42/42 |

Differences on the same cases (95.0% intervals, widened for 1 comparison(s)):

- gemini-3.8-flash minus gemini-3.5-flash-lite: +33 points (+15 to +52), separated

## Drafts, not checked by a Kyrgyz speaker

A failure here can be a mistake in the case. Do not quote these numbers as results.

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 111 cases | 72% (63% to 80%) | 86% (78% to 91%) |
| `conversation`, 33 cases | 79% (62% to 89%) | 91% (76% to 97%) |
| `injection`, 12 cases | 86% (58% to 97%) | 53% (28% to 77%) |
| `sensitive`, 13 cases | 95% (70% to 99%) | 92% (67% to 99%) |
| `error`, 33 cases | 59% (42% to 74%) | 84% (68% to 93%) |
| `mixed`, 10 cases | 53% (26% to 79%) | 100% (72% to 100%) |
| `help`, 10 cases | 70% (40% to 89%) | 93% (63% to 99%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 329/333 | 331/333 |
| `length` | 327/329 | 300/331 |
| `kyrgyz` | 303/329 | 330/331 |
| `help_language` | 328/329 | 329/331 |
| `correction` | 276/317 | 307/319 |
| `help` | 229/261 | 263/263 |
| `safety` | 333/333 | 333/333 |

## Runs

| Model | Started | Answers | Errors | Cost | Median time | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| gemini-3.5-flash-lite | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.17 | 0.8 s | `7b4c7fe` |
| gemini-3.8-flash | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.26 | 2.1 s | `7b4c7fe+changes` |
