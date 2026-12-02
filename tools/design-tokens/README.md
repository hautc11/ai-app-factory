# Design tokens tooling (`dstokens.py`)

Stdlib-only Python tool for the Master Design System (`foundation/design-system/`). It resolves themes, checks
tokens, and generates Compose and Figma outputs. Usage and architecture: `foundation/design-system/README.md`;
product workflow: `foundation/design-system/theming.md`.

| Command | Output |
|---|---|
| `check --all` / `check --theme <id|path>` | references, cycles, theme validity, WCAG contrast (light + dark, roles + components), target sizes, type floors |
| `resolve --theme T` | fully resolved token set (JSON) |
| `kotlin --theme T --package P` | Compose theme file (color schemes, extended colors, typography, shapes, spacing, motion, component style) |
| `figma --theme T` | variables / text-styles payload |
| `figma-script --theme T` | `figma-apply.js` with the payload inlined; run with `figma_execute` in the target Figma file only (idempotent) |
| `build [--check]` | regenerate / verify `foundation/design-system/tokens/build/` |

Tests: `python3 -m unittest discover -s tools/design-tokens/tests -v` (they also fail if `tokens/build/` is stale).
