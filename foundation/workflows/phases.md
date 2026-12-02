# Phase-based workflow

Phases run in order. Paths are relative to `products/<slug>/`. Every phase also reads `STATUS.md`,
`decisions.md` and `traceability.md`, and ends with self-review, commit and a `STATUS.md` update.
Gates: `../quality-gates/gates.md`. Rules: `.claude/rules/` (map: `../standards/rule-application.md`).

| Phase | Required inputs | Outputs | Gate |
|---|---|---|---|
| **P0 Intake & authorization** | Human request (reference package, device) | `00-intake/product-brief.md`, `00-intake/authorization.md`, `STATUS.md`, `decisions.md`, `traceability.md` | **G0** |
| **P1 Reference discovery** | G0; P0 outputs | `01-discovery/reference-inventory.md`, `01-discovery/evidence/` (`OBS-###`), `01-discovery/flows.md` | — |
| **P2 Functional specification** | P1 outputs | `02-spec/functional-spec.md` (`F`,`BR`,`FL`,`E`,`NFR`), `02-spec/offline-strategy.md` | **G1** |
| **P3 Product design** | G1; spec | `03-design/brand-brief.md`, `03-design/tokens/tokens.json`, `03-design/figma.md`, `03-design/screens/` | **G2** |
| **P4 Architecture, plan & tests** | G2; spec, design | `04-architecture/architecture.md`, `04-architecture/adr/`, `04-architecture/backlog.md` (`T`), `04-architecture/test-plan.md` (`TC`) | **G3** |
| **P5 Implementation** | G3; all approved artifacts | `app/` (tests first per `TC`), `05-implementation/progress.md` | — |
| **P6 Verification** | P5 outputs; test plan | `06-verification/test-report.md`, `06-verification/independence-review.md`, updated `traceability.md` | **G4** |
| **P7 Release preparation** | G4 | `07-release/release-notes.md`, `07-release/licenses.md`, `07-release/store-listing.md` | **G5** |

## Exit criteria
- **P0** — device reachable via `adb devices`; package version captured; scope and static-analysis
  authorization explicitly stated (default: not authorized).
- **P1** — every reachable screen and state has an `S-###` with `OBS-###` evidence; unknowns are `Q-###`.
- **P2** — every spec item has a basis label and links to `S`/`OBS`; backend dependencies resolved in
  the offline strategy; descopes listed.
- **P3** — every spec'd screen/state designed from the spec; repo tokens match Figma; independence and
  accessibility checklists pass.
- **P4** — architecture meets `../standards/android-engineering.md`; every external dependency has an ADR;
  every in-scope `F`/`BR`/`FL` has ≥1 `T` and ≥1 `TC` with expected results.
- **P5** — all `T` done; each has passing tests for its `TC`; build and lint green.
- **P6** — all `TC` executed with results; airplane-mode run passes; independence review done;
  traceability matrix complete; approved artifacts changed only via approved `CR`.
- **P7** — reproducible release build; licenses complete; store assets use the new identity only.
