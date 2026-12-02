---
name: app-design
description: P3 Product design — write the brand brief, define theme.json over the Master Design System, build the product's Figma file through the Figma Desktop Bridge only, design every spec'd screen state, export PNGs, map them in design-map.yaml and prepare gate G2. Manual only; stops at G2.
argument-hint: ""
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(.factory/bin/dstokens:*), mcp__figma-console__*, Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-design — P3 Product design

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root), `DS` = `.factory/bin/dstokens`.

## Purpose
Give the product its own identity and design every specified screen state from the spec, as a theme of
the approved Master Design System. Prepares G2.

## Required inputs
`00-intake/product-brief.md`, `01-discovery/screens.yaml`, `02-spec/spec.yaml`,
`02-spec/functional-spec.md` (G1 approved). Reading: `.factory/foundation/design-system/README.md`, `theming.md`,
`accessibility-and-layout.md`, `components.md`, `figma-capabilities.md`, `.factory/tools/figma/README.md`,
`.factory/foundation/standards/independence-standard.md`, `.claude/rules/independence.md`.
Do **not** use reference screenshots (`01-discovery/evidence/`) as design input.

## Prerequisites
`F preflight <p> --skill app-design` passes: P2 approved (G1 approved, fresh); P3 startable.
Figma desktop open with the product file and the Desktop Bridge plugin running.

## Allowed tools
Read/Write/Edit; `F`; `DS check|resolve|figma|figma-script`; `figma-console` MCP tools (Desktop Bridge).
Never: the official Figma MCP, Figma REST, the `figma-code-check` skill, editing
`.factory/foundation/design-system/` tokens or `dstokens.py`, writing to the master design-system Figma file,
deleting nodes the product file did not create without the human's yes.

## Steps
1. Protocol A.
2. `03-design/brand-brief.md`: new name usage, logo/icon concept, palette rationale, typography with
   licenses (bundled, OFL/Apache), voice for UI copy, every `overrides` rationale, independence checklist
   (`independence-standard.md` visual identity) answered with evidence.
3. `03-design/theme.json`: seeds, fonts, scales, treatments (`theming.md`). `DS check --theme <p>/03-design/theme.json`
   and `F check <p>` → no `DESIGN` errors; fix seeds rather than adding overrides.
4. Figma: `figma_get_status {probe: true}`; confirm `fileContext.fileName` is `<Product> – Design`
   (the human duplicates `AIF - Master Design System` into it if absent; ask). `figma_navigate {lock: true}`.
   Run `DS figma-script --theme …` through `figma_execute`; switch variant-based treatments.
5. Parity (G2-04): read variables back, compare with `DS figma --theme …`; 0 mismatches.
6. Design each in-scope screen state used by spec features/flows in the `Screens` section, named
   `S-###/ST-###`, using DS components only; screenshot-validate each (`figma_capture_screenshot`), check
   contrast ≥ 4.5:1, targets ≥ 48dp, font scaling.
7. Export PNGs to `03-design/screens/<S-###>_<ST-###>.png`; `03-design/design-map.yaml`: `figma_file`, one
   entry per state with `figma_node` and `export`.
8. Protocol C with `F postflight <p> --skill app-design`; gate G2 via
   `.claude/skills/_shared/gate-procedure.md` §Prepare.

## Outputs
| Path | Contract |
|---|---|
| `03-design/brand-brief.md` | `phase: P3`, independence checklist, font licenses, self-review |
| `03-design/theme.json` | schema-valid, `DS check` clean |
| `03-design/design-map.yaml` | ≥1 entry; every state used by an in-scope flow and every feature screen mapped (`TRACE_DESIGN`) |
| `03-design/screens/` | exported PNG per mapped state |
| `gates/G2.md` | `status: pending` |

## Evidence and traceability
Design-map links `S`/`ST` to Figma nodes and exports; brand brief cites `F`/`S` IDs and `DEC` for design
choices made by the human. No `EV` is created.

## Self-review checklist
- [ ] P3 exit criteria: spec'd states designed from the spec; tokens match Figma.
- [ ] Visual independence (G2-02): name, icon, palette, type, iconography, copy and layout differ from the reference.
- [ ] Accessibility (G2-03): contrast, 48dp targets, font scaling.
- [ ] Theme passes `DS check`; Figma variables match `DS figma` (G2-04).
- [ ] `F postflight --skill app-design` and `F gatecheck --gate G2` pass.

## Independent review
Reviewer: `design-reviewer` (`.claude/agents/design-reviewer.md`), scope: brand brief, theme, design map: visual independence, accessibility, DS conformance. Run per
`.claude/skills/_shared/review-procedure.md` after postflight passes and before gate preparation; the record
`reviews/app-design-NN.md` must not be `fail`.

## Quality gate
G2 — `GX-01…05`, `G2-01…04`. Decided only by the human.

## Failure handling
Protocol D, plus: bridge not connected / wrong file open → stop and ask the human to open the product file
and run the plugin; a needed component does not exist in the DS → record a `Q` (design-system change,
not a product override) and stop; contrast cannot be met with the chosen seed → change the seed.

## Stop conditions
Stop after G2 is prepared and committed, or on failure. Never write architecture or code (`/app-plan`).
