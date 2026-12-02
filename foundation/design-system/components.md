# Component inventory

Canonical tokens: `tokens/components.json`. Figma: `AIF - Master Design System` → page `Components` → section
`Core Components`. Status: **Built** = Figma component set bound to variables, verified by screenshot and node
read-back (review v0.1). **Specified** = tokens/spec only, not built in Figma yet.

## Rules for every component
- Colors come only from semantic roles. Sizes, corners and spacing come from component or semantic tokens. In Figma
  every solid paint is bound to a variable and every text uses a text style (audit: 286/286 paints, 84/84 texts).
- Interaction states: `Enabled`, `Hovered` (8%), `Focused` (10% + 3dp `secondary` ring), `Pressed` (10%),
  `Disabled` (38% / 12%). Selection components add `Selected` / `Error` as listed below.
- Minimum touch target 48×48dp. Smaller visuals (40dp button, 32dp chip, 18dp checkbox box) are expanded by
  the touch target (Compose `minimumInteractiveComponentSize`).
- **Treatments** are the product-variable parts. A theme selects them (`theme.components.<component>.<treatment>`);
  products never fork a component.

## Core components (Built)
| Component | Figma variant axes / properties | Variants | States | Treatments (theme-selectable) | Key tokens |
|---|---|---|---|---|---|
| **Button** | Variant × State; `Label`, `Leading icon` | Filled, Tonal, Outlined, Text, Elevated | Enabled, Hovered, Focused, Pressed, Disabled | `shape`: pill · rounded · square | height 40 (density), padding 24/16 with icon, labelLarge, corner |
| **Icon Button** | Variant × State | Standard, Filled, Tonal, Outlined | Enabled, Hovered, Focused, Pressed, Disabled (Selected: specified) | `shape`: circle · rounded | size 40, icon 24 |
| **Text Field** | Variant × State; `Label`, `Value`, `Supporting`, `Show supporting` | Outlined, Filled | Enabled, Focused, Error, Disabled (Hovered: specified) | `style`: outlined · filled; `shape`: soft · rounded | height 56, bodyLarge input, bodySmall label/supporting |
| **Checkbox** | Selection × State | Unchecked, Checked, Indeterminate | Enabled, Error, Disabled | — | box 18, target 48 |
| **Radio** | Selection × State | Unselected, Selected | Enabled, Disabled | — | ring 20, target 48 |
| **Switch** | Selected × State | Off, On | Enabled, Disabled | — | track 52×32, handle 16/24 |
| **Chip** | Variant × State; `Label` | Assist, Filter, Filter selected, Input | Enabled, Disabled (Hovered/Pressed: specified) | `shape`: rounded · pill | height 32, labelLarge |
| **Card** | Variant; `Title`, `Body`, `Show actions` | Elevated, Filled, Outlined | static (interactive states: specified) | `style`: elevated · filled · outlined; `shape`: rounded · large · square | padding inset.md, gap.sm |
| **List Item** | Lines; `Headline`, `Divider`, `Leading`, `Trailing` | One, Two, Three line | static (Pressed/Selected: specified) | `divider`: none · inset · full | heights 56/72/88 |
| **Top App Bar** | Alignment; `Title` | Start, Center | default (scrolled = surfaceContainer: specified) | `alignment`: start · center | height 64, titleLarge |
| **Navigation Item** | Active; `Label` | Active, Inactive | — | — | indicator 64×32 |
| **Navigation Bar** | component of 4 Navigation Item instances | — | — | `indicator`: pill (built) · rounded · underline (specified) | height 80, surfaceContainer |

Icons: components contain a neutral **Icon slot** (circle glyph). Products drop in their own icon set
(e.g. Material Symbols, Apache-2.0, listed in `07-release/licenses.md`). No icons ship with the master.

## Specified, not yet built in Figma
| Component | Tokens | Notes |
|---|---|---|
| Dialog | `dialog.*` (corner xl, surfaceContainerHigh, headlineSmall) | basic + full-screen |
| Snackbar | `snackbar.*` (inverseSurface, inversePrimary action) | single line, with action |
| Tabs | to add | primary / secondary |
| Menu / dropdown | to add | elevation level2 |
| Bottom sheet | to add | modal / standard, drag handle |
| Navigation rail / drawer | to add | medium / expanded windows (see layout) |
| FAB / extended FAB | to add | elevation level3 |
| Progress (linear / circular), slider, badge, divider, search bar, date/time pickers | to add | |

These follow the same rules: semantic roles, state layers and treatments in `components.json`. Each addition goes
through a design-system change and the review report.
