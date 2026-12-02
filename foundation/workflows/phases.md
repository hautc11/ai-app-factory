# Phase-based workflow

Every product moves through these phases in order. Artifacts go to `products/<slug>/<phase-dir>/`.
Gates are defined in `../quality-gates/gates.md`.

| Phase | Dir | Goal | Key exit artifacts | Gate |
|---|---|---|---|---|
| **P0 Intake & authorization** | `00-intake/` | Identify reference app, device, scope, permissions | `product-brief.md`, `authorization.md`, `STATUS.md` | **G0** |
| **P1 Reference discovery** | `01-discovery/` | Observe the reference app via ADB | `reference-inventory.md`, `screens/`, `flows.md`, `observations.md` | — |
| **P2 Functional specification** | `02-spec/` | Behavior-only spec: features, rules, data, UX flows, offline strategy | `functional-spec.md`, `data-model.md`, `ux-flows.md`, `offline-strategy.md` | **G1** |
| **P3 Product design** | `03-design/` | Independent brand, design system, screens in Figma | `brand-brief.md`, `tokens/`, `figma.md`, `screens/` exports | **G2** |
| **P4 Architecture & plan** | `04-architecture/` | Technical architecture and delivery plan | `architecture.md`, `adr/`, `backlog.md` | **G3** |
| **P5 Implementation** | `app/` + `05-implementation/` | Build the Android app | source in `app/`, `progress.md` | — |
| **P6 Verification** | `06-verification/` | Tests, spec parity, independence, offline checks | `test-report.md`, `parity-matrix.md`, `independence-review.md` | **G4** |
| **P7 Release preparation** | `07-release/` | Signed build, store listing, licenses | `release-notes.md`, `licenses.md`, `store-listing.md` | **G5** |

## Phase details

### P0 Intake & authorization
- Entry: human request naming the reference app (package) and device.
- Do: scaffold product folder; confirm device via `adb devices`; capture package version;
  record scope and whether static analysis is authorized (default: **not** authorized).
- Exit: G0 approved.

### P1 Reference discovery
- Entry: G0 approved.
- Do: dynamic exploration via ADB; screenshot every distinct screen/state; dump UI hierarchy;
  map navigation; record validations, empty/error states, settings. Static analysis only if authorized.
- Exit: inventory covers every reachable screen; open questions listed.

### P2 Functional specification
- Entry: P1 artifacts complete.
- Do: write behavior in own words — features, business rules, calculations, data entities,
  UX flows; decide offline strategy for any backend-dependent feature; list descopes.
- Exit: G1 approved.

### P3 Product design
- Entry: G1 approved.
- Do: brand brief with new name/identity; tokens in repo; Figma file via Figma Bridge MCP;
  design all spec'd screens/states from the spec (not from reference screenshots).
- Exit: G2 approved (includes independence review).

### P4 Architecture & plan
- Entry: G2 approved.
- Do: architecture per `../standards/android-engineering.md`; ADRs; backlog mapped to spec IDs.
- Exit: G3 approved.

### P5 Implementation
- Entry: G3 approved.
- Do: implement backlog in `app/`; every feature traces to a spec ID; keep `progress.md` current.
- Exit: backlog complete, builds green.

### P6 Verification
- Entry: P5 complete.
- Do: unit/UI tests; parity matrix spec ID → evidence; airplane-mode run; independence review of
  code, assets and strings.
- Exit: G4 approved.

### P7 Release preparation
- Entry: G4 approved.
- Do: release build config, third-party license list, store assets with the new identity.
- Exit: G5 approved.
