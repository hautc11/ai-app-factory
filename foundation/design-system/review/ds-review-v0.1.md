---
review: DS-REVIEW-0.1
subject: AIF Master Design System v0.1 (foundation-level; no product)
status: approved
prepared_by: claude-code
prepared_at: 2026-12-02
approver: hautc11
decided_at: 2026-12-02
decision_notes: "Approved in chat by the user, verbatim: \"Approve\". No conditions stated; the gaps in section 4 remain open follow-ups."
figma_file: "AIF - Master Design System (key SKmSMF5NvVJHskp5CdHuMP)"
fingerprints:
  foundation/design-system/tokens/primitives.json: 3a7f81dc680279f84c6620544af6e2108b6c226e210a013895ce37a5d372cf67
  foundation/design-system/tokens/semantic.json: 1f0302f1dda41c689139f3524b0d509ce817cf17ada4705ff68696b7e41cdb8e
  foundation/design-system/tokens/components.json: 3095b13f5748814a25851716f93013973c45fd9ef96dcba1b482bd728e16e8a3
  foundation/design-system/tokens/themes/factory-default.json: 5a6ad0ffcfa0ad69b819e10c0672aac272eea21a10ee32db4d33d4160f485d8a
  foundation/design-system/tokens/themes/sample-alt.json: ad11044b3e6d0968a6ab60e0d6e210ab5a6f0c426f948313bd3ee602c788fd66
  foundation/schemas/theme.schema.json: 94d29e57ff6911e2f7a505748734c7f9c79bd220d15fa8b7bfc7b23aab23acbc
  tools/design-tokens/dstokens.py: de94b47fafd48ba0b19e4e83c5e6caac6c1825710316f6e050dfaebc70e32e74
  tools/design-tokens/figma-apply.js: b13dab8904d696f708a82c93490dc019403b910c73b8abb5b44fccddeaccb6e6
---
# Design System review — AIF Master Design System v0.1

**Decision requested:** approve, approve with conditions, or reject the Master Design System v0.1 as the baseline for
P3 of future products. Only a human decides; the agent leaves `status: pending`. After approval, changes to the
fingerprinted files go through a design-system change and a new review.

## 1. What was delivered
| # | Requested | Delivered | Where |
|---|---|---|---|
| 1 | Primitive, semantic, component tokens | 3 layers, DTCG-like `$value`/`{ref}`; palettes generated from seeds | `tokens/primitives.json`, `semantic.json`, `components.json` |
| 2 | Light and dark color schemes | 49 roles per mode (36 M3 + 12 success/warning/info + shadow); generated per theme | `semantic.json` → `build/*.resolved.json` |
| 3 | Typography, spacing, shape, elevation, motion | 15 type roles + 3 scales; 4dp spacing + 3 densities; 3 corner scales; 6 elevation levels × 3 styles; 6 motion tokens; state opacities | `foundations.md` |
| 4 | Reusable component inventory | 12 core components built and 13 more specified | `components.md` |
| 5 | Variants and interaction states | 89 variant components in 11 sets (+ Navigation Bar) with enabled / hovered / focused / pressed / disabled / selected / error states | Figma `Components` page |
| 6 | Accessibility and responsive requirements | A11Y-01…11, window size classes, navigation per class | `accessibility-and-layout.md` |
| 7 | Product theme customization mechanism | `03-design/theme.json` (schema + template), `extends`, seeds, fonts, scales, treatments, audited overrides; validated by `factory.py check` (`DESIGN`) | `theming.md`, `foundation/schemas/theme.schema.json` |
| 8 | Design-to-Compose mapping | Token and component mapping, plus a Kotlin theme generator | `compose-mapping.md`, `dstokens.py kotlin` |
| — | Canonical tokens in repo | yes | `foundation/design-system/tokens/` |
| — | Editable DS in the approved Figma file via Bridge | 3 pages, 201 variables, 15 text styles, 11 component sets, sample screens | `AIF - Master Design System` |
| — | Figma Free organization | 1 master file + 1 rotating product file; local `.fig` archive | `README.md` § Figma organization |

Framework changes that came with this work: the product artifact `03-design/tokens.json` (schema `tokens`) is replaced by
`03-design/theme.json` (schema `theme`). Updated: `workflow.yaml` (P3 output, P4 and P5 inputs), workspace template,
`gates.yaml` G2-04, `artifact-standard.md`, `rule-application.md`, `android-starter/README.md`. `factory.py` now runs
the design check on product themes (new selftest case).

## 2. Verification evidence
| Check | Result | How |
|---|---|---|
| Token references, cycles, theme validity | **pass** (both themes) | `dstokens.py check --all` |
| WCAG contrast: 33 role pairs + 19 component pairs, light and dark, both themes | **pass**. Lowest text pair: 4.98:1 (`inversePrimary` on `inverseSurface`, dark); lowest non-text pair: 3.48:1 (`outline` on `surfaceContainerHighest`, light) | `check` |
| Target sizes | **pass**; 3 notes: button 40dp, icon button 40dp and chip 32dp visuals need 48dp targets (handled by Compose `minimumInteractiveComponentSize`) | `check --verbose` |
| Unit tests | **23/23 pass** (color math, resolver, extends, treatments, density, overrides, invalid themes, exporters, build freshness) | `python3 -m unittest discover -s tools/design-tokens/tests` |
| Framework validators | `check-foundation`: 0 errors · `selftest`: **13/13** · `tools/adb` tests OK | `factory.py` |
| Generated outputs current | **pass** | `dstokens.py build --check` |
| Figma variables = repo (G2-04 parity) | **201/201 match** (values and aliases) | variable read-back diffed against `build/factory-default.figma.json` |
| Figma component binding audit | **286/286** solid paints bound to variables; **84/84** texts use text styles; 0 locked nodes; 0 missing fonts | node read-back on `Core Components` |
| Visual check | screenshots after each build step; the issues found were fixed (below) | `img/core-components.png`, `img/foundations.png`, `img/theme-review-default.png` |
| **Re-theme proof** | Applying `sample-alt` changed colors, fonts (DM Serif Display / DM Sans), corners (sharp, pill buttons), density (−4dp heights) and variant treatments (outlined card, filled field, centered top bar) **without editing any component**. Then restored; parity re-verified | `img/retheme-sample-alt.png` |
| Kotlin output compiles | **not verified**. No Android build exists in the repo yet | to be verified with the android-starter |

Screens:

![Core components](img/core-components.png)
![Theme review — factory-default light / dark](img/theme-review-default.png)
![Re-themed with sample-alt (no component edits)](img/retheme-sample-alt.png)

## 3. Figma: what worked, what did not (honest log)
Verified **supported** through the Desktop Bridge: create pages, variables, collections, aliases, variable scopes,
text styles, components, variants, component properties (TEXT/BOOLEAN), instances, instance overrides, binding
variables to fills, strokes, radius, size, padding and gap; screenshots; read-back.

Verified **limits** (Figma Free/Starter): **3 pages per file** (error on 4th), **1 mode per collection** (error on
`addMode`). So light and dark are separate collections, and the dark preview rebinds paints to `Color · Dark`.

Problems found and fixed during the build:
1. Paints bound with `setBoundVariableForPaint` lost their opacity, so state layers and disabled fills rendered solid. Fixed
   by re-applying the opacity after assignment; verified by read-back (0.08 etc.) and screenshot.
2. The first variable import timed out at 60 s but **kept running** and created duplicate text styles after a re-run.
   The duplicates (unused) were merged and deleted; 15 styles remain. Idempotent scripts and longer timeouts are now
   documented.
3. A partial Text Field component left by a failed script was removed before the rebuild.
4. Focused state layers were square under the focus ring; they are now bound to the component corner token.
5. The re-theme test applied `sample-alt` as a **delta** (only the variables whose values differ) instead of the
   full `figma-apply.js`, to stay inside the timeout. The full idempotent script ran for the initial import;
   treatment variant swaps were applied with `setProperties`.

## 4. Known gaps and proposed conditions
| # | Gap | Proposal |
|---|---|---|
| G-1 | Kotlin generator output not compile-verified | Verify when `foundation/android-starter` is built (before the first P5) |
| G-2 | Shadows (elevated button and card) are hard-coded effects, not variables (Figma variables cannot drive effect stacks on this plan) | Accept; `elevation.style` is applied in code. Product file adjusts effects if the theme uses `tonal` |
| G-3 | Navigation indicator treatments `rounded` and `underline`, icon button `Selected`, text field `Hovered`, interactive card/list states exist in tokens but are not built in Figma | Build when a product first selects them |
| G-4 | 13 components are specified only (dialog, snackbar, tabs, menu, bottom sheet, rail/drawer, FAB, progress, …) | Build in v0.2 or when the first product needs them |
| G-5 | Dark preview in Figma relies on paint rebinding (1 mode per collection) | Accept as a Free-plan workaround; code ships both schemes |
| G-6 | Chip and card action labels in sample screens show default property text | Cosmetic; set per product screen |
| G-7 | Prototype playback not tested | Manual check in P3 (`figma-capabilities.md`) |
| G-8 | Fonts: `factory-default` uses Manrope and Inter (OFL). Licenses must be listed per product in `07-release/licenses.md` | Product-level check at G5 |

## 5. Self-review
| Criterion | Result | Note |
|---|---|---|
| All 8 requested deliverables exist | pass | table §1 |
| Canonical tokens in `foundation/design-system/tokens/` as structured files | pass | JSON, validated by tooling + schema for themes |
| Material 3 principles as foundation, independent visuals | pass | M3 role and type names for Compose compatibility; own palette generation, seeds, fonts, corner/density scales, icon slots, copy |
| No specific product designed | pass | `factory-default` neutral; `sample-alt` labeled test fixture; sample screen uses placeholder copy |
| Distinct product identity without duplicating the library | pass | treatments + seeds + scales; re-theme proof |
| Figma: respected `figma-capabilities.md`; no unsupported operation claimed | pass | limits verified and reported; failures logged §3 |
| Core components first, verified before expanding | pass | Button verified by screenshot + bindings before building the other sets; each step screenshotted |
| Offline-first | pass | no network dependency; fonts bundled; dynamic color off by default |
| Independence | pass | no reference app involved; no third-party assets in the master |
| Existing production designs untouched | pass | only `AIF - Master Design System` was connected and modified (target pinned) |
| Validators and tests run | pass | §2 |
| Kotlin compile | n.a. (not run) | G-1 |

**Status: approved** by hautc11 on 2026-12-02 (chat: "Approve"). Later changes to the fingerprinted files go through a design-system change and a new review.
