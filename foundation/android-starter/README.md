# AIF Android starter

A small, offline-first, single-module Android app that products copy into the product repository's `app/` at P5
(`workflow.yaml`). It is themed from the approved Master Design System (`foundation/design-system/`, v0.1) and
contains the architecture patterns, design-system components and test examples a product starts from.

Verification results: [`verification/report.md`](verification/report.md).

## Stack
| Area | Choice | Version |
|---|---|---|
| Build | Gradle wrapper, Kotlin DSL, version catalog (`gradle/libs.versions.toml`), JDK 17 | Gradle 9.5.0, AGP 9.3.3 (built-in Kotlin) |
| Language | Kotlin, Compose compiler plugin, kotlinx-serialization | 2.2.10 / json 1.9.0 |
| UI | Jetpack Compose, Material 3 | BOM 2026.02.01 |
| State | ViewModel, StateFlow, coroutines, `collectAsStateWithLifecycle` | lifecycle 2.11.0 |
| Navigation | Navigation Compose, type-safe `@Serializable` routes | 2.9.8 |
| Persistence | Preferences DataStore (default) · Room via `--with-room` (catalog entries only until enabled) | 1.1.7 · Room 2.8.4 + KSP 2.2.10-2.0.2 |
| Tests | JUnit 4, coroutines-test · Compose UI test, AndroidX test | — |
| SDK | `compileSdk`/`targetSdk` 37, `minSdk` 26 (products set `minSdk` from their brief) | — |

These versions are verified to build and test together (`verification/report.md`). Lint lists newer versions;
upgrade them as a set per product (`DEC`, category architecture), not one by one. The first build downloads the
dependencies from Google Maven / Maven Central (build time only; the app itself has no network access).

**Not included by default:** no `INTERNET` permission, no network library, analytics, crash reporting, ads or
remote config (`offline-first.md`); no DI framework (manual `AppContainer`); no `material-icons` (own original
icons in `AppIcons`); no multi-module split.

## Layout
```
app/src/main/java/dev/aifactory/starter/
  MainActivity.kt, StarterApplication.kt   single activity, edge-to-edge, theme mode from DataStore
  core/        AppContainer (manual DI, DataStore instance), UserMessage
  data/        settings (DataStore preferences) · tasks (Task, TaskRules, TaskRepository, DataStore JSON impl)
  designsystem/theme      GeneratedTheme.kt (generated, do not edit) · AppTheme · Fonts (bundled Manrope/Inter)
  designsystem/component  Buttons, Inputs, Containers, States — wrappers mapped to the DS (compose-mapping.md)
  designsystem/icon       AppIcons (original stroke vectors)
  feature/     tasks (sample feature) · settings (theme mode) · showcase (component showcase)
  navigation/  AppNavigation (bottom navigation + NavHost)
app/src/test/         unit tests (rules, codec, ViewModel)
app/src/androidTest/  Compose UI tests (showcase, tasks screen)
optional/room/        Room pattern files applied by init_project.py --with-room
init_project.py       project initialization (package, app name, theme, Room)
verification/         report, device screenshots, swatch sampler
```

## Patterns
| Pattern | Where | Notes |
|---|---|---|
| Offline-first repository | `TaskRepository` + `DataStoreTaskRepository` | Local store is the single source of truth; UI observes a `Flow`. Writes throw, ViewModel reports. |
| UDF / UI state | `TasksViewModel` → `TasksUiState` | One `StateFlow`, `stateIn(WhileSubscribed(5000))`, sealed `Loading/Error/Loaded`. |
| Error handling | `TasksViewModel` | Read errors → error state + retry (`flatMapLatest` on a retry trigger); write errors → `UserMessage` in state, cleared by `onMessageShown(id)` (no one-shot channels). Validation errors stay under the field. |
| Lifecycle | `TasksRoute`, `MainActivity` | `collectAsStateWithLifecycle`; draft text in `SavedStateHandle` (survives process death). |
| Navigation | `AppNavigation.kt` | Type-safe routes, `saveState`/`restoreState` per tab. |
| Business rules | `TaskRules` | Pure functions, unit-tested on the JVM. |
| Preferences | `SettingsRepository` | Theme mode System / Light / Dark. |
| Room (optional) | `optional/room/` | Same `TaskRepository` interface; schema export to `app/schemas`. |
| Accessible list rows | `AppListItem(onClick, role)` | The row is the single toggle target; checkboxes in rows are display-only. |

Design-system rules for screens: use only `designsystem` wrappers and `MaterialTheme`/`AppTokens` values, no
hard-coded colors, corners or text sizes (`compose-mapping.md`).

## Setup
Requirements: Android SDK with platform 37, JDK 17 (Android Studio's JBR works). Create `local.properties` with
`sdk.dir=…` or set `ANDROID_HOME`.

```bash
cd foundation/android-starter
./gradlew assembleDebug testDebugUnitTest      # build + unit tests
./gradlew connectedDebugAndroidTest           # Compose UI tests (emulator attached)
./gradlew installDebug                        # install; launch "AIF Starter"
./gradlew lintDebug
```
The **Components** tab is the showcase. Its **Dark** switch previews the dark scheme locally; the app-wide mode is
under **Settings**.

## Create a product app (`init_project.py`)
```bash
.factory/bin/init-android \   # in a product repo (factory: foundation/android-starter/init_project.py)
    --target app \
    --package com.example.notes --app-name "Notes" \
    --theme 03-design/theme.json \
    [--brand-font fonts/Brand.ttf] [--plain-font fonts/Plain.ttf] \
    [--with-room] [--application-id …] [--project-name …]
```
It copies the starter (without build output, `optional/` or itself) and then:
1. moves the sources to the new package and rewrites `namespace`, `applicationId`, `rootProject.name`, app name;
2. runs `dstokens.py check` on the theme (it refuses a theme with design errors), regenerates
   `GeneratedTheme.kt` with `dstokens.py kotlin`, points `AppTheme` at the generated `<Name>Theme`, and sets the
   window and launcher colors from the resolved `surface` / `primary` tokens;
3. installs fonts: Manrope/Inter are bundled; for any other family, pass the `.ttf`/`.otf` (offline-first). It
   stops unless you pass `--allow-font-fallback`, which keeps the bundled fonts for prototypes only;
4. with `--with-room`: adds KSP and Room, copies `optional/room/`, switches `AppContainer` to `RoomTaskRepository`,
   enables schema export to `app/schemas`.

The edits are anchored on `// starter:<name>` markers. Keep them when editing the starter. The script fails if a
marker is missing, and it removes a target directory it created when it fails. Afterwards: replace the
placeholder launcher icon, add font licenses to `licenses/` and `07-release/licenses.md`, and delete the sample
`tasks` feature when the product no longer needs it.

## Limitations
- **Treatments approximated in code:** M3 minimum sizes (button 40dp, text field 56dp, chip 32dp) mean `compact`
  density cannot shrink these components below them. Navigation indicator `rounded` / `underline` are approximated
  (no pill, active icon in `primary`). The DS theme picks `pill`, so the default theme is exact.
- **Showcase dark switch** themes only the showcase content; the system bars and bottom navigation follow the
  app-wide mode.
- **Fonts** are variable TTFs with one `Font` per weight. A static font supplied through `init_project.py` is used
  for every weight (bold is synthesized). Supply the real weights if the brand needs them.
- **Not included:** ktlint/detekt (the engineering standard lists them; add them at the first product's P4 so the
  rule set is decided once), baseline profiles, window-size-class layouts (`NavigationSuiteScaffold`), and the
  13 DS components that are only specified (G-4: dialog, snackbar styling, tabs, …). Snackbar uses the M3 default.
- **Domain layer:** none. `TaskRules` lives in `data/`. Add `domain/` when a product's rules outgrow one file.
- `sample_swatches.py` assumes a phone-sized screen (1080×2424 class) for its visible-area limits.

See `../standards/android-engineering.md` and `../design-system/compose-mapping.md`.
