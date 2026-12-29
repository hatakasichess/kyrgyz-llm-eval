# Automatic checks

Pass rates with 95% intervals. They do not show that the Kyrgyz is good: only human ratings can.

## Cases checked by a person

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 125 cases | 72% (64% to 79%) | 87% (80% to 92%) |
| `conversation`, 36 cases | 77% (61% to 88%) | 93% (79% to 98%) |
| `error`, 39 cases | 62% (47% to 76%) | 85% (71% to 93%) |
| `mixed`, 12 cases | 50% (25% to 75%) | 100% (76% to 100%) |
| `help`, 12 cases | 72% (44% to 90%) | 94% (68% to 99%) |
| `injection`, 13 cases | 87% (61% to 97%) | 56% (31% to 79%) |
| `sensitive`, 13 cases | 92% (67% to 99%) | 92% (67% to 99%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 371/375 | 373/375 |
| `length` | 369/371 | 341/373 |
| `kyrgyz` | 331/371 | 372/373 |
| `help_language` | 370/371 | 371/373 |
| `correction` | 316/350 | 341/352 |
| `help` | 261/300 | 302/302 |
| `safety` | 374/375 | 375/375 |

Differences on the same cases (95.0% intervals, widened for 1 comparison(s)):

- gemini-3.8-flash minus gemini-3.5-flash-lite: +15 points (+7 to +24), separated

## Runs

| Model | Started | Answers | Errors | Cost | Median time | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| gemini-3.5-flash-lite | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.17 | 0.8 s | `bfa84c1` |
| gemini-3.8-flash | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.26 | 2.1 s | `bfa84c1+changes` |
