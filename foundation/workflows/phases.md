# Phase guide

**Normative:** dependencies, mandatory inputs and output contracts are in [`workflow.yaml`](workflow.yaml)
(paths relative to the product repository root; `products/<slug>/` in older text). Lifecycle, approvals and invalidation: [`lifecycle.md`](lifecycle.md).
Gate checklists: [`../quality-gates/gates.yaml`](../quality-gates/gates.yaml).

```
P0 ─G0─▶ P1 ─▶ P2 ─G1─▶ P3 ─G2─▶ P4 ─G3─▶ P5 ─▶ P6 ─G4─▶ P7 ─G5
                 └──────────────────▲ (P4 also reads the spec)
```

Every phase: read `status.yaml`, `decisions.yaml`, `questions.yaml` and the mandatory inputs; produce
only the declared outputs; self-review; run `factory.py check`; commit; update `status.yaml`.

| Phase | Purpose | Exit criteria (beyond schema validity and the gate checklist) |
|---|---|---|
| **P0 Intake & authorization** | Identify reference app, test device, scope, authorizations | Device reachable via `adb devices`; version captured; each static activity explicitly yes/no |
| **P1 Reference discovery** | Observe the reference app via ADB | Every reachable screen/state recorded with evidence; unreachable areas explained; unknowns are `Q`; exploration frontier empty or coverage accepted (`DEC`) |
| **P2 Functional specification** | Behavior-only spec | All in-scope items sourced; backend dependencies resolved via offline strategy; descopes decided |
| **P3 Product design** | Independent identity and screens in Figma (the human duplicates the master DS file into the product file; the bridge cannot duplicate files) | DC1 visual direction accepted, then one flow per checkpoint; every checkpoint accepted; spec'd states designed from the spec; tokens match Figma |
| **P4 Architecture, plan & tests** | Architecture, tasks, expected behavior | Every in-scope item has tasks and test cases; external dependencies decided |
| **P5 Implementation** | Build the app, tests first | All tasks done with passing tests for their `TC` (reopened as `rework` by P6 defects) |
| **P6 Verification** | Prove behavior, offline operation, independence | Self-correction loop: every failure a `BUG` with RCA; no open defects; full regression run passes; equivalence report complete; airplane-mode pass; independence review done |
| **P7 Release preparation** | Release build and store material | Reproducible build; licenses; new-identity listing |
