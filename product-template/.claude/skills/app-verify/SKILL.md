---
name: app-verify
description: P6 Verification — run every test case of the approved test plan against the built app, record a test run, perform the airplane-mode and independence reviews, write the verification report and prepare gate G4. Manual only; reports failures instead of fixing code; stops at G4.
argument-hint: ""
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(./gradlew:*), Bash(.factory/bin/devicectl:*), mcp__figma-console__figma_get_status, mcp__figma-console__figma_capture_screenshot, Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-verify — P6 Verification

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root).

## Purpose
Prove that the implementation meets the approved expectations, works offline and is independent of the
reference. Prepares G4 (covers P5 + P6).

## Required inputs
`02-spec/spec.yaml`, `04-architecture/test-plan.yaml`, `05-implementation/task-status.yaml`, `app/`.
Reading: `.claude/rules/testing.md`, `independence-standard.md`, `.factory/foundation/schemas/test-results.schema.json`.
Optional (read only): `03-design/design-map.yaml` for a design ↔ build comparison via the Desktop Bridge.

## Prerequisites
`F preflight <p> --skill app-verify` passes: P5 `complete`; P6 startable. The brief's device is attached.

## Allowed tools
`./gradlew` test/build tasks; `.factory/bin/devicectl` on the **product** app package and the brief's device
(manual cases, screenshots); read-only Figma Desktop Bridge screenshots; `F`; git (no push). Not allowed:
editing `app/` (P5 output), the test plan, or assertions; toggling device settings (airplane mode) without
the human's yes for that action.

## Steps
1. Protocol A. Record the commit SHA under test; `git status` must be clean for `app/`.
2. Run all automated suites (`testDebugUnitTest`, `connectedDebugAndroidTest`, lint). Map each result to its
   `TC` by test name.
3. Execute manual cases on the device with devicectl; capture screenshots as run attachments outside the
   repo or in `06-verification/` only if referenced.
4. Airplane mode (G4-03): ask the human to enable it (or approve the exact adb command), rerun core flows
   `FL-…`, record result; restore on the human's yes.
5. `06-verification/test-results.yaml`: append run `RUN-###` (date, commit, device, a result for **every**
   `TC`: pass/fail/blocked/not_run).
6. `06-verification/independence-review.md`: implementation checklist (`independence-standard.md`) with
   evidence — merged manifest has no `INTERNET`, dependency list, unique applicationId, no reference
   resources/strings, visual identity.
7. `06-verification/verification-report.md`: runs and counts, every non-pass `TC` with cause and follow-up
   (fix in P5, or `CR` if the expectation is disputed), offline result, `F check` integrity output.
8. Protocol C with `F postflight <p> --skill app-verify`; gate G4 via
   `.claude/skills/_shared/gate-procedure.md` §Prepare (P5 stays `complete`, P6 → `in_review`).

## Outputs
| Path | Contract |
|---|---|
| `06-verification/test-results.yaml` | ≥1 run; latest run has a result for every `TC` (`TRACE_RESULTS`) |
| `06-verification/verification-report.md` | `phase: P6`; failures never omitted; self-review filled |
| `06-verification/independence-review.md` | checklist answered with evidence |
| `gates/G4.md` | `status: pending` |

## Evidence and traceability
`RUN → TC → F/FL/BR/NFR`; `F trace <p>` regenerates the matrix with latest results; report cites `RUN`,
`TC`, `FL`, `CR` IDs.

## Self-review checklist
- [ ] P6 exit criteria: all `TC` run; airplane-mode pass; independence review done.
- [ ] Every failure/blocked case reported with cause (G4-01).
- [ ] No approved artifact changed (`F check` shows no `APPROVAL`/`VERSION` errors).
- [ ] `F postflight --skill app-verify` and `F gatecheck --gate G4` pass.

## Independent review
Reviewer: `implementation-reviewer` (`.claude/agents/implementation-reviewer.md`), scope: verification results and independence review: completeness, honest failure reporting. Run per
`.claude/skills/_shared/review-procedure.md` after postflight passes and before gate preparation; the record
`reviews/app-verify-NN.md` must not be `fail`.

## Quality gate
G4 — `GX-01…05`, `G4-01…04`. Decided only by the human. A failing case does not block preparing G4,
but must be listed.

## Failure handling
Protocol D, plus: tests fail → record and report; do not fix code in P6 (the human decides whether P5
reopens); device missing → `blocked` results with cause; disputed expectation → draft `CR`, stop.

## Stop conditions
Stop after G4 is prepared and committed, or on failure. Never start release work (`/app-release`).
