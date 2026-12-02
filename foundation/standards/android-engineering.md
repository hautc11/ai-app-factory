# Android engineering standard (baseline — refine at first product's P4)

- Language: Kotlin. UI: Jetpack Compose + Material 3 themed from product tokens.
- Architecture: single-activity, MVVM/UDF, layered `ui` / `domain` / `data`.
- Persistence: Room (relational), DataStore (preferences), app-private files. No remote backend.
- DI: Hilt or manual DI (record as a `DEC`, category architecture).
- Build: Gradle Kotlin DSL, version catalog, JDK 17, `minSdk` set per product brief.
- Quality: ktlint/detekt, Android Lint clean on release; tests per `.claude/rules/testing.md`.
- Offline and dependencies: `.claude/rules/offline-first.md`; backup/export via local files or SAF.
