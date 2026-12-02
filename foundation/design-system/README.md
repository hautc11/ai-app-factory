# AIF Master Design System

A reusable Android design system for every factory product. It uses **Material 3 interaction and accessibility
principles** (color roles, state layers, type roles, 48dp targets) with an **independent visual baseline**, and a
**theme mechanism**. Through a theme, each product gets its own colors, typography, corners, density, elevation style
and component treatments **without copying the component library**.

The baseline theme `factory-default` is neutral: no product uses it as its identity. Each product owns its identity
through its own theme (`independence.md`).

## Contents
| Document | What it defines |
|---|---|
| [`foundations.md`](foundations.md) | Color (tonal palettes, roles, light/dark), typography, spacing, shape, elevation, motion, state |
| [`components.md`](components.md) | Component inventory, anatomy, variants, interaction states, treatments |
| [`accessibility-and-layout.md`](accessibility-and-layout.md) | Contrast, targets, font scaling, focus, motion; window size classes and layout |
| [`theming.md`](theming.md) | Product theme customization mechanism (`03-design/theme.json`) |
| [`compose-mapping.md`](compose-mapping.md) | Design token / component → Jetpack Compose mapping |
| [`figma-capabilities.md`](figma-capabilities.md) | Tested Figma Desktop Bridge capabilities and Free-plan limits |
| [`review/`](review/) | Design-system review reports (approval records) |

## Token architecture
```
tokens/primitives.json   raw values: palette spec (tones), space, radius scales, sizes, type/spacing scales,
                         duration, easing, opacity, shadow                    — never used directly by components
tokens/semantic.json     roles: color.light/dark (M3 roles + success/warning/info), typography (15 roles),
                         spacing, shape.corner, elevation, motion, state       — what designers and code talk about
tokens/components.json   component tokens → semantic refs; $treatments = theme-selectable options
tokens/themes/*.json     factory-default (baseline) · sample-alt (test fixture, not a product)
tokens/build/            generated: <theme>.resolved.json, <theme>.figma.json, kotlin/<Theme>Theme.kt
```
References use `{path.to.token}`. Color palettes are **generated** from a theme's seed colors as tonal palettes
(tone = CIELAB L\*), so each role's contrast depends on its tone and not on its hue. That is why any seed color passes
the same contrast checks.

Tooling: `tools/design-tokens/dstokens.py` (stdlib only)
```bash
tools/design-tokens/dstokens.py check --all --verbose        # references, theme validity, WCAG contrast, targets
tools/design-tokens/dstokens.py build                        # regenerate tokens/build/ (build --check verifies)
tools/design-tokens/dstokens.py kotlin --theme products/<slug>/03-design/theme.json --package <pkg> --out …
tools/design-tokens/dstokens.py figma-script --theme <id|path> --out /tmp/apply.js   # run via figma_execute
python3 -m unittest discover -s tools/design-tokens/tests
```
`factory.py check` runs the same design check on a product's `03-design/theme.json` (code `DESIGN`).

## Source of truth
The repo tokens and theme are canonical. Figma and Compose are generated views of them. If Figma and the repo
diverge, the repo wins and Figma is re-synced (`figma-script`, idempotent). Gate check G2-04 compares them.

## Figma organization under the Free (Starter) plan
Verified limits (`figma-capabilities.md`): **3 pages per file**, **1 variable mode per collection**, no published
library. Decided strategy: **one master file and one rotating product file**.

| File | Pages | Purpose |
|---|---|---|
| `AIF - Master Design System` (permanent) | `Foundations` · `Components` · `Theme Review` | Library and baseline. Updated only through design-system changes. |
| `<Product> – Design` (one at a time) | `Foundations` · `Components` · `Screens` | **Duplicate** of the master. Re-themed with `figma-script --theme products/<slug>/03-design/theme.json`; treatment variants switched; `Theme Review` renamed to `Screens`. |

- Light and dark: two collections (`Color · Light`, `Color · Dark`) with identical role names. Components bind
  to `Color · Light`. A dark preview is the same instances with their paints rebound to `Color · Dark` (script in
  the review report). Code does not depend on this limit: Compose receives both schemes.
- When a product leaves P3 or is paused: keep a local `.fig` copy (File → Save local copy) in a git-ignored location
  or in the team's storage, record its path in `03-design/design-map.yaml`, then delete the product file to free
  the slot. The theme JSON can rebuild the file at any time.
- Library changes are made in the master first, then copied into the active product file (no library publishing).

## Status
v0.1, **approved** 2026-12-02: [`review/ds-review-v0.1.md`](review/ds-review-v0.1.md). Changes to the fingerprinted token files and tooling need a design-system change and a new review. The core component set is built and
verified. The remaining components (dialog, snackbar, tabs, menus, bottom sheet, navigation rail/drawer, progress, …)
are inventoried in `components.md` but not yet built in Figma.
