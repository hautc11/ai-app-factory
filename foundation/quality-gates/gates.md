# Quality gates

Every gate requires an explicit human decision in `products/<slug>/gates/G<n>.md`
(template `../templates/gate-review.md`), prepared by the agent with evidence and self-review.
Rule: `.claude/rules/quality-gates.md`. All gates also check traceability links.

| Gate | After | Approver checks |
|---|---|---|
| **G0 Intake** | P0 | Reference app, test device and test data identified; scope clear; static-analysis authorization explicitly granted or denied |
| **G1 Specification** | P2 | Spec behavior-only; every item labeled and sourced; every inventory screen mapped; unknowns resolved or descoped; offline strategy covers backend features |
| **G2 Design** | P3 | All spec'd screens/states designed; tokens match Figma; visual independence checklist passes; contrast and touch targets |
| **G3 Architecture & tests** | P4 | Engineering standard met; ADR per external dependency; every in-scope item has tasks and test cases with expected results |
| **G4 Verification** | P6 | All test cases run, failures listed; offline run passes; implementation independence checklist passes; approved artifacts changed only via approved CRs |
| **G5 Release** | P7 | Reproducible release build; licenses listed; store listing uses new identity only |

Decision values: `PENDING` (agent) → `APPROVED` | `APPROVED_WITH_CONDITIONS` | `REJECTED` (human).
