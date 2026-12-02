# Android starter — verification report

Date 2026-12-02 · prepared by claude-code · device: Android emulator `emulator-5554` (Pixel 9a AVD, Android 16,
API 36, 1080×2424, 420 dpi) · Figma: `AIF - Master Design System` (key `SKmSMF5NvVJHskp5CdHuMP`) via Desktop Bridge,
read-only.

## 1. Build and tests
| Check | Result | Command |
|---|---|---|
| Debug build | pass | `./gradlew assembleDebug` |
| Release build (R8 minify, debug-signed) | pass, 2.1 MB APK | `./gradlew assembleRelease` |
| Unit tests | **10/10 pass** (TaskRules 4, TasksViewModel 6) | `./gradlew testDebugUnitTest` |
| Compose UI tests on emulator | **9/9 pass** (Showcase 3, Tasks screen 6) | `./gradlew connectedDebugAndroidTest` |
| Android Lint | 0 errors. 16 warnings: 15 newer-version notices, 1 `PluralsCandidate` | `./gradlew lintDebug` |
| Permissions in release APK | no `INTERNET`. Only the AndroidX-generated `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` | `aapt2 dump permissions` |
| Install + launch | pass (`am start -W` status ok) | `./gradlew installDebug` |
| Offline persistence | 2 tasks added (Add button, keyboard Done), app force-stopped and relaunched: both still listed | manual, adb |
| Generated Compose theme compiles (DS gap **G-1**) | **verified**. `GeneratedTheme.kt` from `dstokens.py kotlin` compiles and runs unchanged, for `factory-default` and `sample-alt` | builds above + §3 |

## 2. Showcase against the approved Design System
### Colors: device pixels = tokens = Figma variables
`sample_swatches.py` reads each `swatch_<role>` bounds through uiautomator. It decodes a screenshot and compares
the centre pixel of the color box with `tokens/build/factory-default.resolved.json`. The same roles were then compared
with the live Figma variables (`Color · Light`, `Color · Dark`, aliases resolved).

| Mode | Roles | Device vs tokens | Device vs Figma |
|---|---|---|---|
| Light | 23 | max channel Δ **0** | **0 mismatches** |
| Dark | 23 | max channel Δ **0** | **0 mismatches** |

Raw output: [`swatches-light.txt`](swatches-light.txt), [`swatches-dark.txt`](swatches-dark.txt).

### Component metrics (dp, device layout bounds against Figma default variants)
| Component | Figma | Device | Verdict |
|---|---|---|---|
| Button (filled) | 40 h, corner 12 | 48 node, 40 visual | match. The node includes M3's 48dp touch target (A11Y rule); the visual is 40 |
| Icon button | 40 | 48 node | match (same reason) |
| Chip (assist) | 32 h, corner 8 | 48 node, 32 visual | match (same reason) |
| Checkbox / Radio | 48 | 48 | match |
| Switch | 52 × 48 | 52.2 × 48 | match |
| Text field (outlined + supporting) | 80 (56 field + 16 support) | 84.2 | match. The field is 56. Compose reserves 8dp for the floating label and 4dp above the supporting text, where Figma uses an 8dp gap |
| Card (elevated / filled / outlined) | 152 / 152 / 154 | 152.8 each | match (outlined border drawn inside in Compose) |
| List item, one line | 56 | 56 | match (**after fix**, §4) |
| List item, two lines | 72 | 72 | match |
| List item, three lines | 108 | 88.4 | content-dependent. The sample text wraps to 3 supporting lines at Figma's 360dp width and to 2 lines at the device's 379dp width. Both follow the same padding rules |
| Top app bar | 64 | 64 | match |
| Navigation bar | 80 | 80 | match |

### Visual comparison
Showcase sections (button, icon button, text field, selection, chip, card, list item, top app bar, navigation bar,
color roles, typography) were checked against the Figma `Components` page (reference:
`../../design-system/review/img/core-components.png`, `theme-review-default.png`). Variants, states (enabled,
disabled, selected, error, indeterminate), the type scale (Manrope display/headline/titleLarge, Inter others) and the
light/dark schemes match. Elevated button and card shadows follow the `tonalShadow` style (DS gap G-2: shadows are
effects in Figma, elevation in code).

| Light | Dark |
|---|---|
| ![](img/showcase-light-1.png) | ![](img/showcase-dark-1.png) |
| ![](img/showcase-light-2.png) | ![](img/showcase-dark-2.png) |
| ![](img/showcase-light-3.png) | ![](img/showcase-dark-3.png) |
| ![](img/showcase-light-4.png) | ![](img/showcase-dark-4.png) |
| ![](img/showcase-light-5.png) | ![](img/showcase-dark-5.png) |
| ![](img/showcase-light-6.png) | ![](img/showcase-dark-6.png) |

Tasks screen (sample feature): ![](img/tasks-light.png)

## 3. Project initialization
| Case | Result |
|---|---|
| `--package com.example.notes --app-name "Tom's Notes & Co"` (factory-default) | created. No `dev.aifactory` left; app name escaped for aapt; `assembleDebug testDebugUnitTest` **pass** |
| `--package org.sample.alt --theme sample-alt --with-room --allow-font-fallback` | created. `SampleAltTheme` wired, colors from sample-alt, Room + KSP; schema `app/schemas/…/1.json` exported; `assembleDebug testDebugUnitTest` **pass**; font fallback reported as a warning |
| `--theme sample-alt` without fonts | refused (exit 2) with instructions; the partial target directory removed |
| `--package Bad.pkg` | refused (exit 2) |

## 4. Problems found and fixed during verification
1. Test APK dependency conflict (`androidx.concurrent:concurrent-futures` 1.1.0 vs 1.2.0 required by androidx.test
   1.3). Fixed with a version **constraint** in `app/build.gradle.kts` (no new library).
2. ViewModel tests saw only the initial state: collectors ran on `runTest`'s standard dispatcher. The test harness
   now collects on an `UnconfinedTestDispatcher`. Assertions unchanged.
3. Touch-target test measured layout bounds (40dp button visual). It now measures **touch bounds** against the same
   48dp threshold (A11Y rule unchanged).
4. Status-bar inset applied twice (outer and inner scaffolds) → top bar pushed down by an extra status-bar height (~46dp). The outer scaffold now passes
   no content insets; top bars and the navigation bar handle system bars.
5. Showcase top-bar and navigation-bar samples also added system-bar insets. `AppTopAppBar`/`AppNavigationBar` now
   accept `windowInsets`; the inline samples pass none.
6. One-line list item with a trailing checkbox was 64dp (checkbox's own 48dp target) instead of 56dp.
   `AppListItem` now takes `onClick`/`role`. The row is the single toggle target and the checkbox is display-only
   (M3 list pattern, one target for accessibility). The Tasks rows use the same pattern; new UI test
   `tappingTheRowTogglesTheTask`.
7. Lint: `mipmap-anydpi-v26` renamed to `mipmap-anydpi` (minSdk 26); `mutableIntStateOf` for int state.

On-device input note: the emulator's floating keyboard toolbar covered the Add button during the manual check. That
was a test-harness artifact; adding works with the keyboard hidden and through the keyboard's Done action.

## 5. Not verified / open
- Physical device, tablet and foldable layouts; font scale 2.0 and TalkBack walkthrough (planned per product at P6).
- The `rounded` / `underline` navigation indicators and `compact` density on device (no shipped theme selects them).
- Figma comparison of components only specified in the DS (G-3, G-4).

## Self-review
| Criterion | Result | Note |
|---|---|---|
| Kotlin, Compose, M3, ViewModel, StateFlow, coroutines, version catalog | pass | §Stack in README |
| Stable, mutually compatible versions | pass | builds + tests in §1 and §3 |
| Offline-first, no network/analytics/ads | pass | no INTERNET in release APK |
| Room and DataStore without forcing dependencies | pass | DataStore default; Room only with `--with-room` (verified build) |
| DS components mapped to the approved DS | pass | §2 |
| Theme generated from canonical tokens | pass | `GeneratedTheme.kt` by `dstokens.py`, unchanged; pixel parity Δ0 |
| Light and dark | pass | §2 |
| Navigation, UI state, error handling, lifecycle | pass | README § Patterns, unit tests |
| Unit + Compose UI test examples | pass | 10 + 9 |
| Component showcase | pass | Components tab |
| Initialization mechanism | pass | §3 |
| No over-engineering | pass | single module, manual DI |
| Installed and launched on an available emulator | pass | §1 |
| Compared with the approved Figma DS | pass | §2, read-only |
| Approved DS files unchanged | pass | no fingerprinted file was edited |
