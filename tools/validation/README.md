# Validation tooling (planned)

Lightweight checks to run before preparing a gate:
- required artifacts exist for the phase (per `foundation/workflows/phases.md`);
- Markdown header block present and `status` valid;
- IDs (`F-`, `BR-`, `S-` …) unique and cross-references resolve;
- gate file has evidence links and `Decision: PENDING` set only by the agent;
- no forbidden files staged (APKs, decompiled sources, keystores).

Not implemented yet — to be added when the first product reaches G1.
