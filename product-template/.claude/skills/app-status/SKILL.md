---
name: app-status
description: Read-only product status — phase states, gates and approvals, reviews, open questions and change requests, blockers, factory version, validator summary and the next action. Manual only; changes nothing.
argument-hint: ""
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash(.factory/bin/factory status:*), Bash(.factory/bin/factory next:*), Bash(.factory/bin/factory check:*), Bash(.factory/bin/factory preflight:*), Bash(git log:*), Bash(git status:*)
---
# /app-status — where is the product?

`F` = `.factory/bin/factory`, `<p>` = `.` (this product repository root).

## Purpose
Answer "where are we, what blocks us, what is next?" from the repository alone, without changing anything.

## Required inputs
`status.yaml`, `decisions.yaml`, `questions.yaml`, `gates/`, `changes/`, `reviews/`,
`.factory/manifest.yaml` (factory version), git history.

## Prerequisites
None. Not a product repository → say so and point to `/factory-new` in the factory.

## Allowed tools
Read/Glob/Grep, `F status|next|check|preflight|pending`, `git log|status`. No Write/Edit, no commits, no device, no Figma.

## Steps
1. `F status <p>`: phase table, gates with approver/date, latest review per skill, open `Q`, open `CR`
   (pending = awaiting `/app-approve`; approved = awaiting application by `/app-next`), P5 task progress,
   `next_actions`, factory version/commit, the factory version each gate was approved under, and
   "re-review recommended" entries left by `/factory-update` (approvals stay valid; the human decides
   whether to raise a CR). Checkpoint progress: discovery frontier (`01-discovery/exploration-state.yaml`),
   design checkpoints (`03-design/design-progress.yaml`), open defects (`06-verification/defects.yaml`).
2. `F next <p>`: next action and blockers.
3. `F check <p>`: errors and warnings by code; highlight `APPROVAL`, `STALE`, `LIFECYCLE`, `REVIEW`,
   `EXPLORATION`, `DESIGN_PROGRESS`, `DEFECTS`, `REGRESSION`, `EQUIVALENCE`.
4. `git log --oneline -10` and uncommitted changes from `git status`.
5. Report concisely in three parts: progress, blockers / what the human must decide, next command
   (usually `/app-next`, or `/app-approve` when a gate, CR or design checkpoint is pending — `F pending`).

## Outputs
None (chat report only).

## Evidence and traceability
Cite file paths and IDs (`Q`, `CR`, `DEC`, `G<n>`, review records) exactly as the tools print them.

## Self-review checklist
- [ ] Every statement comes from a file or command output in this run.
- [ ] Errors are reported in full.
- [ ] Nothing was modified.

## Quality gate
None; read-only.

## Failure handling
`F` fails to start → report its message and suggest `/factory-doctor` (run in the factory).

## Stop conditions
Stop after the report. Never run the suggested next step.
