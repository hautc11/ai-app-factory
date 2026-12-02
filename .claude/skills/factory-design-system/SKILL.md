---
name: factory-design-system
description: Change the AIF Master Design System through a reviewed, versioned release — edit tokens, run dstokens check/build, sync the master Figma file through the Figma Desktop Bridge (verifying the file name), read back for parity, then create a pending ds-review-vX.Y.md with fingerprints and self-review for human approval. Products receive it only after approval (/factory-update). Manual only.
argument-hint: <X.Y> "<change summary>"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.venv/bin/python tools/design-tokens/dstokens.py:*), Bash(.venv/bin/python -m unittest:*), Bash(.venv/bin/python tools/factory/factoryctl.py ds-status:*), Bash(.venv/bin/python tools/factory/factoryctl.py ds-review:*), Bash(.venv/bin/python tools/factory/factoryctl.py ds-approve:*), Bash(.venv/bin/python tools/validation/factory.py:*), mcp__figma-console__*, Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /factory-design-system — Master Design System change

`DS` = `.venv/bin/python tools/design-tokens/dstokens.py`, `C` = `.venv/bin/python tools/factory/factoryctl.py`,
`FX` = `.venv/bin/python tools/validation/factory.py`. Design system: `foundation/design-system/README.md`,
`theming.md`, `figma-capabilities.md`; Figma: `tools/figma/README.md`; maintenance:
`.claude/rules/factory-maintenance.md`.

## Purpose
Every change to the Master Design System (tokens, themes, component specs, `dstokens.py`, `figma-apply.js`,
the theme schema) becomes a new **version** with its own review record; only a human approves it. Until then
`factoryctl new/update` refuse to distribute the changed files and products keep the approved version.

## Required inputs
- Target version `X.Y` (greater than every `foundation/design-system/review/ds-review-v*.md`) and a change
  summary, from the human (or a `feedback/FB-###` item they point to).
- `C ds-status`: the approved version and its fingerprinted files.

## Prerequisites
- Factory `git status` clean except this change; `FX check-foundation` passes before starting.
- For the Figma step: Figma desktop with the master file open and the Desktop Bridge plugin running
  (`figma-console` MCP at user level). Without it, stop before step 5 and record "Figma not verified".

## Allowed tools
Token/doc edits in `foundation/design-system/` (not `review/ds-review-v*.md` of earlier versions), `DS`,
tests, `C ds-status|ds-review|ds-approve` (the last only with the human's statement), `figma-console` tools
on the master file only. Never: edit an approved review record (v0.1 included), the official Figma MCP or
REST, product files, push.

## Steps
1. `C ds-status`; read the approved record (`review/ds-review-v<approved>.md`) and the change request.
2. Edit tokens (`tokens/*.json`, `themes/*.json`), docs and, if needed, `dstokens.py` / `figma-apply.js` /
   `theme.schema.json` — no product-specific values (products override through `03-design/theme.json`).
3. `DS check --all` → 0 errors; `DS build` then `DS build --check`; `.venv/bin/python -m unittest discover
   -s tools/design-tokens/tests` green. Contrast/target failures → change seeds or tokens, never suppress.
4. `FX check-foundation`: the DS change shows as an **error** until a review record exists (step 7).
5. Figma master sync (Desktop Bridge only): `figma_get_status {probe: true}` → `fileContext.fileName` must be
   exactly **"AIF - Master Design System"** (else stop: never write to another file, never to a product
   file); `figma_navigate {lock: true}`; run `DS figma-script --theme factory-default` via `figma_execute`
   (idempotent); update components touched by the change; screenshot-validate each (`figma_capture_screenshot`).
6. Read-back parity: read all variables back and diff against `tokens/build/factory-default.figma.json`
   (values and aliases) → 0 mismatches; component binding audit (paints bound to variables, texts on text
   styles). Record counts.
7. `C ds-review --version X.Y [--include <new fingerprinted file>]…` → creates
   `review/ds-review-vX.Y.md` (`status: pending`, fingerprints of the current files, self-review skeleton).
   Fill §1 What changed, §2 Verification evidence (commands and counts from steps 3, 5, 6; anything not run
   is written as **not verified**), §3 Impact, and the self-review table. Update the version line in
   `foundation/design-system/README.md` ("vX.Y pending review").
8. `FX check-foundation` (now a warning: pending approval), `selftest`, all `tools/*/tests`. Bump
   `factory.yaml` version (minor for new tokens/components, patch for fixes). Commit
   `design-system: vX.Y ready for review` with the attribution trailer. Stop and ask the human for the decision.
9. Decision (only when the human states it in chat): `C ds-approve --version X.Y --decision
   <approved|approved_with_conditions|rejected> --approver "<their name>" --statement "<their words>"`
   (refuses stale fingerprints). Approved → update the README version line, commit
   `design-system: vX.Y decision`. Products receive it with `/factory-update` (P3 approved under the old DS
   gets "re-review recommended"; approvals stay valid). Rejected → rework from step 2 with a new version.

## Outputs
Changed DS sources, regenerated `tokens/build/`, the new `review/ds-review-vX.Y.md`, `factory.yaml` version bump.

## Evidence and traceability
The review record lists every fingerprinted file with its hash, the previous approved record, the Figma
file name verified, parity counts and screenshots (`review/img/`, git-ignored for products).

## Self-review checklist
- [ ] Earlier review records (v0.1 …) unchanged (`git diff --stat foundation/design-system/review/`).
- [ ] `DS check --all`, `build --check`, tests green; results quoted, not paraphrased.
- [ ] Figma file name verified before any write; parity read back; or Figma marked not verified.
- [ ] Fingerprints taken after the last change (`C ds-status` shows the pending version matching).
- [ ] No approval recorded without the human's verbatim statement.

## Quality gate
The DS review record is the gate for the Master Design System; only a human approves (`C ds-approve`).

## Failure handling
| Situation | Action |
|---|---|
| Bridge not connected / wrong file name | stop before writing; ask the human to open "AIF - Master Design System" and run the plugin |
| Parity mismatches | fix (re-run the idempotent script), re-read; never edit the build output to match |
| `ds-review` refuses (version not newer, nothing changed, record exists) | report verbatim |
| `ds-approve` refuses stale fingerprints | re-create the record with a new version after the last change |

## Stop conditions
After step 8 (awaiting the human), after a recorded decision, or on failure. Never distribute to products
from this skill.
