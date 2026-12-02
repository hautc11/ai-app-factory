---
product: <slug>
artifact: discovery-report
phase: P1
version: 1
status: draft
updated: YYYY-MM-DD
---
# Discovery report

## Summary
What was explored, on which device/app version, coverage achieved.

## Method
ADB commands and tools used; static analysis performed (only if authorized, cite authorization rows).

## Coverage
Screens/states found vs. suspected unreachable; reasons (login walls, paid features, …).

## Notable behaviors
Narrative of important behaviors, citing `S-`, `ST-`, `EV-` IDs. Itemized data lives in
`screens.yaml` / `evidence.yaml` — do not duplicate it here.

## Open questions
Reference `Q-` IDs from `questions.yaml`.

## Self-review
| Criterion | Result (pass/fail/n.a.) | Note |
|---|---|---|
| Phase exit criteria met (foundation/workflows/phases.md) | | |
| IDs valid and referenced items exist | | |
| Rules respected (evidence, independence, offline) | | |

