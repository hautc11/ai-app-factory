# Android starter (specification — not yet built)

A minimal, offline-first Android template copied into `products/<slug>/app/` at P5.
It will be built once the first product reaches G3, so it reflects real decisions.

## Planned contents
- Gradle Kotlin DSL, version catalog, JDK 17, single `app` module (multi-module optional).
- Compose + Material 3 theme generated from the product's `03-design/theme.json` by `tools/design-tokens/dstokens.py kotlin` (see `foundation/design-system/compose-mapping.md`).
- Navigation Compose, ViewModel, coroutines/Flow.
- Room + DataStore wiring; no networking stack.
- ktlint/detekt, unit test + Compose UI test examples.
- No `INTERNET` permission in the manifest.
- Placeholders: `applicationId`, app name, icon — replaced per product.

See `../standards/android-engineering.md`.
