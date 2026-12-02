---
name: app-approve
description: Record the human's explicit gate or change-request decision — validates the gate first (fresh fingerprints, complete checklist, reviews) and records the decision verbatim with the approver's name. The human invokes it; the agent never decides. Manual only.
argument-hint: <G<n>|CR-###> <approved|approved_with_conditions|rejected> [approver name] [conditions]
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Bash(.factory/bin/factory:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git rev-parse:*), Bash(git add:*), Bash(git commit:*)
---
# /app-approve — record a human decision

`F` = `.factory/bin/factory`, `<p>` = `.`. Rules: `.claude/rules/quality-gates.md`, `spec-driven.md`.
Procedure: `.claude/skills/_shared/gate-procedure.md` §Record.

## Purpose
Turn the human's explicit decision into the canonical approval record. The invocation itself is the
human's act; the agent only validates and transcribes.

## Required inputs
From the human, in this invocation or the chat: target (`G<n>` or `CR-###`), decision
(`approved` | `approved_with_conditions` | `rejected`), approver name, conditions (if any).
Files: `gates/G<n>.md` or `changes/CR-###.md`, `status.yaml`, `decisions.yaml`.

## Prerequisites
Gate: record `pending` and `F gatecheck <p> --gate G<n>` passes. CR: `status: pending`.

## Allowed tools
Read, Edit (`decisions.yaml`, `status.yaml` `next_actions`, CR frontmatter), `F gatecheck|approve|check|status`,
git commit (no push). Never edit fingerprinted artifacts or gate checklist results.

## Steps
1. Parse the arguments. Missing decision or approver name → ask once; record nothing until both are
   stated by the human. Never use the git identity or a previous approver as the name. If the decision
   is ambiguous ("looks fine") → ask for one of the three values.
2. Show the human what will be recorded: target, decision, name, date (today unless stated), conditions,
   and the `F gatecheck` result. Gate fails → report it verbatim and stop (re-prepare via `/app-review prepare`).
3. Gate: `F approve <p> --gate G<n> --decision <d> --approver "<name>" --statement "<the human's words>"
   [--conditions "<c>"]…`. CR: `F approve <p> --cr CR-### --decision <approved|rejected> --approver … --statement …`.
4. Conditions → `DEC-###` each (category `process`, `source: gate`) + `next_actions` entry.
5. `F check <p>` → 0 errors. Commit `<slug>: G<n> decision` / `<slug>: CR-### decision`.
6. Report the recorded decision (quote) and `F next <p>` (an approved CR is applied by the next `/app-next`;
   a rejected CR changes nothing). Do not start the next phase.

## Outputs
| Path | Contract |
|---|---|
| `gates/G<n>.md` | decision fields + verbatim quote; fingerprints unchanged |
| `changes/CR-###.md` | `status`, `approver`, `decided_at` |
| `status.yaml` | covered phases `approved` or gated phase `rejected` (written by `F approve`) |

## Evidence and traceability
The quote, name and date are the approval evidence; `decisions.yaml` holds conditions as `DEC`.

## Self-review checklist
- [ ] Decision and name came from the human in this conversation.
- [ ] `F approve` succeeded (it re-validated the gate); `F check` 0 errors.
- [ ] No artifact under review was modified.

## Quality gate
This skill is the gate decision. It never prepares a gate.

## Failure handling
`F approve` refuses (stale fingerprints, missing/failed review, not pending) → report verbatim, record
nothing, suggest `/app-review prepare G<n>` or the failing phase skill.

## Stop conditions
After one decision is recorded and committed, or on refusal. Never chain into `/app-next`.
