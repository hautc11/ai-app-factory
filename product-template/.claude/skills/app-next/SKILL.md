---
name: app-next
description: Continue the product — determine the next phase step from persisted state (status.yaml, gates, reviews) and execute or resume it by reading that phase skill's SKILL.md directly. Stops at every human gate. Manual only.
argument-hint: "[--dry-run]"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Agent, Bash(.factory/bin/factory:*), Bash(.factory/bin/devicectl:*), Bash(.factory/bin/dstokens:*), Bash(.factory/bin/init-android:*), Bash(./gradlew:*), Bash(shasum:*), mcp__figma-console__*, Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git rev-parse:*), Bash(git add:*), Bash(git commit:*)
---
# /app-next — run or resume the next step

`F` = `.factory/bin/factory`, `<p>` = `.` (this product repository root).

## Purpose
Single entry point for normal operation: the human runs `/app-next`, the agent works out from the
repository alone which phase step is due and performs it with that phase skill's full instructions.
Skills cannot invoke each other, so this skill **reads** `.claude/skills/<skill>/SKILL.md` and follows it.

## Required inputs
`status.yaml`, `decisions.yaml`, `questions.yaml`, `gates/`, `reviews/`, `.factory/product.yaml`,
`.claude/skills/phase-skills.yaml`, git history; then everything the selected skill requires.

## Prerequisites
This is a product repository (`.factory/product.yaml` exists). `F next <p> --json` runs.

## Allowed tools
The union of the phase skills' tools (frontmatter), because it executes them; each selected skill's
own **Allowed tools** section still restricts what may be done in that step. No push, no approval.

## Steps
1. `F next <p> --json` → `{action, skill, phase, task, cr, checkpoint, reason, blockers}`. Report `reason`
   in one line. Checkpointed phases resume batch by batch: discovery (`/app-discover` while the exploration
   frontier is open), design (`checkpoint` DC<n>), verification (defect RCA, task rework via `/app-implement`
   with `task`, retest, regression, equivalence).
2. By `action`:
   | action | Do |
   |---|---|
   | `run_skill` | go to step 3 with `skill` (and `task` for `/app-implement`, `checkpoint` for `/app-design`) |
   | `apply_cr` | apply the approved `cr`: `.claude/skills/_shared/change-procedure.md` §Apply, then stop |
   | `invalidate` | `/app-review` invalidate procedure (mark stale), then stop |
   | `human_decision` | stop: name the pending gate/CR/design checkpoint and the command (`/app-approve` — with no arguments it picks the single pending item); do nothing else |
   | `blocked` | stop: list `blockers` verbatim (e.g. open `Q`, rejected gate needing rework instructions, stale gates) and what the human must do |
   | `done` | stop: all phases approved |
3. Read `.claude/skills/<skill>/SKILL.md` and `.claude/skills/_shared/phase-protocol.md` completely, then
   execute that skill from its step 1 (including its preflight with `--skill <skill>`), exactly as if
   the human had invoked `/<skill>`; for `/app-implement` pass `task` (one task per run, also P6 defect
rework), for `/app-design` the `checkpoint`. Arguments the
   skill needs (e.g. `/app-release <versionName>`) are asked for, not guessed.
4. With `--dry-run`: report steps 1–2 and the selected skill's prerequisites; execute nothing.
5. When the executed skill stops, stop too. Report what it reported and `F next <p>` for the following step.

## Outputs
Those of the executed skill (or review/gate record); none of its own.

## Evidence and traceability
As defined by the executed skill. The report quotes the `F next` decision so the choice is auditable.

## Self-review checklist
- [ ] The step came from `F next`, not from conversation memory.
- [ ] Exactly one skill step (or one review / one gate preparation) was executed.
- [ ] No gate decision was written; no pending, rejected or stale gate was bypassed.

## Quality gate
Never passes a gate. A pending gate always ends this skill with `human_decision`.

## Failure handling
`F next` fails or the product layout is invalid → stop; suggest `/app-status` and `/factory-doctor`.
Any failure inside the executed skill → that skill's Failure handling, then stop.

## Stop conditions
After one step, at any human decision, on any failure. Never loop into a second phase step in one run.
