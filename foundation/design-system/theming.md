# Product theme customization

A product changes its identity through **one file**: `products/<slug>/03-design/theme.json` (schema
`foundation/schemas/theme.schema.json`, template in the product workspace). It extends `factory-default`, so it
lists only what differs. Components, tokens and tooling are shared and never copied into a product.

## What a theme can change
| Layer | Field | Options | Effect |
|---|---|---|---|
| Color | `color.seeds.{primary, secondary, tertiary, error, success, warning, info, neutral, neutralVariant}` | any `#RRGGBB` | regenerates all tonal palettes and so every light and dark role |
| Typography | `typography.brand`, `typography.plain` | font family names (bundled, OFL/Apache) | display/headline/titleLarge use brand; others plain |
| | `typography.scale` | compact · default · large | sizes ×0.94 / ×1 / ×1.08 |
| Shape | `shape.scale` | sharp · default · rounded | every corner token |
| Spacing | `spacing.density` | compact · default · comfortable | layout spacing ×0.875 / ×1 / ×1.125; component heights −4 / 0 / +4dp |
| Elevation | `elevation.style` | tonal · shadow · tonalShadow | how levels separate surfaces |
| Components | `components.<component>.<treatment>` | see `components.json` `$treatments` | e.g. `button.shape: pill`, `card.style: outlined`, `navigationBar.indicator: underline` |
| Escape hatch | `overrides` | `"color.light.surface": "{palette.neutral.99}"` | targeted override of a semantic or component token; each one needs a rationale in the brand brief |

Example (the `sample-alt` test fixture):
```json
{
  "meta": {"id": "sample-alt", "name": "Sample Alt (test fixture)", "version": 1},
  "extends": "factory-default",
  "color": {"seeds": {"primary": "#0F7A6C", "secondary": "#6B5E4E", "tertiary": "#8A4FB8"}},
  "typography": {"brand": "DM Serif Display", "plain": "DM Sans", "scale": "large"},
  "shape": {"scale": "sharp"}, "spacing": {"density": "compact"}, "elevation": {"style": "tonal"},
  "components": {"button": {"shape": "pill"}, "textField": {"style": "filled"},
                 "card": {"style": "outlined", "shape": "square"}, "topAppBar": {"alignment": "center"}}
}
```
Result in Figma, with no component edited: `review/img/retheme-sample-alt.png`.

## Workflow in P3 (design)
1. Write the brand brief (`03-design/brand-brief.md`): identity, distinctness from the reference (independence
   checklist), and font licenses.
2. Fill `03-design/theme.json`; run `factory.py check products/<slug>`. It runs the design check (references,
   treatment names, WCAG contrast in light and dark, targets). Fix every `DESIGN` error. If a seed fails contrast,
   change the seed; do not add overrides that weaken roles.
3. Figma: duplicate `AIF - Master Design System` as `<Product> – Design`, run
   `dstokens.py figma-script --theme products/<slug>/03-design/theme.json` through `figma_execute` in that file,
   switch the treatment variants that are variant-based (card style, text field style, top app bar alignment,
   list divider), and rename `Theme Review` to `Screens`.
4. Verify parity (G2-04): read the variables back and compare with `dstokens.py figma` output (0 mismatches).
5. Code (P5): `dstokens.py kotlin --theme products/<slug>/03-design/theme.json --package <pkg>.designsystem
   --out app/.../Theme.kt` (`compose-mapping.md`).

## Limits by design
- A theme cannot add components or change a component's anatomy. That is a design-system change (master, new
  review), not a product override.
- Fonts must be bundled in the app (offline-first) and licensed for distribution. Missing weights are substituted
  by the Figma importer and reported (e.g. DM Serif Display has only Regular).
- `overrides` are audited at G2. A theme that is mostly overrides means the system is missing a parameter, so
  raise it as a design-system change.
