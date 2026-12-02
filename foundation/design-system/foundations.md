# Foundations

Canonical values: `tokens/primitives.json`, `tokens/semantic.json`. Values shown are for `factory-default`. Resolved
values for any theme: `tokens/build/<theme>.resolved.json`.

## Color
**Tonal palettes.** Each theme gives seed colors: `primary`, `secondary`, `tertiary`, `error` are required;
`success`, `warning`, `info` are optional extensions; `neutral` and `neutralVariant` are derived from primary's hue
with chroma 4 and 9 unless seeded. A palette holds 25 tones
(0, 4, 6, 10, 12, 17, 20, 22, 24, 30, 35, 40, 50, 60, 70, 80, 87, 90, 92, 94, 95, 96, 98, 99, 100). Tone = CIELAB
L\*; hue and chroma come from the seed, and chroma is reduced only where sRGB cannot reach it. The seed itself
need not appear exactly in the palette.

**Roles** (Material 3 `ColorScheme` names, plus factory extensions):

| Group | Light tone | Dark tone |
|---|---|---|
| `primary` / `onPrimary` / `primaryContainer` / `onPrimaryContainer` (same for secondary, tertiary, error, success, warning, info) | 40 / 100 / 90 / 10 | 80 / 20 / 30 / 90 |
| `surface`, `background` / `onSurface`, `onBackground` | N98 / N10 | N6 / N90 |
| `surfaceDim` · `surfaceBright` | N87 · N98 | N6 · N24 |
| `surfaceContainerLowest … Highest` | N100, 96, 94, 92, 90 | N4, 10, 12, 17, 22 |
| `surfaceVariant` / `onSurfaceVariant` | NV90 / NV30 | NV30 / NV80 |
| `outline` / `outlineVariant` | NV50 / NV80 | NV60 / NV30 |
| `inverseSurface` / `inverseOnSurface` / `inversePrimary` | N20 / N95 / P80 | N90 / N20 / P40 |
| `scrim`, `shadow` | N0 | N0 |

Rules: text and icons use only the `on*` role of the surface they sit on. Containers are for emphasis, not
decoration. `outlineVariant` is decorative only (dividers), never a boundary that conveys meaning. Status colors
(`success`, `warning`, `info`, `error`) never carry meaning alone: pair them with an icon or text.

## Typography
Two families per theme: **brand** (display, headline, titleLarge) and **plain** (everything else). The baseline
pairs **Manrope** with **Inter** (both SIL OFL, bundled in the app; never downloaded at runtime).

| Role | Family | Weight | Size/Line (sp) | Role | Family | Weight | Size/Line |
|---|---|---|---|---|---|---|---|
| displayLarge | brand | 700 | 56/64 | titleMedium | plain | 600 | 16/24 |
| displayMedium | brand | 700 | 44/52 | titleSmall | plain | 600 | 14/20 |
| displaySmall | brand | 700 | 36/44 | bodyLarge | plain | 400 | 16/24 |
| headlineLarge | brand | 600 | 32/40 | bodyMedium | plain | 400 | 14/20 |
| headlineMedium | brand | 600 | 28/36 | bodySmall | plain | 400 | 12/16 |
| headlineSmall | brand | 600 | 24/32 | labelLarge | plain | 600 | 14/20 |
| titleLarge | brand | 600 | 22/28 | labelMedium / labelSmall | plain | 600 | 12/16 · 11/16 |

Theme `typography.scale`: compact 0.94 · default 1.0 · large 1.08. Sizes round to whole sp. Line heights round to a
4sp grid, with a floor of 1.1× (display, headline) or 1.2× (others). Minimum size is 11sp. All sizes are in `sp`, so
user font scaling applies (see accessibility).

## Spacing
4dp base grid; primitive steps `space.0–11` = 0, 2, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64.

| Semantic | Default | Use |
|---|---|---|
| `spacing.inset.xs/sm/md/lg` | 4 / 8 / 16 / 24 | padding inside containers |
| `spacing.gap.xs/sm/md/lg/xl` | 4 / 8 / 12 / 16 / 24 | space between siblings |
| `spacing.screenMargin.compact/medium/expanded` | 16 / 24 / 24 | horizontal screen margins per window class |
| `spacing.section` | 32 | between content sections |

Theme `spacing.density`: compact (×0.875, component heights −4dp), default, comfortable (×1.125, +4dp). Results
round to 2dp. Density never shrinks touch targets below 48dp.

## Shape
`shape.corner.none/xs/sm/md/lg/xl/full`, picked from the theme's `shape.scale`:

| Scale | none | xs | sm | md | lg | xl | full |
|---|---|---|---|---|---|---|---|
| sharp | 0 | 2 | 4 | 6 | 8 | 12 | 999 |
| default | 0 | 4 | 8 | 12 | 16 | 28 | 999 |
| rounded | 0 | 6 | 12 | 16 | 24 | 32 | 999 |

Compose mapping: `extraSmall = xs`, `small = sm`, `medium = md`, `large = lg`, `extraLarge = xl`.

## Elevation
| Level | Surface role | Shadow (dp) | Typical use |
|---|---|---|---|
| level0 | surface | 0 | flat content |
| level1 | surfaceContainerLow | 1 | elevated card, elevated button |
| level2 | surfaceContainer | 3 | navigation bar, scrolled top app bar |
| level3 | surfaceContainerHigh | 6 | menus, FAB |
| level4 | surfaceContainerHigh | 8 | hovered level3 |
| level5 | surfaceContainerHighest | 12 | modal surfaces |

Theme `elevation.style`: `tonalShadow` (both, default), `tonal` (no shadows), `shadow` (shadows only, all surfaces
`surface`). Prefer tonal separation in dark mode.

## Motion
| Token | Duration | Easing | Use |
|---|---|---|---|
| `motion.enterScreen` | 400 ms | emphasizedDecelerate (0.05, 0.7, 0.1, 1) | screen / sheet enter |
| `motion.exitScreen` | 200 ms | emphasizedAccelerate (0.3, 0, 0.8, 0.15) | screen / sheet exit |
| `motion.expand` | 300 ms | standard (0.2, 0, 0, 1) | expanding containers |
| `motion.collapse` | 200 ms | standardAccelerate | collapsing containers |
| `motion.stateChange` | 150 ms | standard | selection, toggles |
| `motion.fade` | 100 ms | standard | content swaps |

Motion explains a change; it is never decorative only. Honor the system "remove animations" setting (see
accessibility).

## State layers
Interactive elements show a state layer in their **content color**: hover 8%, focus 10%, pressed 10%,
dragged 16%. Disabled: content `onSurface` at 38%, container `onSurface` at 12%. Focus also draws a 3dp
`secondary` focus ring outside the component.
