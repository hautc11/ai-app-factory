# Artifact conventions

- Location: `products/<slug>/<NN-phase>/...` (see `../templates/product-layout.md`).
- Product slug: lowercase kebab-case, the **new** product name (never the reference brand).
- Every Markdown artifact starts with a header block:
  ```
  ---
  product: <slug>
  phase: P<n>
  status: draft | in-review | approved
  updated: YYYY-MM-DD
  ---
  ```
- IDs for traceability: features `F-###`, business rules `BR-###`, screens `S-###`,
  flows `FL-###`, data entities `E-###`, decisions `ADR-###`. IDs never get reused.
- Screenshots: `S-###_<state>.png`, curated and redacted; raw captures stay git-ignored.
- Commit messages: `<slug>: P<n> <summary>`; gate files: `<slug>: G<n> prepared` / `G<n> decision`.
