---
name: app-implement
description: P5 Implementation — create app/ from the Android starter with init_project.py and implement every backlog task tests-first against the approved test plan, tracking progress in task-status.yaml. Manual only; completes P5 without starting verification.
argument-hint: "[T-### to work on]"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(.factory/bin/init-android:*), Bash(./gradlew:*), Bash(.factory/bin/devicectl devices:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-implement — P5 Implementation

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root). Gradle runs inside `<p>/app`.

## Purpose
Build the app exactly to the approved spec, design and plan, test-first, so that every task is done with
passing tests for its test cases.

## Required inputs
`02-spec/spec.yaml`, `03-design/theme.json`, `03-design/design-map.yaml`, `04-architecture/architecture.md`,
`04-architecture/backlog.yaml`, `04-architecture/test-plan.yaml` (G3 approved). Reading:
`.factory/foundation/android-starter/README.md`, `.factory/foundation/design-system/compose-mapping.md`,
`.factory/foundation/standards/android-engineering.md`, `.claude/rules/testing.md`, `offline-first.md`, `independence.md`.

## Prerequisites
`F preflight <p> --skill app-implement` passes: P4 approved; P5 startable. For instrumented tests, the
device named in the brief is attached (`devicectl devices`); never boot or wipe one.

## Allowed tools
Read/Write/Edit; `init_project.py`; `dstokens.py kotlin`; `./gradlew` (`assembleDebug`,
`testDebugUnitTest`, `connectedDebugAndroidTest`, `lintDebug`, `installDebug` on the brief's device);
`F`; git (no push). Never edit `.factory/foundation/android-starter/`, the design system, or approved P0–P4 artifacts.

## Steps
1. Protocol A.
2. Bootstrap once (first task): `.factory/bin/init-android --target app --package <pkg>
   --app-name "<Name>" --theme <p>/03-design/theme.json [--with-room] [--brand-font … --plain-font …]` with
   values from `architecture.md`/`DEC`. It refuses a theme with design errors.
3. `05-implementation/task-status.yaml`: one entry per backlog task (`todo`).
4. Per task in `depends_on` order: `in_progress` → write the tests for its `TC` first (test name/KDoc
   names the `TC-###`; red) → implement (green) → refactor → `./gradlew testDebugUnitTest` (+ instrumented
   tests for `ui` cases) → commit `<slug>: P5 T-### <summary>` → `done` with `commits` and the test
   references in `notes`.
5. Rules while coding: DS wrappers and tokens only (no hard-coded colors/sizes); KDoc cites implemented IDs;
   no `INTERNET` or dependency without an approved `DEC`; UI copy newly written; remove the sample `tasks`
   feature when unused; replace the placeholder launcher icon with the brand-brief icon.
6. Final: `./gradlew assembleDebug testDebugUnitTest lintDebug` green; protocol C with
   `F postflight <p> --skill app-implement` (P5 evaluated as complete) → P5 `complete`. No gate here (G4 is
   prepared by `/app-verify`).

## Outputs
| Path | Contract |
|---|---|
| `app/` | product app from the starter; builds; tests pass |
| `05-implementation/task-status.yaml` | every backlog task listed, all `done` (`TASKS_DONE`) |

## Evidence and traceability
Commits cite `T-###`; tests name `TC-###`; KDoc cites `F/BR/FL`. Test references live in task-status
`notes` because `test-plan.yaml` is approved and may not be edited.

## Self-review checklist
- [ ] P5 exit criteria: all tasks done with passing tests for their `TC`.
- [ ] Tests written before or with the code; none skipped, disabled or weakened.
- [ ] No reference code/resources/strings; unique applicationId; no `INTERNET`.
- [ ] Lint clean; fonts bundled with licenses noted for P7.
- [ ] `F postflight --skill app-implement` passes.

## Independent review
Reviewer: `implementation-reviewer` (`.claude/agents/implementation-reviewer.md`), scope: code vs approved spec/design/test plan: tests-first, no unspecified behavior, independence. Run per
`.claude/skills/_shared/review-procedure.md` after postflight passes and before stopping; the record
`reviews/app-implement-NN.md` must not be `fail`.

## Quality gate
None for P5 itself; reviewed with P6 at G4 (`G4-02` TASKS_DONE, `G4-04` implementation independence).

## Failure handling
Protocol D, plus: a test fails because the expected result seems wrong → never edit the test plan or
assertion; draft a `CR` and stop (`spec-driven.md`); task blocked → `blocked` with reason, continue other
tasks or stop; build needs a new dependency → propose a `DEC`, stop until approved; device missing → run
JVM tests, record the instrumented gap, stop before completing.

## Stop conditions
Stop when P5 is `complete` and committed, when the human asks, or on failure. Never run verification or
prepare G4 (`/app-verify`).
