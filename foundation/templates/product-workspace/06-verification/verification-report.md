---
product: <slug>
artifact: verification-report
phase: P6
version: 1
status: draft
updated: YYYY-MM-DD
---
# Verification report

## Runs
Reference `RUN-` IDs in `test-results.yaml`; summarize pass/fail/blocked counts.
## Failures and blocked tests
Every non-passing `TC-` with cause and follow-up (fix, or `CR-` if the expectation is disputed).
## Offline verification
Airplane-mode run of core flows (`FL-`), device, result.
## Approved-artifact integrity
Output of `factory.py check` (no unapproved changes).

## Self-review
| Criterion | Result (pass/fail/n.a.) | Note |
|---|---|---|
| Phase exit criteria met (foundation/workflows/phases.md) | | |
| IDs valid and referenced items exist | | |
| Rules respected (evidence, independence, offline) | | |

