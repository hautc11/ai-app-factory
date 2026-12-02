---
name: app-approve
description: Record the human's explicit decision on a gate, change request or design checkpoint — with no arguments it finds the single pending item, shows its summary and gatecheck result and asks for the decision; validates first and records it verbatim with the approver's name. The human invokes it; the agent never decides. Manual only.
argument-hint: "[G<n>|CR-###|DC<n>] [decision] [approver name] [conditions]"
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
From the human, in this invocation or the chat: the decision — gate: `approved` |
`approved_with_conditions` | `rejected`; CR: `approved` | `rejected`; design checkpoint `DC<n>`: `accepted` |
`changes_requested` — and conditions (if any). Target and approver name are optional: the target defaults to
the single pending item (`F pending`), the name to `product.approver` registered in `.factory/product.yaml`
at `/factory-new` (shown to the human, who may state another name).
Files: `gates/G<n>.md`, `changes/CR-###.md` or `03-design/design-progress.yaml`, `status.yaml`, `decisions.yaml`.

## Prerequisites
Gate: record `pending` and `F gatecheck <p> --gate G<n>` passes. CR: `status: pending`. Checkpoint:
`status: awaiting_review`.

## Allowed tools
Read, Edit (`decisions.yaml`, `status.yaml` `next_actions`, CR frontmatter), `F pending|gatecheck|approve|check|status`,
git commit (no push). Never edit fingerprinted artifacts or gate checklist results.

## Steps
1. **No target given:** `F pending <p>`. None → report "nothing awaits a decision" and stop. Several → list
   them and ask which one. Exactly one → that is the target.
2. Show the summary: gate — covered phases, commit, `## Scope`, checklist failures, `## Self-review` risks
   and the `F gatecheck` result (a failing gatecheck → report it verbatim and stop; re-prepare via
   `/app-review prepare`); CR — title, change, impact table; checkpoint — its flows/screens and screenshot
   paths. Then ask for the decision with the valid values (gate: approve / reject / approve with
   conditions). If the human already stated it, do not ask again.
3. Approver: the name the human states, else the registered `product.approver` — say which name will be
   recorded. Neither → ask. Never use the git identity, the agent, or a previous approver.
4. Record nothing until the human's **own words in chat** state the decision (`--statement` quotes them
   verbatim). Ambiguous ("looks fine") → ask for one of the valid values. A registered name never replaces
   the statement.
5. Gate: `F approve <p> --gate G<n> --decision <d> [--approver "<name>"] --statement "<the human's words>"
   [--conditions "<c>"]…` (stores the factory version in the record). CR: `F approve <p> --cr CR-###
   --decision <approved|rejected> …`. Checkpoint: `F approve <p> --checkpoint DC<n> --decision
   <accepted|changes_requested> …` (P3 continues with `/app-next`; changes are reworked by `/app-design`).
6. Conditions → `DEC-###` each (category `process`, `source: gate`) + `next_actions` entry.
7. `F check <p>` → 0 errors. Commit `<slug>: G<n> decision` / `<slug>: CR-### decision` / `<slug>: P3 DC<n> decision`.
8. Report the recorded decision (quote) and `F next <p>` (an approved CR is applied by the next `/app-next`;
   a rejected CR changes nothing). Do not start the next phase.

## Outputs
| Path | Contract |
|---|---|
| `gates/G<n>.md` | decision fields + verbatim quote; fingerprints unchanged |
| `changes/CR-###.md` | `status`, `approver`, `decided_at` |
| `03-design/design-progress.yaml` | checkpoint `status` + `decision` {decision, by, date, statement}; previous decision in `history` |
| `status.yaml` | covered phases `approved` or gated phase `rejected` (written by `F approve`) |

## Evidence and traceability
The quote, name and date are the approval evidence; `decisions.yaml` holds conditions as `DEC`.

## Self-review checklist
- [ ] The decision came from the human's own words in this conversation; the name was stated by them or is
      the registered approver they saw before recording.
- [ ] `F approve` succeeded (it re-validated the gate); `F check` 0 errors.
- [ ] No artifact under review was modified.

## Quality gate
This skill is the gate decision. It never prepares a gate.

## Failure handling
`F approve` refuses (stale fingerprints, missing/failed review, not pending) → report verbatim, record
nothing, suggest `/app-review prepare G<n>` or the failing phase skill.

## Stop conditions
After one decision is recorded and committed, or on refusal. Never chain into `/app-next`.
