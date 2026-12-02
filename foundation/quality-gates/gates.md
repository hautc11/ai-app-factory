# Quality gates

All gates require an explicit **human** decision recorded in `products/<slug>/gates/G<n>.md`
(template: `../templates/gate-review.md`). The agent prepares; the human decides.

| Gate | After | Approver checks |
|---|---|---|
| **G0 Intake** | P0 | Reference app & device identified; scope clear; static-analysis authorization explicitly granted or denied; legal/IP basis noted |
| **G1 Specification** | P2 | Spec complete & behavior-only; every screen in inventory mapped; offline strategy for each backend feature; descopes accepted |
| **G2 Design** | P3 | All spec'd screens/states designed; tokens in repo match Figma; independence checklist (visual) passes; accessibility basics (contrast, touch targets) |
| **G3 Architecture** | P4 | Architecture meets engineering standard; ADRs for key choices; backlog traces to spec IDs; permissions & dependencies justified |
| **G4 Verification** | P6 | Tests pass; parity matrix complete; offline run passes; independence checklist (implementation) passes |
| **G5 Release** | P7 | Release build reproducible; licenses listed; store listing uses new identity only |

## Decision values
`PENDING` (set by agent) → `APPROVED` | `APPROVED_WITH_CONDITIONS` | `REJECTED` (set by human).
