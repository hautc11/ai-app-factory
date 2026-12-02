# Rule application map

How each principle in `CLAUDE.md` is applied, where, and how it is enforced. Each topic is defined in
exactly one rule file; standards hold the detailed specification; other files link instead of restating.
Validator codes refer to `tools/validation/factory.py check`.

| # | Principle | Rule | Standard / spec | Applies in | Artifacts | Enforced by |
|---|---|---|---|---|---|---|
| 1 | Evidence-driven analysis | `evidence.md` | `evidence-standard.md` | P1, P2 | `evidence.yaml`, `basis`/`confidence` on screens & spec items, `questions.yaml` | `BASIS`, `NO_UNKNOWN`; G1 |
| 2 | Spec-driven development | `spec-driven.md` | `workflow.yaml` | P2 defines; P3–P6 consume | `spec.yaml` (+ `functional-spec.md`) | `TRACE_TASKS`, `TRACE_TESTS`; G2–G4 |
| 3 | Independent implementation | `independence.md` | `independence-standard.md` | P1 (static findings), P5, P7 | `authorization.md`, `independence-review.md`, `licenses.md` | G4, G5 (manual) |
| 4 | Design independence | `independence.md` | `independence-standard.md`, `design-system/` | P3 | `brand-brief.md`, `tokens.json`, `design-map.yaml` | `TRACE_DESIGN`; G2 (manual) |
| 5 | Offline-first | `offline-first.md` | `android-engineering.md` | P2, P4, P5 | `spec.yaml` `offline`, `DEC` (dependency), manifest | `OFFLINE`, `DEPENDENCIES`; G1, G3, G4 |
| 6 | Test-driven verification | `testing.md` | `traceability-standard.md` | P4 defines; P5 tests first; P6 runs | `test-plan.yaml`, tests, `test-results.yaml` | `TRACE_TESTS`, `TRACE_RESULTS`; G3, G4 |
| 7 | Traceability | `traceability.md` | `ids.yaml`, `traceability-standard.md` | All | IDs in all YAML artifacts; `_views/traceability.md` | `IDS`, `TRACE_*`; every gate |
| 8 | Phase isolation | `workflow.md` | `workflow.yaml`, `lifecycle.md` | All | Mandatory inputs / outputs, `status.yaml` | `STRUCTURE`, `LIFECYCLE` |
| 9 | Context independence | `artifacts-and-context.md` | `artifact-standard.md` | All sessions | `status.yaml`, `decisions.yaml`, `questions.yaml` | Session start/end; `STRUCTURE` |
| 10 | Human approval | `quality-gates.md` | `lifecycle.md`, `gates.yaml` | G0–G5, every `CR` | `gates/G<n>.md`, `changes/CR-###.md` | `APPROVAL`, `LIFECYCLE` |
| 11 | Self-review | `self-review.md` | `gates.yaml` | Every output | `## Self-review` sections, gate self-review | `STRUCTURE` (section present); gates |
| 12 | Safety | `safety.md`, `reference-access.md` | `evidence-standard.md` (handling) | P1, P5, P6, all git/file ops | Test device/data in `product-brief.md` | Per-action human authorization |
| 13 | No silent target changes | `spec-driven.md` | `lifecycle.md` (invalidation) | P5, P6 | `CR-###`, artifact `version` | `APPROVAL`, `VERSION`, `STALE`; G4 |

## Precedence
If two rules seem to conflict: safety → human approval → independence → spec/change control → others.
Report the conflict to the human rather than resolving it silently.
