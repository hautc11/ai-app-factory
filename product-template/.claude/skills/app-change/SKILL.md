---
name: app-change
description: Request a change to approved work — creates changes/CR-###.md (next free ID, status pending) with the impact traced from the artifacts (affected IDs, artifacts, stale gates, tests), validates and commits it, then tells you the /app-approve command. Never approves or applies anything. Manual only.
argument-hint: "\"<description of the change>\""
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash(.factory/bin/factory cr-impact:*), Bash(.factory/bin/factory cr-new:*), Bash(.factory/bin/factory trace:*), Bash(.factory/bin/factory check:*), Bash(.factory/bin/factory status:*), Bash(git status:*), Bash(git log:*), Bash(git add:*), Bash(git commit:*)
---
# /app-change — raise a change request

`F` = `.factory/bin/factory`, `<p>` = `.`. Procedure: `.claude/skills/_shared/change-procedure.md` §Create.
Rules: `.claude/rules/spec-driven.md`, `quality-gates.md`.

## Purpose
Approved specs, designs, plans, test cases and expected results change only through an approved CR. This
is the human's command to request one; the CR records what changes, why, and what it affects.

## Required inputs
The description (argument). `02-spec/spec.yaml`, `01-discovery/screens.yaml`, `04-architecture/backlog.yaml`,
`04-architecture/test-plan.yaml`, `gates/`, `changes/` (existing CRs), `status.yaml`.

## Prerequisites
At least one affected artifact is covered by an approved gate (otherwise it is edited in its phase, no CR).
No other CR for the same IDs is `pending` or `approved` (report it instead of duplicating).

## Allowed tools
Read; `F cr-impact|cr-new|trace|check|status`; git add/commit. No edits of any artifact other than the new
CR file and `_views/traceability.md`; no approval, no application.

## Steps
1. Read the description; identify the affected IDs/artifacts (procedure §Create 1). Ask if ambiguous.
2. `F cr-impact <p> --ids …` → present the impact; confirm the scope with the human if it is wider than the
   description suggests.
3. `F cr-new <p> --title "<short>" --change "<what changes, in the human's terms>" --reason "<why: defect,
   evidence, decision>" --ids … [--artifacts …]`.
4. `F trace <p>`; `F check <p>` → 0 errors (the CR frontmatter is schema-checked).
5. Commit `<slug>: CR-### raised` (repo-local identity, attribution trailer). Never push.
6. Report: CR path, impact table, and exactly: `/app-approve CR-### approved <your name>` or
   `/app-approve CR-### rejected <your name>`. After approval, `/app-next` applies it.

## Outputs
| Path | Contract |
|---|---|
| `changes/CR-###.md` | change-request schema, `status: pending`, impact table |
| `_views/traceability.md` | regenerated |

## Evidence and traceability
The CR lists `affects_ids` and `affects_artifacts` from trace links; the reason cites `EV`/`DEC`/`Q` or test results.

## Self-review checklist
- [ ] Scope confirmed with the human; nothing guessed.
- [ ] `status: pending`; approver and decided_at empty.
- [ ] No artifact other than the CR (and the generated trace view) changed.

## Quality gate
None; the CR is decided with `/app-approve`. A pending CR makes `/app-next` stop with `human_decision`.

## Failure handling
`cr-new` refuses (nothing approved affected, unknown IDs) → report verbatim; for an unapproved artifact,
point to the phase skill that owns it. Duplicate CR → report the existing ID.

## Stop conditions
After the CR is committed and the approve command reported, or on refusal. Never approve, apply or
mark anything stale.
