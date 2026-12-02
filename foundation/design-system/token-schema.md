# Token schema (draft)

```json
{
  "meta": { "product": "<slug>", "version": "0.1.0" },
  "color": {
    "light": { "primary": "#RRGGBB", "onPrimary": "#RRGGBB", "surface": "#RRGGBB", "...": "" },
    "dark":  { "primary": "#RRGGBB", "...": "" }
  },
  "typography": { "fontFamily": { "brand": "", "plain": "" }, "scale": { "titleLarge": { "size": 22, "lineHeight": 28, "weight": 400 } } },
  "spacing": { "xs": 4, "sm": 8, "md": 16, "lg": 24, "xl": 32 },
  "radius":  { "sm": 4, "md": 8, "lg": 16, "full": 999 },
  "elevation": { "level0": 0, "level1": 1, "level2": 3 }
}
```
Names align with Material 3 color roles and type scale so tokens map directly to a Compose theme.
