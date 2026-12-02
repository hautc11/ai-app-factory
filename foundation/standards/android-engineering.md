# Android engineering standard (baseline — refine at first product's P4)

- Language: Kotlin. UI: Jetpack Compose + Material 3 themed from product tokens.
- Architecture: single-activity, MVVM/UDF, layered `ui` / `domain` / `data`.
- Persistence: Room (relational), DataStore (preferences), app-private files. No remote backend.
- DI: Hilt or manual DI (decide via ADR).
- Build: Gradle Kotlin DSL, version catalog, JDK 17, `minSdk` set per product brief.
- Quality: ktlint/detekt, unit tests for domain rules (each `BR-###` has a test), Compose UI tests
  for critical flows, Android Lint clean on release.
- Offline: no `INTERNET` permission by default; backup/export via local files or SAF.
- Privacy: no analytics/ads/tracking SDKs without G3 approval.
