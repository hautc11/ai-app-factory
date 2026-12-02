---
name: app-design
description: P3 Product design in checkpoints — DC1 visual direction (brand brief, theme.json over the Master Design System, 2-3 key screens) for a human checkpoint decision, then one flow per run (DC2..n) with screenshot review, through the Figma Desktop Bridge only; then design-map.yaml and gate G2. Manual only; one checkpoint per run.
argument-hint: "[DC<n>]"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(.factory/bin/dstokens:*), mcp__figma-console__*, Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-design — P3 Product design

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root), `DS` = `.factory/bin/dstokens`.

## Purpose
Give the product its own identity and design every specified screen state from the spec, as a theme of
the approved Master Design System — **one design checkpoint per run**, tracked in
`03-design/design-progress.yaml` (`lifecycle.md` §Checkpoints):
- **DC1 visual direction**: brand brief + theme + 2–3 key screens → `awaiting_review` → the human decides
  (`/app-approve DC1`: accepted | changes_requested). A lightweight checkpoint, not a gate.
- **DC2..n**: one in-scope flow (`FL`) per checkpoint, all its states, screenshots → `awaiting_review` → human.
- After every checkpoint is accepted and every in-scope `FL` is covered: design map, exports and G2.
`F next` resumes batch by batch (`checkpoint` in its output). A change of visual direction after DC1 is
rework (DC1 back to `changes_requested`, re-review later checkpoints); after G2 it needs `/app-change`.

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
1. Protocol A. Read `03-design/design-progress.yaml` and `F next <p> --json` (`checkpoint`): work only on
   that checkpoint. A checkpoint `awaiting_review` → stop (human decision). Flow checkpoints start only after
   DC1 is `accepted` (`DESIGN_PROGRESS`). Mark the checkpoint `in_progress` (create DC1 with
   `kind: visual_direction`; create `DC<n>` with `kind: flow` and its `flows: [FL-###]` when `F next` names it).
   `changes_requested`: read the human's `decision.statement` and rework exactly that.
**DC1 only (steps 2–5 and 2–3 key screens of step 6):**
2. `03-design/brand-brief.md`: new name usage, logo/icon concept, palette rationale, typography with
   licenses (bundled, OFL/Apache), voice for UI copy, every `overrides` rationale, independence checklist
   (`independence-standard.md` visual identity) answered with evidence.
3. `03-design/theme.json`: seeds, fonts, scales, treatments (`theming.md`). `DS check --theme <p>/03-design/theme.json`
   and `F check <p>` → no `DESIGN` errors; fix seeds rather than adding overrides.
4. Figma: `figma_get_status {probe: true}`; confirm `fileContext.fileName` is `<Product> – Design`
   (the human duplicates `AIF - Master Design System` into it if absent; ask). `figma_navigate {lock: true}`.
   Run `DS figma-script --theme …` through `figma_execute`; switch variant-based treatments.
5. Parity (G2-04): read variables back, compare with `DS figma --theme …`; 0 mismatches.
6. Design the checkpoint's screens — DC1: 2–3 key screens that set the direction; DC<n>: every state of its
   flow's steps — in the `Screens` section, named `S-###/ST-###`, using DS components only;
   screenshot-validate each (`figma_capture_screenshot`), check contrast ≥ 4.5:1, targets ≥ 48dp, font scaling.
7. Export PNGs to `03-design/screens/<S-###>_<ST-###>.png`; list them in the checkpoint's `screenshots`; add
   `03-design/design-map.yaml` entries (`figma_file`, `figma_node`, `export`) for the designed states.
8. **Checkpoint review:** set the checkpoint `awaiting_review`, `F check`, commit
   `<slug>: P3 DC<n> ready for review`, report the screenshots and what to look at, and **stop**. Only the
   human decides (`/app-approve DC<n>`, recorded by `F approve <p> --checkpoint DC<n>`); never set
   `accepted` / `changes_requested` yourself.
9. **After the last checkpoint** (`F next` no longer names one: all accepted, every in-scope `FL` covered):
   complete the design map, protocol C with `F postflight <p> --skill app-design`; gate G2 via
   `.claude/skills/_shared/gate-procedure.md` §Prepare.

## Outputs
| Path | Contract |
|---|---|
| `03-design/brand-brief.md` | `phase: P3`, independence checklist, font licenses, self-review |
| `03-design/theme.json` | schema-valid, `DS check` clean |
| `03-design/design-map.yaml` | ≥1 entry; every state used by an in-scope flow and every feature screen mapped (`TRACE_DESIGN`) |
| `03-design/screens/` | exported PNG per mapped state |
| `03-design/design-progress.yaml` | checkpoints DC1..n (schema `design-progress`); human decisions recorded by `F approve --checkpoint` |
| `gates/G2.md` | `status: pending` |

## Evidence and traceability
Design-map links `S`/`ST` to Figma nodes and exports; brand brief cites `F`/`S` IDs and `DEC` for design
choices made by the human. No `EV` is created.

## Self-review checklist
- [ ] P3 exit criteria: DC1 accepted first; every checkpoint accepted by the human; every in-scope `FL` in an
      accepted checkpoint (`DESIGN_PROGRESS`); spec'd states designed from the spec; tokens match Figma.
- [ ] Visual independence (G2-02): name, icon, palette, type, iconography, copy and layout differ from the reference.
- [ ] Accessibility (G2-03): contrast, 48dp targets, font scaling.
- [ ] Theme passes `DS check`; Figma variables match `DS figma` (G2-04).
- [ ] `F postflight --skill app-design` and `F gatecheck --gate G2` pass.

## Independent review
Reviewer: `design-reviewer` (`.claude/agents/design-reviewer.md`), scope: brand brief, theme, design map: visual independence, accessibility, DS conformance. Run per
`.claude/skills/_shared/review-procedure.md` after postflight passes and before gate preparation; the record
`reviews/app-design-NN.md` must not be `fail`.

## Quality gate
Checkpoints DC1..n: human decisions inside P3 (not gates). G2 — `GX-01…06`, `G2-01…05`. Decided only by the human.

## Failure handling
Protocol D, plus: bridge not connected / wrong file open → stop and ask the human to open the product file
and run the plugin; a needed component does not exist in the DS → record a `Q` (design-system change,
not a product override) and stop; contrast cannot be met with the chosen seed → change the seed.

## Stop conditions
Stop after one checkpoint is `awaiting_review` and committed, after G2 is prepared and committed, or on
failure. Never start the next checkpoint in the same run; never write architecture or code (`/app-plan`).
