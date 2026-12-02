---
name: app-review
description: Gate review helper — prepare or re-prepare a gate record (G0–G5), audit a prepared gate read-only, record a human's gate or change-request decision verbatim, or apply stale findings to status.yaml. Never decides a gate itself and never starts a phase. Manual only.
argument-hint: <prepare|audit|record|invalidate> <slug> [G<n>|CR-###]
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.venv/bin/python tools/validation/factory.py:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git rev-parse:*), Bash(git add:*), Bash(git commit:*)
---
# /app-review — gate preparation, audit and decision recording

`F` = `.venv/bin/python tools/validation/factory.py`, `<p>` = `products/<slug>`. Procedure details:
[`gate-procedure.md`](gate-procedure.md). Rules: `.claude/rules/quality-gates.md`, `spec-driven.md`,
`foundation/workflows/lifecycle.md`.

## Purpose
One place for everything around human approval: building the gate package, an independent read-only
audit of it, recording decisions the human states in chat, and marking phases stale after approved
changes. It owns no phase and produces no phase output.

## Required inputs
- `<p>/status.yaml`, `decisions.yaml`, `questions.yaml`, `gates/`, `changes/`.
- The outputs and inputs of the covered phases (`workflow.yaml` `gates.G<n>.covers`).
- `foundation/quality-gates/gates.yaml`, `gates/_template.md`, `changes/_template.md`.
- For `record`: the human's decision **in this chat** (decision, name, conditions).

## Prerequisites
| Mode | Requires |
|---|---|
| `prepare G<n>` | `F postflight <p> --skill <final skill of the gated phase>` passes; other covered phases `complete`; gate absent, `rejected`, or stale |
| `audit [G<n>]` | gate record exists (any status) |
| `record G<n>` / `record CR-###` | gate `pending` and `F gatecheck` passes / CR `pending`; explicit human statement in chat |
| `invalidate` | `F check <p>` reports `STALE` |

## Allowed tools
Read/Write/Edit, `F fingerprint|check|gatecheck|status|trace`, git (no push). `audit` is read-only (no
Write/Edit). Never edit fingerprinted artifacts' content when recording.

## Steps
**prepare** — `gate-procedure.md` §Prepare (fingerprints, full checklist, validator output, self-review,
`status: pending`, covered phase `in_review`, `F gatecheck`, commit `<slug>: G<n> prepared`).

**audit** — run `F check <p>` and `F gatecheck <p> --gate G<n>`; re-judge every manual checklist item
against the artifacts with fresh eyes (evidence, independence, accessibility, offline); report agreements and
discrepancies with file/ID references. Change nothing.

**record** — `gate-procedure.md` §Record: quote the human verbatim, write decision fields, update phase
states, add `DEC` for conditions, `F check` 0 errors, commit `<slug>: G<n> decision`. For a CR: set
`status`, `approver`, `decided_at` in `changes/CR-###.md` frontmatter, commit `<slug>: CR-### decision`;
applying an approved CR is done later by the owning phase skill (bump `version`, `status: draft`).

**invalidate** — for each `STALE` finding of `F check <p>`, set the affected and downstream phases to
`stale` in `status.yaml` (the validator lists them), add `next_actions` for impact review and re-preparation,
`F check`, commit `<slug>: mark stale after CR-###`.

## Outputs
| Path | Contract |
|---|---|
| `gates/G<n>.md` | gate-record schema; `pending` after prepare; decision fields only from the human |
| `changes/CR-###.md` | decision fields only from the human |
| `status.yaml`, `decisions.yaml` | states / `DEC` as described above |

## Evidence and traceability
Fingerprints come only from `F fingerprint`; checklist rows cite files and IDs; decisions quote the human with
name and date; `history` keeps previous decisions.

## Self-review checklist
- [ ] No decision field written without the human's explicit chat statement.
- [ ] Every checklist item from `gates.yaml` present with a result; auto items agree with `F check`.
- [ ] `F gatecheck` passes after prepare; `F check` 0 errors after record/invalidate.
- [ ] No fingerprinted artifact edited after fingerprinting.

## Quality gate
This skill builds and records gates G0–G5; it is not itself gated.

## Failure handling
Fingerprints outdated at record time → do not record; report that the gate must be re-prepared. Human's
statement ambiguous (no name, unclear decision) → ask, record nothing. `F check` shows `APPROVAL` errors →
stop and report the unauthorized change. Any other failure: `.claude/skills/_shared/phase-protocol.md` §D.

## Stop conditions
Stop after the requested mode finishes or fails. Never start, continue or complete a phase, never apply a
CR's content change, never push.
