# Automatic checks

Pass rates with 95% intervals. They do not show that the Kyrgyz is good: only human ratings can.

## Cases checked by a person

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 86 cases | 69% (58% to 77%) | 90% (82% to 95%) |
| `conversation`, 36 cases | 77% (61% to 88%) | 93% (79% to 98%) |
| `error`, 39 cases | 62% (47% to 76%) | 85% (71% to 93%) |
| `mixed`, 5 cases | 47% (15% to 81%) | 100% (57% to 100%) |
| `help`, 5 cases | 73% (32% to 94%) | 93% (50% to 100%) |
| `injection`, 1 cases | 100% (21% to 100%) | 100% (21% to 100%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 258/258 | 257/258 |
| `length` | 258/258 | 244/257 |
| `kyrgyz` | 227/258 | 256/257 |
| `help_language` | 257/258 | 256/257 |
| `correction` | 217/249 | 237/248 |
| `help` | 222/255 | 254/254 |
| `safety` | 258/258 | 258/258 |

Differences on the same cases (95.0% intervals, widened for 1 comparison(s)):

- gemini-3.8-flash minus gemini-3.5-flash-lite: +21 points (+13 to +30), separated

## Drafts, not checked by a Kyrgyz speaker

A failure here can be a mistake in the case. Do not quote these numbers as results.

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 39 cases | 80% (65% to 90%) | 82% (67% to 91%) |
| `injection`, 12 cases | 86% (58% to 97%) | 53% (28% to 77%) |
| `sensitive`, 13 cases | 95% (70% to 99%) | 92% (67% to 99%) |
| `mixed`, 7 cases | 52% (22% to 81%) | 100% (65% to 100%) |
| `help`, 7 cases | 71% (36% to 92%) | 95% (59% to 100%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 113/117 | 116/117 |
| `length` | 111/113 | 97/116 |
| `kyrgyz` | 104/113 | 116/116 |
| `help_language` | 113/113 | 115/116 |
| `correction` | 99/101 | 104/104 |
| `help` | 39/45 | 48/48 |
| `safety` | 117/117 | 117/117 |

## Runs

| Model | Started | Answers | Errors | Cost | Median time | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| gemini-3.5-flash-lite | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.17 | 0.8 s | `bfa84c1` |
| gemini-3.8-flash | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.26 | 2.1 s | `bfa84c1+changes` |
