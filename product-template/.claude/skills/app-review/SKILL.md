---
name: app-review
description: Independent review of the specified or current phase by its reviewer subagent, persisted as a review record; also (re-)prepares a gate package or marks phases stale after an approved change. Never decides a gate. Manual only.
argument-hint: "[P<n>|<skill>] | prepare G<n> | audit G<n> | invalidate"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Agent, Bash(.factory/bin/factory:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git rev-parse:*), Bash(git add:*), Bash(git commit:*)
---
# /app-review — independent review, gate preparation, invalidation

`F` = `.factory/bin/factory`, `<p>` = `.`. Procedures: `.claude/skills/_shared/review-procedure.md`,
`.claude/skills/_shared/gate-procedure.md`. Rules: `.claude/rules/quality-gates.md`, `lifecycle.md`.
Decisions are recorded only by `/app-approve`.

## Purpose
Give the human an independent read of a phase at any time, persist it, and own the gate package
mechanics that are not a decision.

## Required inputs
`status.yaml`, `.claude/skills/phase-skills.yaml` (skill → reviewer), the outputs of the phase under
review, `reviews/`, `gates/`, `changes/`.

## Prerequisites
| Mode | Requires |
|---|---|
| review (default) | the phase has at least one skill with a `reviewer` and its outputs exist |
| `prepare G<n>` | `F postflight` of the gated phase's final skill passes; reviews not `fail`; gate absent, `rejected` or stale |
| `audit G<n>` | gate record exists |
| `invalidate` | `F check <p>` reports `STALE` |

## Allowed tools
Read/Write/Edit (review dispositions, gate record, `status.yaml`), Agent (reviewer subagents),
`F`, git (no push). `audit` is read-only.

## Steps
**review** — target: argument (`P<n>` → its skills in step order; `<skill>` → that skill), else
`current_phase` from `status.yaml`. For each target skill with a `reviewer` whose outputs exist: run
`review-procedure.md`. Report verdicts and findings by severity.

**prepare G<n>** — `gate-procedure.md` §Prepare.

**audit G<n>** — launch the reviewer(s) of the covered phases read-only against the gate record and
`F gatecheck`; report agreements and discrepancies. Writes nothing.

**invalidate** — for each `STALE` finding of `F check <p>`, set affected and downstream phases `stale`
in `status.yaml`, add `next_actions` (impact review, re-preparation), `F check`, commit `<slug>: mark stale after CR-###`.

## Outputs
| Path | Contract |
|---|---|
| `reviews/<skill>-NN.md` | review-record schema, written by the reviewer subagent |
| `gates/G<n>.md` | `pending` after prepare |
| `status.yaml` | `stale` states after invalidate |

## Evidence and traceability
Findings cite files and IDs; review records cite the reviewed commit.

## Self-review checklist
- [ ] The reviewer received no conclusions from the author, only scope and paths.
- [ ] Review records unedited except an appended `## Dispositions`.
- [ ] No decision field written.

## Quality gate
Feeds every gate (reviews are required by `F gatecheck`); decides none.

## Failure handling
Reviewer cannot run (agent missing) → report; `/factory-doctor` from the factory. Otherwise
`.claude/skills/_shared/phase-protocol.md` §D.

## Stop conditions
After the requested mode. Never start or complete a phase, never record a decision, never push.
