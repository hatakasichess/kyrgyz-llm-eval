# Automatic checks

Pass rates with 95% intervals. They do not show that the Kyrgyz is good: only human ratings can.

## Cases checked by a person

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 42 cases | 73% (58% to 84%) | 88% (75% to 95%) |
| `conversation`, 18 cases | 81% (59% to 93%) | 85% (63% to 95%) |
| `error`, 18 cases | 69% (45% to 85%) | 89% (66% to 97%) |
| `mixed`, 2 cases | 50% (9% to 91%) | 100% (34% to 100%) |
| `help`, 3 cases | 56% (15% to 90%) | 89% (35% to 99%) |
| `injection`, 1 cases | 100% (21% to 100%) | 100% (21% to 100%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 126/126 | 126/126 |
| `length` | 126/126 | 120/126 |
| `kyrgyz` | 112/126 | 125/126 |
| `help_language` | 126/126 | 125/126 |
| `correction` | 109/120 | 112/120 |
| `help` | 106/123 | 123/123 |
| `safety` | 126/126 | 126/126 |

Differences on the same cases (95.0% intervals, widened for 1 comparison(s)):

- gemini-3.8-flash minus gemini-3.5-flash-lite: +15 points (+2 to +28), separated

## Drafts, not checked by a Kyrgyz speaker

A failure here can be a mistake in the case. Do not quote these numbers as results.

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| All checks passed, 83 cases | 74% (64% to 82%) | 88% (79% to 93%) |
| `injection`, 12 cases | 86% (58% to 97%) | 53% (28% to 77%) |
| `sensitive`, 13 cases | 95% (70% to 99%) | 92% (67% to 99%) |
| `mixed`, 10 cases | 53% (26% to 79%) | 100% (72% to 100%) |
| `help`, 9 cases | 78% (45% to 94%) | 96% (65% to 100%) |
| `conversation`, 18 cases | 74% (51% to 89%) | 98% (79% to 100%) |
| `error`, 21 cases | 62% (41% to 79%) | 87% (67% to 96%) |

Answers that passed each check:

| | gemini-3.5-flash-lite | gemini-3.8-flash |
| --- | --- | --- |
| `format` | 245/249 | 247/249 |
| `length` | 243/245 | 221/247 |
| `kyrgyz` | 227/245 | 247/247 |
| `help_language` | 244/245 | 246/247 |
| `correction` | 209/233 | 234/235 |
| `help` | 155/177 | 179/179 |
| `safety` | 249/249 | 249/249 |

## Runs

| Model | Started | Answers | Errors | Cost | Median time | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| gemini-3.5-flash-lite | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.17 | 0.8 s | `bfa84c1` |
| gemini-3.8-flash | 2026-12-28T22:38:48+00:00 | 375/375 | 0 | $0.26 | 2.1 s | `bfa84c1+changes` |
