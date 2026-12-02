# Changelog

Factory versions (`factory.yaml` `factory.version`). Master workflow changes are reviewed in
`docs/reviews/workflow-review-v<version>.md`; Master Design System releases in
`foundation/design-system/review/ds-review-v<X.Y>.md`.

## 0.3.0 — 2026-12-02 (workflow review pending: `docs/reviews/workflow-review-v0.3.0.md`)
1. **Discovery checkpoints**: `01-discovery/exploration-state.yaml` (schema `exploration-state`, PII-free):
   screens visited/pending, frontier of untried actions, edges, coverage per brief area, session log, last
   position. `/app-discover` explores one bounded batch per run and saves after every screen; `factory next`
   resumes it while the frontier is open; `/app-analyze` requires the frontier empty or coverage accepted by
   a human scope DEC (`EXPLORATION`, G1-07).
2. **Master Design System workflow**: `/factory-design-system` (tokens → `dstokens check/build` → Figma master
   sync via the bridge with file-name check → read-back parity → pending `ds-review-vX.Y.md`);
   `factoryctl ds-status|ds-review|ds-approve`; `new`/`update` refuse unapproved DS files;
   `check-foundation` errors on uncovered DS changes, warns on pending ones.
3. **Design checkpoints in P3**: `03-design/design-progress.yaml`; DC1 visual direction, then one flow per
   checkpoint with screenshot review; human decisions via `/app-approve DC<n>` (`factory approve
   --checkpoint`); G2-05 `DESIGN_PROGRESS`.
4. **P6 self-correction loop**: `06-verification/defects.yaml` (`BUG-###`, evidence, RCA class, linked TC/T,
   fix commits), task `rework` of a complete P5 while P6 works, 3 fix iterations then blocker, full regression
   (`kind: regression`) after the last fix; G4-05 `DEFECTS`, G4-06 `REGRESSION`.
5. **Simpler approval**: `factory pending`; `/app-approve` with no arguments decides the single pending item;
   `product.approver` registered at `/factory-new --approver`; the verbatim statement is always required.
6. **Factory updates vs approvals**: gate records store `factory_version`/`factory_commit`; `since:` on new
   outputs and checks; requirements added later are warnings for older approvals; `/factory-update`
   classifies tooling vs requirement changes and records `re_review_recommended` (never invalidates).
7. **Equivalence report**: `06-verification/equivalence-report.md` (row per in-scope F/FL/BR, status
   equivalent / intentionally_different + DEC/CR / missing, coverage %, key flows on both apps);
   G4-07 `EQUIVALENCE`, G4-08 (manual).

Migration: none required. Existing products keep their approvals; `/factory-update` installs the new
templates under `.factory/foundation/templates/` and reports re-review recommendations. New outputs of
phases already approved are warnings, not errors. `/factory-update --add-missing-seeds` creates the new
artifact files (`exploration-state.yaml`, `design-progress.yaml`, `defects.yaml`, `equivalence-report.md`,
`06-verification/evidence/`) from their templates without overwriting anything.

## 0.2.1
`/app-change` (traced CRs, `apply_cr` owned by `/app-next`), task-by-task `/app-implement`.

## 0.2.0
Factory and product repositories split; `product-template/`, `factoryctl` bootstrap/sync, `/factory-*` and
`/app-*` navigation skills, reviewer subagents.
