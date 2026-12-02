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
