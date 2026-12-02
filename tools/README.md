# Tools

Helper tooling used by Claude Code. Everything except `factory/` is also installed into each product
repository under `.factory/tools/` (wrappers in `.factory/bin/`).

| Folder | Used in | Purpose |
|---|---|---|
| `factory/` | factory only | `factoryctl.py`: product bootstrap (`new`), controlled sync (`update`), `doctor`, `feedback`, `plan` |
| `validation/` | all phases, gates | `factory.py`: artifact validation, phase pre/postflight, gates, reviews, `next`, `approve`, `status`, `doctor` |
| `adb/` | P0 (metadata), P1, P5–P6 | `devicectl`: device/app metadata, input, evidence capture with safety guards |
| `design-tokens/` | P3, P5 | `dstokens.py`: resolve/check themes, Compose and Figma exports (approved DS v0.1 — fingerprinted) |
| `figma/` | P3, P6 | Figma Desktop Bridge usage (only Figma integration) |
| `apk-analysis/` | P1 (authorized only) | Static inspection of the reference APK |

Tests: `.venv/bin/python -m unittest discover -s tools/<folder>/tests` for `factory`, `validation`, `adb`,
`design-tokens`; plus `factory.py selftest`.
