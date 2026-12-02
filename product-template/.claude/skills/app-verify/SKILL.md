---
name: app-verify
description: P6 Verification with a self-correction loop — run the approved test cases, turn every failure into a BUG with evidence and root-cause analysis (implementation defects go back to /app-implement as task rework, max 3 fix iterations; test/spec defects become a CR; environment defects a blocker), retest, run a full regression, write the equivalence report (key flows on both apps), independence and verification reports, and prepare G4. Manual only; never edits app/ or approved expectations.
argument-hint: ""
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(./gradlew:*), Bash(.factory/bin/devicectl:*), mcp__figma-console__figma_get_status, mcp__figma-console__figma_capture_screenshot, Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-verify — P6 Verification

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root).

## Purpose
Prove that the implementation meets the approved expectations, behaves equivalently to the reference,
works offline and is independent of the reference. Prepares G4 (covers P5 + P6). Self-correction loop
(`lifecycle.md` §Defect rework):

```
Execute test → Pass? ─yes→ Record result ─────────────────────────────┐
                 └no→ Capture evidence → Root-cause analysis            │
                        → Implementation issue? ─yes→ Fix source (/app-implement, task rework)
                        │                              → Rebuild and retest (/app-verify) → Pass? …
                        └no→ Create CR (test/spec) or report blocker (environment)
All results recorded → Regression test (full run) → Prepare G4
```
`/app-next` drives the loop (`F next`: RCA, rework task, retest, regression, equivalence) one step per run.

## Required inputs
`01-discovery/evidence.yaml` (reference behavior for the equivalence report), `02-spec/spec.yaml`,
`04-architecture/test-plan.yaml`, `05-implementation/task-status.yaml`, `app/`. Reading: `.claude/rules/testing.md`, `independence-standard.md`, `.factory/foundation/schemas/test-results.schema.json`.
Optional (read only): `03-design/design-map.yaml` for a design ↔ build comparison via the Desktop Bridge.

## Prerequisites
`F preflight <p> --skill app-verify` passes: P5 `complete`; P6 startable. The brief's device is attached
(product test device, and the reference app on the brief's reference device for key-flow comparison).

## Allowed tools
`./gradlew` test/build tasks; `.factory/bin/devicectl` on the **product** app package and the brief's device
(manual cases, screenshots); `devicectl` on the **reference** package for key-flow comparison only, with the
limits of `/app-discover` (`reference-access.md`); read-only Figma Desktop Bridge screenshots; `F`; git (no push). Not allowed:
editing `app/` (P5 output), the test plan, or assertions; toggling device settings (airplane mode) without
the human's yes for that action.

## Steps
1. Protocol A. Read `F next <p> --json`: it names the loop step for this run (first run, RCA, retest,
   regression, equivalence, finish). Record the commit SHA under test; `git status` must be clean for `app/`.
2. **Execute** (first run, retest or regression): run the automated suites (`testDebugUnitTest`,
   `connectedDebugAndroidTest`, lint) and manual cases on the device with devicectl; map each result to its
   `TC` by test name. Append run `RUN-###` to `06-verification/test-results.yaml` (date, commit, device,
   `kind`: `targeted` for a retest of fixed defects' `TC`s, `regression` for a full run of **every** `TC`,
   results pass/fail/blocked/not_run).
3. **Each failure → defect.** Capture evidence (redacted screenshot/log of the **new** app in
   `06-verification/evidence/BUG-###_<desc>.<ext>`), then append `BUG-###` to `06-verification/defects.yaml`
   (`title`, `tc`, `task`, `found_in_run`, `evidence`, `status: open`). One defect per failing behavior;
   a defect that already exists gets the new run in its notes, not a new ID.
4. **Root-cause analysis** for each `open` defect without `rca`: `rca.class` + written `analysis`:
   - `implementation` → set every linked task `rework` in `05-implementation/task-status.yaml` (with
     `defects: [BUG-###]`), defect `fixing`; the fix is made by `/app-implement` (P5 stays `complete`).
   - `test` / `spec` (the approved expectation or test seems wrong) → never edit it: draft a `CR` with
     `/app-change` (or `F cr-new`), defect `status: cr`, `cr: CR-###`; stop for the human.
   - `environment` (device, emulator, tooling) → defect `blocked` with `blocker`; report and stop.
5. **Retest** a `fixed` defect: targeted run (step 2) of its `TC`s. Pass → `verified`, `verified_in_run`.
   Fail → back to `fixing` (tasks `rework` again) — `/app-implement` counts `fix_iterations`; after **3**
   fix iterations the defect becomes `blocked` with the history in `blocker`, and the human decides.
6. Airplane mode (G4-03): ask the human to enable it (or approve the exact adb command), rerun core flows
   `FL-…`, record result; restore on the human's yes.
7. **Equivalence report** `06-verification/equivalence-report.md`: one row per in-scope `F`, `FL`, `BR`:
   reference evidence (`EV-###`), new app result (`TC`/`RUN`), status `equivalent` |
   `intentionally_different` (cite the `DEC`/`CR`) | `missing`, and the `Coverage: N%` line. Execute the
   **key flows on both apps** on the brief's device (reference via devicectl within `reference-access.md`;
   product app) and fill the key-flow table. `missing` is never hidden: it is a defect (step 3).
8. `06-verification/independence-review.md`: implementation checklist (`independence-standard.md`) with
   evidence — merged manifest has no `INTERNET`, dependency list, unique applicationId, no reference
   resources/strings, visual identity.
9. **Regression**: when no defect is open/fixing/fixed/blocked, run the full suite once more as
   `kind: regression` after the last fix; every `TC` must pass (`REGRESSION`).
10. `06-verification/verification-report.md`: runs and counts, the defect table (BUG, class, iterations,
   outcome), every non-pass `TC` with cause and follow-up, offline result, `F check` integrity output.
11. Commit each loop step (`<slug>: P6 RUN-### …` / `BUG-### RCA` …) and stop when `F next` hands over to
   `/app-implement` or the human. Finish run: protocol C with `F postflight <p> --skill app-verify`; gate
   G4 via `.claude/skills/_shared/gate-procedure.md` §Prepare (P5 stays `complete`, P6 → `in_review`).

## Outputs
| Path | Contract |
|---|---|
| `06-verification/test-results.yaml` | ≥1 run; latest run is `kind: regression` with every `TC` passing (`TRACE_RESULTS`, `REGRESSION`) |
| `06-verification/defects.yaml` | every failure a `BUG` with evidence, RCA, linked `TC`/`T`, fix commits; none open at G4 (`DEFECTS`) |
| `06-verification/evidence/` | redacted defect evidence of the new app (may be empty) |
| `06-verification/equivalence-report.md` | a row per in-scope F/FL/BR, valid statuses, coverage line (`EQUIVALENCE`) |
| `06-verification/verification-report.md` | `phase: P6`; failures never omitted; self-review filled |
| `06-verification/independence-review.md` | checklist answered with evidence |
| `gates/G4.md` | `status: pending` |

## Evidence and traceability
`RUN → TC → F/FL/BR/NFR`; `F trace <p>` regenerates the matrix with latest results; report cites `RUN`,
`TC`, `FL`, `CR` IDs.

## Self-review checklist
- [ ] P6 exit criteria: self-correction loop closed (no open defect); full regression after the last fix
      passes; equivalence report complete with key flows on both apps; airplane-mode pass; independence review done.
- [ ] No approved expectation, assertion or test edited to pass; test/spec defects went to a `CR`.
- [ ] Every failure/blocked case reported with cause (G4-01).
- [ ] No approved artifact changed (`F check` shows no `APPROVAL`/`VERSION` errors).
- [ ] `F postflight --skill app-verify` and `F gatecheck --gate G4` pass.

## Independent review
Reviewer: `implementation-reviewer` (`.claude/agents/implementation-reviewer.md`), scope: verification results and independence review: completeness, honest failure reporting. Run per
`.claude/skills/_shared/review-procedure.md` after postflight passes and before gate preparation; the record
`reviews/app-verify-NN.md` must not be `fail`.

## Quality gate
G4 — `GX-01…06`, `G4-01…08`. Decided only by the human. G4 needs no open defect (`DEFECTS`) and a
passing regression run after the last fix (`REGRESSION`); a defect resolved by an approved CR is listed.

## Failure handling
Protocol D, plus: tests fail → the loop above (never fix code in `/app-verify`; `/app-implement` reworks the
task); 3 fix iterations without a pass → `blocked`, report to the human; device missing → `blocked` results
and an `environment` defect; disputed expectation → `CR`, stop.

## Stop conditions
Stop after each loop step that hands over (rework to `/app-implement`, CR or blocker to the human), after
G4 is prepared and committed, or on failure. Never edit `app/`; never start release work (`/app-release`).
