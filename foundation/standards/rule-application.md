# Rule application map

How each principle in `CLAUDE.md` is applied, where, and how it is enforced. Each topic is defined in
exactly one rule file; other files link to it instead of restating it.

| # | Principle | Rule file | Applies in | Produced / checked artifact | Enforced at |
|---|---|---|---|---|---|
| 1 | Evidence-driven analysis | `evidence.md` | P1, P2 (also P6 findings) | `OBS-###` evidence, basis label on every inventory/spec item, `Q-###` list | G1 (no unlabeled claims; unknowns resolved or descoped) |
| 2 | Spec-driven development | `spec-driven.md` | P2 defines; P3–P6 consume | Approved functional spec; gaps as `Q`/`CR` | G2, G3, G4 (no unspecified behavior) |
| 3 | Independent implementation | `independence.md` | P1 (static findings), P5, P7 | `authorization.md`, `licenses.md` | G4, G5 (independence checklist) |
| 4 | Design independence | `independence.md` | P3 | `brand-brief.md`, tokens, Figma screens | G2 (independence checklist) |
| 5 | Offline-first | `offline-first.md` | P2 (strategy), P4 (ADRs), P5 | `offline-strategy.md`, `ADR-###`, manifest permissions | G1, G3, G4 (airplane-mode run) |
| 6 | Test-driven verification | `testing.md` | P4 defines `TC`; P5 writes tests first; P6 reports | `test-plan.md`, tests, `test-report.md` | G3 (test plan), G4 (results) |
| 7 | Traceability | `traceability.md` | All phases | `traceability.md` matrix, IDs in commits/tests | Every gate (forward/backward links) |
| 8 | Phase isolation | `workflow.md` | All phases | Phase inputs/outputs per `phases.md`, `STATUS.md` | Phase start (inputs approved) and end (outputs complete) |
| 9 | Context independence | `artifacts-and-context.md` | All sessions | `STATUS.md`, `decisions.md`, committed outputs | Session start/end |
| 10 | Human approval | `quality-gates.md` | G0–G5, every `CR` | `gates/G<n>.md`, `changes/CR-###.md` | Before each gated phase |
| 11 | Self-review | `self-review.md` | Every output | `## Self-review` section | Before reporting done / preparing a gate |
| 12 | Safety | `safety.md`, `reference-access.md` | P1, P5, P6 (devices), all (git/files) | Device and test data named in `product-brief.md` | Each destructive action (explicit authorization) |
| 13 | No silent target changes | `spec-driven.md` | P5, P6 | `CR-###` for any change to approved spec / expected results | G4 (diff of approved artifacts vs CRs) |

## Precedence
If two rules seem to conflict: safety → human approval → independence → spec/change control → others.
Report the conflict to the human rather than resolving it silently.
