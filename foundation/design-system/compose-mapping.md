# Design-to-Compose mapping

Generated theme: `dstokens.py kotlin --theme <id|path> --package <pkg>` → one Kotlin file (reference output:
`tokens/build/kotlin/FactoryDefaultTheme.kt`). The generator output is **compile-verified** (2026-12-02) by the Android
starter: `foundation/android-starter/` builds and runs it unchanged for `factory-default` and `sample-alt`
(`foundation/android-starter/verification/report.md`, closes DS gap G-1). Fonts are passed in as bundled `FontFamily`
objects (offline-first). The reference wrappers are in `foundation/android-starter/app/.../designsystem/component/`.

## Tokens → Compose
| Design token | Compose | Generated as |
|---|---|---|
| `color.<mode>.<M3 role>` (36 roles) | `MaterialTheme.colorScheme.<role>` | `lightColorScheme(...)` / `darkColorScheme(...)` |
| `color.<mode>.success/warning/info (+on, Container, onContainer)` | `LocalExtendedColors.current.success …` | `ExtendedColors` data class + `staticCompositionLocalOf` |
| `typography.<role>` (15) | `MaterialTheme.typography.<role>` | `<theme>Typography(brand, plain)` returning `Typography(...)` |
| `shape.corner.xs/sm/md/lg/xl` | `MaterialTheme.shapes.extraSmall … extraLarge` | `Shapes(RoundedCornerShape(...))` |
| `shape.corner.full` | `CircleShape` / `RoundedCornerShape(50)` | — |
| `spacing.*` | `LocalSpacing.current.insetMd …` | `Spacing` data class |
| `motion.*` | `tween(Motion.expandMillis, easing = Motion.expandEasing)` | `object Motion` |
| `state.*` opacities | handled by M3 components (ripple / state layers); custom components use `LocalIndication` | — |
| `elevation.levelN` | `tonalElevation` / `shadowElevation` on `Surface` (0, 1, 3, 6, 8, 12 dp) | from `elevation.style` |
| component treatments + density heights | `LocalComponentStyle.current.buttonCorner …` | `ComponentStyle` data class |

## Components → Compose
Wrap Material 3 components once in the product's `designsystem` package. Screens use only these wrappers, never
raw M3 components with hard-coded colors or shapes.

| Design component (Figma) | Compose implementation | Treatment wiring |
|---|---|---|
| Button / Filled · Tonal · Outlined · Text · Elevated | `Button`, `FilledTonalButton`, `OutlinedButton`, `TextButton`, `ElevatedButton` | `shape = RoundedCornerShape(style.buttonCorner)`, `Modifier.heightIn(min = style.buttonHeight)` |
| Icon Button / Standard · Filled · Tonal · Outlined | `IconButton`, `FilledIconButton`, `FilledTonalIconButton`, `OutlinedIconButton` | shape from `iconButtonCorner` |
| Text Field / Outlined · Filled | `OutlinedTextField`, `TextField` | `if (style.textFieldStyle == "filled") TextField else OutlinedTextField`; shape from `textFieldCorner` |
| Checkbox / Radio / Switch | `Checkbox` (`TriStateCheckbox` for indeterminate), `RadioButton`, `Switch` | — |
| Chip / Assist · Filter · Input | `AssistChip`, `FilterChip`, `InputChip` | shape from `chipCorner`, height `chipHeight` |
| Card / Elevated · Filled · Outlined | `ElevatedCard`, `Card`, `OutlinedCard` | chosen by `cardStyle`; shape `cardCorner` |
| List Item / 1–3 lines | `ListItem` (+ `HorizontalDivider` per `listDivider`) | height `listItemOneLineHeight` |
| Top App Bar / Start · Center | `TopAppBar`, `CenterAlignedTopAppBar` | chosen by `topAppBarAlignment` |
| Navigation Bar / Item | `NavigationBar`, `NavigationBarItem` | `navIndicator`: pill = default indicator; rounded/underline = custom `indicatorColor`/drawn indicator |
| Navigation Rail / Drawer (medium/expanded) | `NavigationRail`, `PermanentNavigationDrawer` via `NavigationSuiteScaffold` | — |
| Dialog / Snackbar | `AlertDialog`, `SnackbarHost` / `Snackbar` | dialog shape `extraLarge` |

## Rules
- No hard-coded `Color(…)`, `dp` corners or `sp` sizes in screens: lint/code review at G4 (`android-engineering.md`).
- Touch targets: keep M3's `minimumInteractiveComponentSize()`; custom clickables add it explicitly.
- Dark theme comes from `isSystemInDarkTheme()`. Dynamic color (Material You) is **off** by default, because it
  would replace the product identity. Enabling it is a product decision (`DEC`).
- `@Preview` every wrapper in light, dark and font scale 2.0.
