# Lifecycle: phase status, approvals, versioning and invalidation

## Phase states (`status.yaml`)
```
not_started ─▶ in_progress ─▶ in_review ─▶ approved
                   ▲  │           │
                   │  └▶ complete │ (non-gated P1, P5: complete, then approved with the next gate)
                   │              ▼
                   ├──────── rejected
                   └──────── stale ◀── an approved input changed (via CR)
```
| State | Meaning | Allowed when |
|---|---|---|
| `not_started` | Default | — |
| `in_progress` | Working on outputs | All `depends_on` phases are `approved` (or `complete` for P1→P2, P5→P6) |
| `complete` | Non-gated phase done, awaiting its covering gate | All outputs exist and validate |
| `in_review` | Gate prepared, `status: pending` | All outputs exist and validate; gate file exists |
| `approved` | Covering gate approved and not stale | Gate record approved; fingerprints match |
| `rejected` | Gate rejected; rework in this phase | Gate record rejected |
| `stale` | Approved, but an input or output changed since | Fingerprint mismatch with an approved CR |

Agent transitions: `not_started → in_progress → complete|in_review`, `approved → stale` (`/app-review
invalidate`, after an approved CR) and `rejected|stale → in_progress` (rework). Only a human decision moves a
phase to `approved` / `rejected`, recorded with `factory.py approve` (`/app-approve`). `factory.py check`
reports state/record mismatches.

Gates covering two phases (G1: P1+P2, G4: P5+P6): approval sets both `approved`; rejection sets only the
gated phase (P2, P6) `rejected` — the non-gated phase stays `complete` unless the human reopens it (`DEC`).
Before a gate is prepared, every reviewed skill of the covered phases needs a latest review record that is
not `fail` (`reviews/`, `REVIEW` check).

## Approval records
- The approval record is the frontmatter of `gates/G<n>.md` (`foundation/schemas/gate-record.schema.json`):
  `status`, `approver`, `decided_at`, `commit`, `conditions`, `fingerprints`, `history`.
- `fingerprints` = SHA-256 and version of every output **and input** of the covered phases, produced by
  `factory.py fingerprint <product> --gate G<n>` when the gate is prepared (`.factory/bin/factory fingerprint . --gate G<n>`
  in a product repository). The record is committed after the outputs it fingerprints: outputs → `ready for G<n>`
  commit (its SHA is `commit`) → gate record commit.
- Re-review: move the previous decision into `history`, refresh fingerprints, set `status: pending`.

## Versioning
- Every artifact carries `version` (integer). While a phase is not yet approved, edit freely without bumping.
- After approval, an artifact changes only through an approved `CR` (`.claude/rules/spec-driven.md`);
  each such change increments `version` and sets `status: draft` until re-approved.
- Git history is the full version record; `version` makes approved revisions explicit.

## Downstream invalidation
`factory.py check` compares every approved gate's fingerprints with current files:
| Situation | Result |
|---|---|
| Fingerprint differs, **no** approved CR lists the file | **Error** `APPROVAL`: unauthorized change to an approved artifact |
| Fingerprint differs, approved CR lists the file | Gate is **stale** → re-review needed |
| Fingerprint differs but `version` unchanged | **Error** `VERSION`: bump version |
| A phase depends (transitively, via `depends_on`) on a phase with a stale gate | Downstream phase **stale** |

Because gate fingerprints include phase **inputs**, a change to e.g. `spec.yaml` marks G1 stale (output)
and G2/G3/G4 stale (input or transitive dependency) automatically. Stale phases set
`state: stale` in `status.yaml` and return to `in_progress` for impact analysis and re-review.

## Checkpoints inside a phase (factory 0.3.0)
Checkpoints split long phases into resumable batches. They are recorded in committed artifacts, are not
gates, and never replace a gate.

**Discovery (P1) — `01-discovery/exploration-state.yaml`.** `/app-discover` explores one bounded batch per
run and saves the state after every observed screen (screens visited/pending, frontier of untried actions,
navigation edges, coverage per brief area, session log, last position). `factory next` returns
`app-discover` while any frontier entry is `untried`. Discovery may finish when the frontier is empty, or
when the human accepts the remaining coverage: a `DEC-###` (category `scope`) recorded from their chat
statement and cited in `coverage_accepted`. `/app-analyze` refuses to start otherwise (`EXPLORATION`).

**Design (P3) — `03-design/design-progress.yaml`.** `DC1` (visual direction: brand brief, theme, 2–3 key
screens) is decided by the human before any flow batch; `DC2..n` design one flow each, with a screenshot
review after each batch. A checkpoint `awaiting_review` is a human decision (`/app-approve`, recorded with
`factory approve . --checkpoint DC<n>`: `accepted` | `changes_requested`, verbatim statement). G2 is
prepared only when every checkpoint is accepted and every in-scope `FL` belongs to an accepted checkpoint
(`DESIGN_PROGRESS`). A change of visual direction after DC1 is normal rework (DC1 back to
`changes_requested`, later checkpoints re-reviewed); after G2 it needs a `CR`.

## Defect rework during verification (P5 `complete`, P6 `in_progress`)
P6 follows the self-correction loop: execute test → pass? → yes: record result; no: capture evidence →
root-cause analysis → implementation issue? → yes: fix source → rebuild and retest → pass?; no: create a
`CR` (test/spec issue) or report a blocker (environment). After all results are recorded: full regression
run → prepare G4.
- Each failure is a `BUG-###` in `06-verification/defects.yaml` (evidence, `rca.class`
  implementation | test | spec | environment, linked `TC`/`T`, fix commits).
- `implementation` defects set the linked task `rework` in `05-implementation/task-status.yaml`. Rework
  is allowed while P5 is `complete` and P6 `in_progress`: P5 outputs are not approved yet (G4 covers both),
  so no approved artifact changes and P5 stays `complete`. `/app-implement` fixes the task (task → `done`,
  defect → `fixed`, `fix_iterations` +1, `fix_commits`), then `/app-verify` retests (targeted run).
- At most **3** fix iterations per defect; then the defect is `blocked` and reported to the human.
- `test` / `spec` defects never edit the approved expectation: `status: cr`, `cr: CR-###`.
- G4 requires: no defect `open`/`fixing`/`fixed`/`blocked` (`DEFECTS`), and the latest run is `kind:
  regression` covering every `TC`, all passing, newer than the last fix (`REGRESSION`).

## Factory versions and approvals
- `factory approve` stores `factory_version` (and `factory_commit`) in the gate record. An approved artifact
  stays valid against the factory version it was approved under.
- Checks introduced by a later factory version are reported as **warnings** (not errors) for gates approved
  under an older version (record has an older `factory_version`); gates approved before 0.3.0 have no
  field and are treated as older. New requirements apply to unapproved phases, or to approved ones only
  through a human-raised `CR`.
- `/factory-update` never changes `status.yaml` or invalidates an approval. When a requirement-type change
  (rules, templates, gate checklists, workflows, standards, schemas, design system) affects an approved phase,
  the lock (`.factory/manifest.yaml` `re_review_recommended`) records "re-review recommended" for it;
  `factory status` shows it; the human decides whether to raise a CR.
