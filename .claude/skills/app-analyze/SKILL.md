---
name: app-analyze
description: P1 step 2 Reference analysis — model screens, states and navigation from the curated evidence with basis and confidence, run authorized static analysis only if authorization.md allows it, write the discovery report and complete P1. Manual only; never starts the spec.
argument-hint: <slug>
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.venv/bin/python tools/validation/factory.py:*), Bash(tools/adb/devicectl:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-analyze — P1 Reference discovery, step 2 (analysis)

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.venv/bin/python tools/validation/factory.py`,
`<p>` = `products/<slug>`.

## Purpose
Turn evidence into the reference app's screen/state/navigation model (`S`, `ST`) with explicit basis,
confidence and open questions, and report coverage. Completes P1.

## Required inputs
- Mandatory P1 inputs: `00-intake/product-brief.md`, `00-intake/authorization.md`.
- Step-1 output: `01-discovery/evidence.yaml` (≥1 `EV`) and `01-discovery/evidence/`.
- Local only: raw sessions in `<p>/reference-app/raw/` (to locate observations; never committed).
- Reading: `foundation/standards/evidence-standard.md`, `traceability-standard.md`, `ids.yaml`,
  `foundation/schemas/screens.schema.json`, `tools/apk-analysis/README.md` (only if static analysis is authorized).

## Prerequisites
`F preflight <p> --skill app-analyze` passes: P1 `in_progress` / `rejected` / `stale` (not `not_started`:
run `/app-discover` first); `evidence.yaml` has items; P0 approved.

## Allowed tools
Read/Write/Edit; `F`; `tools/adb/devicectl` with the same limits as `/app-discover` to close gaps (new
captures follow its curation steps). Static analysis (`apktool`, `jadx`, `aapt2`, `devicectl pull-apk`)
**only** for activities marked `yes` in `authorization.md`, `pull-apk` only after the human approves the
exact action; outputs only to git-ignored `reference-app/apk/` and `decompiled/`.

## Steps
1. Protocol A. Inventory `EV` items by screen.
2. Write `01-discovery/screens.yaml`: each screen `S-###` (name, purpose, `scope` from the brief) with
   states `ST-###` (globally numbered) and `navigation` (`from`/`to`). Each screen/state: `basis`
   (`observed` + `evidence`; `inferred` + `evidence` + `reasoning`; `unknown` + `questions`, confidence
   `low`) and `confidence` per `evidence-standard.md`.
3. Every gap or ambiguity → `Q-###` (`raised_in: P1`). Never fill an unknown with an assumption.
4. Authorized static analysis (optional): record findings in own words as new `EV` items of type
   `static_manifest` / `static_resource` / `static_code` with `authorization` naming the row. Never copy
   code, strings or resources into the repo.
5. Write `01-discovery/discovery-report.md`: method and sessions, coverage per area, unreachable areas with
   reasons, low-confidence items, open `Q` — citing IDs, not restating YAML.
6. `F trace <p>` (screens table) and protocol C: `F postflight <p> --skill app-analyze` → set P1
   `complete`. Commit `<slug>: P1 discovery model and report`.

## Outputs
| Path | Contract |
|---|---|
| `01-discovery/screens.yaml` | ≥1 screen, schema-valid, `BASIS` clean |
| `01-discovery/discovery-report.md` | template frontmatter `phase: P1`, self-review filled |
| `01-discovery/evidence.yaml` | only appended (gap captures, static findings) |

## Evidence and traceability
Chain `EV → S/ST`; `basis`/`confidence` on every item; unknowns link `Q`; static evidence carries
`authorization`. Report cites `S`, `ST`, `EV`, `Q` IDs.

## Self-review checklist
- [ ] P1 exit criteria: every reachable screen/state recorded with evidence; unreachable areas explained; unknowns are `Q`.
- [ ] No inference presented as observation; `low` confidence items listed in the report.
- [ ] Static evidence only for authorized activities; nothing from decompiled output committed.
- [ ] Scope of each screen matches the brief.
- [ ] `F postflight --skill app-analyze` passes with P1 evaluated as complete.

## Quality gate
None for P1 itself; reviewed with P2 at G1 (`G1-01` BASIS, `G1-02` TRACE_SPEC, `G1-06` redaction/authorization).

## Failure handling
Protocol D, plus: an activity is not authorized → skip it and note it; evidence gaps that need more capture
→ capture via devicectl or stop and suggest `/app-discover`; schema/BASIS errors → fix the model, not the evidence.

## Stop conditions
Stop when P1 is `complete` and committed, or on failure. Never write the spec (`/app-spec`) or start P2.
