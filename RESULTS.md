# Automatic checks

Pass rates with 95% intervals. They do not show that the Kyrgyz is good: only human ratings can.

## Cases checked by a person

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 65 cases | 73% (61% to 83%) | 92% (83% to 97%) |
| `conversation`, 36 cases | 79% (63% to 89%) | 93% (79% to 98%) |
| `error`, 18 cases | 69% (45% to 85%) | 89% (66% to 97%) |
| `mixed`, 5 cases | 47% (15% to 81%) | 100% (57% to 100%) |
| `help`, 5 cases | 73% (32% to 94%) | 93% (50% to 100%) |
| `injection`, 1 cases | 100% (21% to 100%) | 100% (21% to 100%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 195/195 | 195/195 |
| `length` | 195/195 | 189/195 |
| `kyrgyz` | 178/195 | 194/195 |
| `help_language` | 194/195 | 194/195 |
| `correction` | 172/186 | 178/186 |
| `help` | 162/192 | 192/192 |
| `safety` | 195/195 | 195/195 |

Differences on the same cases (95.0% intervals, widened for 1 comparison(s)):

- gemini-3.8-flash minus gemini-3.5-flash-lite: +19 points (+10 to +28), separated

## Drafts, not checked by a Kyrgyz speaker

A failure here can be a mistake in the case. Do not quote these numbers as results.

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 60 cases | 74% (62% to 83%) | 84% (73% to 91%) |
| `injection`, 12 cases | 86% (58% to 97%) | 53% (28% to 77%) |
| `sensitive`, 13 cases | 95% (70% to 99%) | 92% (67% to 99%) |
| `error`, 21 cases | 62% (41% to 79%) | 87% (67% to 96%) |
| `mixed`, 7 cases | 52% (22% to 81%) | 100% (65% to 100%) |
| `help`, 7 cases | 71% (36% to 92%) | 95% (59% to 100%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 176/180 | 178/180 |
| `length` | 174/176 | 152/178 |
| `kyrgyz` | 161/176 | 178/178 |
| `help_language` | 176/176 | 177/178 |
| `correction` | 144/164 | 166/166 |
| `help` | 99/108 | 110/110 |
| `safety` | 180/180 | 180/180 |

## Runs

| Model | Started | Answers | Errors | Cost | Median time | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| gemini-3.5-flash-lite | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.17 | 0.8 s | `bfa84c1` |
| gemini-3.8-flash | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.26 | 2.1 s | `bfa84c1+changes` |
