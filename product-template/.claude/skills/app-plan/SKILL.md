---
name: app-plan
description: P4 step 1 Architecture and plan — write architecture.md on the Android starter and engineering standard, record architecture and dependency decisions, and break every in-scope spec item into backlog tasks. Manual only; leaves P4 in progress for /app-test-design.
argument-hint: ""
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-plan — P4 Architecture, plan & test cases, step 1 (architecture + backlog)

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root).

## Purpose
Decide how the app is built and split the work into traceable tasks. Test cases are step 2
(`/app-test-design`), which also prepares G3.

## Required inputs
`02-spec/spec.yaml`, `02-spec/functional-spec.md`, `03-design/theme.json`, `03-design/design-map.yaml`
(G1, G2 approved). Reading: `.factory/foundation/standards/android-engineering.md`,
`.factory/foundation/android-starter/README.md`, `.factory/foundation/design-system/compose-mapping.md`,
`.claude/rules/offline-first.md`, `.factory/foundation/schemas/backlog.schema.json`.

## Prerequisites
`F preflight <p> --skill app-plan` passes: P2 and P3 approved; P4 startable; no other phase active.

## Allowed tools
Read/Write/Edit/Glob/Grep, `F`, git (no push). No code generation, no `init_project.py` run (P5), no
device, no Figma writes.

## Steps
1. Protocol A.
2. `04-architecture/architecture.md`: modules/packages on the starter layout, UDF/MVVM, persistence
   (DataStore default, Room via `init_project.py --with-room`), navigation, DI (manual `AppContainer` default),
   theming via `dstokens.py kotlin`, applicationId/package (unique, not the reference's), minSdk from the
   brief, offline/backup/export, error handling, test strategy by level, risks.
3. Decisions: each architecture choice → `DEC` (category `architecture`). Any external service dependency or
   `INTERNET` permission → propose to the human; only an approved `DEC` (category `dependency`) allows it.
4. `04-architecture/backlog.yaml`: tasks `T-###` with `implements` (every in-scope F/FL/BR/E/NFR covered),
   `depends_on`, `decision`, `external_dependency`; first task = project bootstrap from the starter. Leave
   `tests` for step 2.
5. `F check <p>` (`TRACE_TASKS`, `DEPENDENCIES` may be warnings while in progress → fix them now).
6. `F postflight <p> --skill app-plan`; P4 stays `in_progress`; `next_actions: [/app-test-design]`; commit
   `<slug>: P4 architecture and backlog`.

## Outputs
| Path | Contract |
|---|---|
| `04-architecture/architecture.md` | `phase: P4`, cites `DEC`, `F`, `NFR`; self-review filled |
| `04-architecture/backlog.yaml` | ≥1 task; every in-scope F/FL/BR/E/NFR implemented; deps cite `DEC` |

## Evidence and traceability
`T.implements → F/FL/BR/E/NFR`; `T.decision → DEC`; no task without a spec item (no invented behavior;
purely technical tasks cite the `NFR`/`DEC` they serve).

## Self-review checklist
- [ ] Architecture meets `android-engineering.md` (G3-04) and reuses the starter.
- [ ] Every in-scope item has ≥1 task (G3-01); no task links an out-of-scope item.
- [ ] No external dependency without an approved `DEC` (G3-03); no `INTERNET`.
- [ ] `F postflight --skill app-plan` passes.

## Independent review
Reviewer: `plan-reviewer` (`.claude/agents/plan-reviewer.md`), scope: architecture and backlog: android-engineering standard, offline, task coverage. Run per
`.claude/skills/_shared/review-procedure.md` after postflight passes and before stopping; the record
`reviews/app-plan-NN.md` must not be `fail`.

## Quality gate
None yet; G3 is prepared by `/app-test-design` (`G3-01`, `G3-03`, `G3-04` concern this step).

## Failure handling
Protocol D, plus: the spec is ambiguous or incomplete → `Q` + stop (spec is approved; changes need a `CR`);
design lacks a needed state → `Q`/`CR` against P3, stop.

## Stop conditions
Stop after the backlog is committed or on failure. Never write test cases here, never start P5.
