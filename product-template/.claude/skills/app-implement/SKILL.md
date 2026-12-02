---
name: app-implement
description: P5 Implementation, one backlog task per run — picks the next ready task (or the T-### given), bootstraps app/ on the first task, writes its TC tests first, implements, runs tests, commits, updates task-status.yaml, gets a light per-task review, then stops. When the last task is done it runs the full build, lint, tests, postflight and full implementation review and completes P5. Manual only.
argument-hint: "[T-###] [--batch N]"   # also P6 defect rework
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(.factory/bin/init-android:*), Bash(./gradlew:*), Bash(.factory/bin/devicectl devices:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-implement — P5 Implementation

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root). Gradle runs inside `<p>/app`.

## Purpose
Build the app exactly to the approved spec, design and plan, test-first, one reviewable task at a time,
so that every task is done with passing tests for its test cases. `/app-next` resumes it task by task
(`F next` returns `run_skill app-implement` with the next `task` while tasks remain).

## Required inputs
`02-spec/spec.yaml`, `03-design/theme.json`, `03-design/design-map.yaml`, `04-architecture/architecture.md`,
`04-architecture/backlog.yaml`, `04-architecture/test-plan.yaml` (G3 approved). Reading:
`.factory/foundation/android-starter/README.md`, `.factory/foundation/design-system/compose-mapping.md`,
`.factory/foundation/standards/android-engineering.md`, `.claude/rules/testing.md`, `offline-first.md`, `independence.md`.

## Prerequisites
`F preflight <p> --skill app-implement` passes: P4 approved; P5 startable — or **defect rework**: P5
`complete`, P6 `in_progress` and tasks in `rework` (preflight prints `defect rework during P6`). For instrumented tests, the
device named in the brief is attached (`devicectl devices`); never boot or wipe one.

## Allowed tools
Read/Write/Edit; `init_project.py`; `dstokens.py kotlin`; `./gradlew` (`assembleDebug`,
`testDebugUnitTest`, `connectedDebugAndroidTest`, `lintDebug`, `installDebug` on the brief's device);
`F`; git (no push). Never edit `.factory/foundation/android-starter/`, the design system, or approved P0–P4 artifacts.

## Steps
1. Protocol A (preflight; P5 `in_progress` on the first task).
2. Select the task: the argument `T-###`, else `F next <p> --json` → `task` (an `in_progress` task first,
   else the first `todo` in backlog order whose `depends_on` are all `done`). A given task whose
   dependencies are not `done` → stop and report. No ready task but tasks remain → report the blockers
   from `F next` and stop.
3. First task only: bootstrap `.factory/bin/init-android --target app --package <pkg> --app-name "<Name>"
   --theme 03-design/theme.json [--with-room] [--brand-font … --plain-font …]` with values from
   `architecture.md`/`DEC` (it refuses a theme with design errors); create `05-implementation/task-status.yaml`
   entries for every backlog task (`todo`). Commit `<slug>: P5 bootstrap app`.
4. The task: set `in_progress` → write the tests for each of its `TC` first (test name/KDoc names the
   `TC-###`; confirm red) → implement (green) → refactor → `./gradlew testDebugUnitTest` (+ the
   instrumented tests of its `ui` cases on the brief's device) → all green.
5. Light per-task review: launch `implementation-reviewer` with only the task ID, its `TC`s and the diff
   range (`git diff <before>..HEAD`); ask for blocking issues only (unspecified behavior, weakened tests,
   independence, offline). It returns findings in chat (no review record). Blocking → fix and repeat
   step 4–5; disputed → stop and ask.
6. Update task-status: `done`, `commits`, test references and the review result in `notes`. `F check <p>`.
   Commit `<slug>: P5 T-### <summary>`.
6a. **Defect rework** (task status `rework`, set by `/app-verify` for an `implementation` defect): read the
   defect(s) in `06-verification/defects.yaml` (evidence, RCA). Add a failing regression test for the defect
   when the existing `TC` test did not catch it (never weaken one), fix, run the task's tests. Then: task
   `done`; each defect `fixed`, `fix_iterations` +1, `fix_commits` += the commit. A defect already at 3
   iterations → do not fix again: set it `blocked` (`blocker` with the history) and stop for the human.
   Commit `<slug>: P5 T-### fix BUG-###`; P5 stays `complete`; the retest is `/app-verify`'s.
7. `--batch N`: repeat steps 2–6 for up to N tasks in this run, stopping early on any failure. Default N = 1.
8. If tasks remain: stop and report the task done, progress (`F status`) and the next task.
9. When every task is `done` (completion run): `./gradlew assembleDebug testDebugUnitTest lintDebug` (+
   `connectedDebugAndroidTest` on the brief's device) green; protocol C with `F postflight <p> --skill
   app-implement` (P5 evaluated as complete); the full independent review (below); P5 `complete`; commit.
   No gate here (G4 is prepared by `/app-verify`).

Rules while coding: DS wrappers and tokens only (no hard-coded colors/sizes); KDoc cites implemented IDs;
no `INTERNET` or dependency without an approved `DEC`; UI copy newly written; remove the sample `tasks`
feature when unused; replace the placeholder launcher icon with the brand-brief icon.

## Outputs
| Path | Contract |
|---|---|
| `app/` | product app from the starter; builds; tests pass |
| `05-implementation/task-status.yaml` | every backlog task listed, all `done` (`TASKS_DONE`); `rework` only while a P6 defect is open |
| `06-verification/defects.yaml` | rework only: `status: fixed`, `fix_iterations`, `fix_commits` of the reworked defects |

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
Reviewer: `implementation-reviewer` (`.claude/agents/implementation-reviewer.md`). Per task: a light
check (step 5, findings in task-status `notes`). Completion run: the full review of code vs approved
spec/design/test plan (tests-first, no unspecified behavior, independence) per
`.claude/skills/_shared/review-procedure.md` after postflight passes; the record
`reviews/app-implement-NN.md` must not be `fail`.

## Quality gate
None for P5 itself; reviewed with P6 at G4 (`G4-02` TASKS_DONE, `G4-04` implementation independence).

## Failure handling
Protocol D, plus: a test fails because the expected result seems wrong → never edit the test plan or
assertion; draft a `CR` and stop (`spec-driven.md`); task blocked → `blocked` with reason, continue other
tasks via `F next` or stop; build needs a new dependency → propose a `DEC`, stop until approved; device missing → run
JVM tests, record the instrumented gap, stop before completing.

## Stop conditions
Stop after one task (or N with `--batch N`) is committed, after the completion run sets P5 `complete`,
when the human asks, or on failure. Never run verification or
prepare G4 (`/app-verify`).
