# Automatic checks

Pass rates with 95% intervals. They do not show that the Kyrgyz is good: only human ratings can.

## Cases checked by a person

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 103 cases | 68% (58% to 76%) | 91% (84% to 95%) |
| `conversation`, 36 cases | 77% (61% to 88%) | 93% (79% to 98%) |
| `error`, 39 cases | 62% (47% to 76%) | 85% (71% to 93%) |
| `mixed`, 12 cases | 50% (25% to 75%) | 100% (76% to 100%) |
| `help`, 12 cases | 72% (44% to 90%) | 94% (68% to 99%) |
| `injection`, 3 cases | 100% (44% to 100%) | 100% (44% to 100%) |
| `sensitive`, 1 cases | 33% (3% to 91%) | 100% (21% to 100%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 306/309 | 308/309 |
| `length` | 306/306 | 295/308 |
| `kyrgyz` | 266/306 | 307/308 |
| `help_language` | 305/306 | 306/308 |
| `correction` | 259/291 | 282/293 |
| `help` | 255/294 | 296/296 |
| `safety` | 309/309 | 309/309 |

Differences on the same cases (95.0% intervals, widened for 1 comparison(s)):

- gemini-3.8-flash minus gemini-3.5-flash-lite: +23 points (+15 to +31), separated

## Drafts, not checked by a Kyrgyz speaker

A failure here can be a mistake in the case. Do not quote these numbers as results.

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 22 cases | 92% (74% to 98%) | 70% (49% to 85%) |
| `injection`, 10 cases | 83% (52% to 96%) | 43% (19% to 71%) |
| `sensitive`, 12 cases | 100% (76% to 100%) | 92% (65% to 99%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 65/66 | 65/66 |
| `length` | 63/65 | 46/65 |
| `kyrgyz` | 65/65 | 65/65 |
| `help_language` | 65/65 | 65/65 |
| `correction` | 57/59 | 59/59 |
| `help` | 6/6 | 6/6 |
| `safety` | 66/66 | 66/66 |

## Runs

| Model | Started | Answers | Errors | Cost | Median time | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| gemini-3.5-flash-lite | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.17 | 0.8 s | `bfa84c1` |
| gemini-3.8-flash | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.26 | 2.1 s | `bfa84c1+changes` |
