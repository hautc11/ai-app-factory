# Accessibility and responsive layout requirements

These are requirements for every product, checked at G2 (design) and G4/P6 (implementation). Items marked
**auto** are checked by `dstokens.py check` / `factory.py check`; the rest are review or test items.

## Accessibility
| ID | Requirement | How it is verified |
|---|---|---|
| A11Y-01 | Text and icon contrast ≥ 4.5:1 against its background, for all role pairs and component content/container pairs, in light **and** dark | **auto** (`contrast_pairs`, `component_pairs`) |
| A11Y-02 | Non-text boundaries that convey meaning (outline, active indicator) ≥ 3:1 | **auto** |
| A11Y-03 | Touch targets ≥ 48×48dp; visual size may be smaller (≥ 24dp) only with an expanded target | **auto** (sizes) + UI test |
| A11Y-04 | Font scaling up to 200% without truncating essential content or overlapping; layouts scroll instead of clipping; no fixed-height text containers | UI test at font scale 1.0 / 1.3 / 2.0 |
| A11Y-05 | Every interactive element has an accessible name (`contentDescription` / text); decorative images have none | code review + accessibility scanner |
| A11Y-06 | Visible focus (3dp focus ring) and logical focus order for keyboard / D-pad / switch access | manual test |
| A11Y-07 | Meaning is never carried by color alone (status = color + icon/text; errors include text) | design review |
| A11Y-08 | Motion respects the system animator duration scale and "remove animations"; no flashing > 3 Hz | code review |
| A11Y-09 | Disabled controls stay readable (38%) and are announced as disabled; errors are announced (live region) | manual TalkBack test |
| A11Y-10 | Minimum text size 11sp; body text ≥ 14sp; line height floors as in `foundations.md` | **auto** |
| A11Y-11 | Dark theme is complete (every screen state designed or reviewed in dark) | design review (Theme Review / Screens page) |

## Window size classes and layout
Based on the Android window size classes (width).

| Class | Width (dp) | Screen margin | Columns | Navigation | Content |
|---|---|---|---|---|---|
| Compact | < 600 | `screenMargin.compact` 16 | 4 | Navigation Bar (3–5 destinations) | single pane |
| Medium | 600–839 | `screenMargin.medium` 24 | 8 | Navigation Rail | single pane, max text width ~640dp, or list-detail when it helps |
| Expanded | ≥ 840 | `screenMargin.expanded` 24 | 12 | Navigation Rail or permanent Drawer | list-detail / supporting pane |

Rules:
- Use `WindowSizeClass` (Compose `currentWindowAdaptiveInfo()`), never device type or orientation, to switch layouts.
- Line length for body text is at most about 80 characters; center or constrain content on wide windows.
- Lists and grids reflow; nothing is clipped at 320dp width (smallest supported) or at 200% font scale.
- Bottom navigation destinations and their order stay the same across size classes (the bar becomes a rail).
- Edge-to-edge: draw behind system bars and apply `WindowInsets` padding. Content must not sit under the
  gesture area.
- Landscape and foldables follow the same width classes. Do not lock orientation unless the spec requires it.

## Figma
Product `Screens` pages show each screen state at 412×892 (compact). Designs for medium and expanded widths are
required only for screens the spec marks adaptive.
