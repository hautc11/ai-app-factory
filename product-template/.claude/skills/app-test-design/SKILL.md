---
name: app-test-design
description: P4 step 2 Test design — define test cases with steps and expected results for every in-scope feature, flow, rule and NFR before implementation, link them to backlog tasks, and prepare gate G3. Manual only; stops at G3.
argument-hint: ""
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-test-design — P4 Architecture, plan & test cases, step 2 (test plan)

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root).

## Purpose
Fix the expected behavior before any code exists (`.claude/rules/testing.md`). The approved test plan
becomes the verification baseline. Completes P4 and prepares G3.

## Required inputs
Mandatory P4 inputs (`spec.yaml`, `functional-spec.md`, `theme.json`, `design-map.yaml`) and step-1
outputs `04-architecture/architecture.md`, `04-architecture/backlog.yaml` (tasks present). Reading:
`.claude/rules/testing.md`, `.factory/foundation/schemas/test-plan.schema.json`, `traceability-standard.md`.

## Prerequisites
`F preflight <p> --skill app-test-design` passes: P4 `in_progress` / `rejected` / `stale`; backlog has tasks.

## Allowed tools
Read/Write/Edit/Glob/Grep, `F`, git (no push). No code, no device.

## Steps
1. Protocol A.
2. `04-architecture/test-plan.yaml`: test cases `TC-###` with `verifies` (every in-scope F/FL/BR/NFR),
   `level` (unit for rules, integration for persistence, ui for critical flows, manual only where automation
   is impractical, e.g. airplane-mode run), `preconditions`, `steps`, observable `expected`, `automated`.
   Derive expectations from the spec only. Include offline NFR cases (airplane mode, no `INTERNET`).
3. Leave `test_ref` empty: after G3 the plan is approved and P5 records test references in
   `05-implementation/task-status.yaml` instead.
4. Link `tests: [TC-…]` on the backlog tasks that implement what each case verifies.
5. `F check <p>`; `F trace <p>`; protocol C with `F postflight <p> --skill app-test-design` (P4 evaluated as
   in review); gate G3 via `.claude/skills/_shared/gate-procedure.md` §Prepare.

## Outputs
| Path | Contract |
|---|---|
| `04-architecture/test-plan.yaml` | ≥1 case; schema-valid; `TRACE_TESTS` clean |
| `04-architecture/backlog.yaml` | `tests` links added (still unapproved, same phase) |
| `gates/G3.md` | `status: pending` |

## Evidence and traceability
`TC.verifies → F/FL/BR/NFR`, `T.tests → TC`; `_views/traceability.md` regenerated. Every expected result
is traceable to a spec item; none is invented.

## Self-review checklist
- [ ] P4 exit criteria: every in-scope item has tasks and test cases; external dependencies decided.
- [ ] Every expected result is observable and unambiguous.
- [ ] Levels follow `testing.md`; manual cases justified.
- [ ] `F postflight --skill app-test-design` and `F gatecheck --gate G3` pass.

## Independent review
Reviewer: `test-design-reviewer` (`.claude/agents/test-design-reviewer.md`), scope: test plan: coverage of every in-scope F/FL/BR/NFR, verifiable expected results. Run per
`.claude/skills/_shared/review-procedure.md` after postflight passes and before gate preparation; the record
`reviews/app-test-design-NN.md` must not be `fail`.

## Quality gate
G3 — `GX-01…05`, `G3-01…04`. Decided only by the human.

## Failure handling
Protocol D, plus: a spec item cannot be tested as written → `Q`, or `CR` against the approved spec; stop.

## Stop conditions
Stop after G3 is prepared and committed, or on failure. Never write tests or code (`/app-implement`).
