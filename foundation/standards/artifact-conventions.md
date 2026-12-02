# Artifact conventions

- Location and layout: `../templates/product-layout.md`. Product slug: lowercase kebab-case of the
  **new** product name (never the reference brand).
- Every Markdown artifact starts with:
  ```
  ---
  product: <slug>
  phase: P<n>
  status: draft | in-review | approved
  updated: YYYY-MM-DD
  ---
  ```
- IDs: `.claude/rules/traceability.md`. Basis labels: `.claude/rules/evidence.md`.
- Evidence files: `OBS-###_<short-desc>.<ext>` (curated, redacted), indexed in the inventory.
- Screen exports: `S-###_<state>.png`.
- Commits: `<slug>: P<n> <summary>`; gates `<slug>: G<n> prepared|decision`; changes `<slug>: CR-### <summary>`.
