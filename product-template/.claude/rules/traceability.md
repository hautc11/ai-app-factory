# Traceability

- Every feature, screen, state, flow, business rule, entity, NFR, evidence item, task, test case,
  decision, question and change request has a stable ID from `.factory/foundation/standards/ids.yaml`.
- IDs are never reused or renumbered; approved items are descoped or superseded, not deleted.
- Links are recorded in the canonical YAML artifacts (link fields: `.factory/foundation/standards/traceability-standard.md`),
  forming the chain `EV → S/ST → F/FL/BR/E/NFR → T → TC → result`.
- Commits, code (KDoc / test names) and Markdown documents cite the IDs they implement, verify or discuss.
- The matrix is generated (`.factory/bin/factory trace` → `_views/traceability.md`), never maintained by hand.
- Coverage requirements (TR-01…TR-11) are checked by `.factory/bin/factory check` and at every gate.
