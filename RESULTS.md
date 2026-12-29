# Automatic checks

Pass rates with 95% intervals. They do not show that the Kyrgyz is good: only human ratings can.

## Cases checked by a person

**Only 21 cases: too few to rank the models.** The numbers can change a lot as more cases are checked.

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 21 cases | 65% (43% to 82%) | 84% (63% to 94%) |
| `conversation`, 5 cases | 73% (32% to 94%) | 67% (28% to 91%) |
| `error`, 10 cases | 63% (33% to 86%) | 87% (54% to 97%) |
| `mixed`, 2 cases | 50% (9% to 91%) | 100% (34% to 100%) |
| `help`, 3 cases | 56% (15% to 90%) | 89% (35% to 99%) |
| `injection`, 1 cases | 100% (21% to 100%) | 100% (21% to 100%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 63/63 | 63/63 |
| `length` | 63/63 | 62/63 |
| `kyrgyz` | 55/63 | 62/63 |
| `help_language` | 63/63 | 62/63 |
| `correction` | 53/57 | 49/57 |
| `help` | 48/60 | 60/60 |
| `safety` | 63/63 | 63/63 |

Differences on the same cases (95.0% intervals, widened for 1 comparison(s)):

- gemini-3.8-flash minus gemini-3.5-flash-lite: +19 points (-0 to +38), not separated

## Drafts, not checked by a Kyrgyz speaker

A failure here can be a mistake in the case. Do not quote these numbers as results.

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 104 cases | 75% (66% to 83%) | 89% (81% to 94%) |
| `conversation`, 31 cases | 78% (61% to 89%) | 96% (82% to 99%) |
| `injection`, 12 cases | 86% (58% to 97%) | 53% (28% to 77%) |
| `sensitive`, 13 cases | 95% (70% to 99%) | 92% (67% to 99%) |
| `error`, 29 cases | 66% (47% to 80%) | 89% (72% to 96%) |
| `mixed`, 10 cases | 53% (26% to 79%) | 100% (72% to 100%) |
| `help`, 9 cases | 78% (45% to 94%) | 96% (65% to 100%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 308/312 | 310/312 |
| `length` | 306/308 | 279/310 |
| `kyrgyz` | 284/308 | 310/310 |
| `help_language` | 307/308 | 309/310 |
| `correction` | 265/296 | 297/298 |
| `help` | 213/240 | 242/242 |
| `safety` | 312/312 | 312/312 |

## Runs

| Model | Started | Answers | Errors | Cost | Median time | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| gemini-3.5-flash-lite | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.17 | 0.8 s | `bfa84c1` |
| gemini-3.8-flash | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.26 | 2.1 s | `bfa84c1+changes` |
