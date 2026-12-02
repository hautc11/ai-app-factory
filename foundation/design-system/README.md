# Design system foundation

Each product gets its **own** visual identity. This folder holds the shared *method*, not a shared brand.

Integration: **Figma Desktop Bridge only** (not the official Figma MCP), see `tools/figma/README.md`.
Tested capabilities and limits: [`figma-capabilities.md`](figma-capabilities.md).

## Source of truth
- Tokens are versioned in the repo: `products/<slug>/03-design/tokens.json`, validated by
  `foundation/schemas/tokens.schema.json` (Material 3 color roles and type scale names, so tokens map
  directly to a Compose theme).
- Figma mirrors the tokens (Variables / Styles). If they diverge, the repo wins; re-sync Figma.

## Figma Free constraints (verify against the current plan)
- Limited number of editable team-project files → one Figma file per product, pages for
  Foundations / Components / Screens.
- No published team libraries → components live in the product file itself.
- Variables have limited modes → light/dark may need separate collections or style sets.
- Dev Mode is unavailable → specs are exported/documented via the Figma Desktop Bridge into the repo.

## Figma file structure (per product)
1. `Cover` — product name, version, link to repo commit.
2. `Foundations` — color, type, spacing, radius, elevation (bound to Variables).
3. `Components` — Material 3–based components themed with product tokens.
4. `Screens` — one frame per screen state, named `S-###/ST-###`, mapped in `03-design/design-map.yaml`.

## Accessibility baseline
- Text contrast ≥ 4.5:1 (≥ 3:1 for large text); touch targets ≥ 48dp; support font scaling.
