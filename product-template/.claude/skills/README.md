# Product skills

Manually invoked (`disable-model-invocation: true`) Claude Code skills of a product repository. Factory-
managed: installed and updated by the factory (`/factory-new`, `/factory-update`); do not edit here.
Registry: [`phase-skills.yaml`](phase-skills.yaml) (skill → phase, step, outputs, reviewer). Shared
procedures: [`_shared/phase-protocol.md`](_shared/phase-protocol.md),
[`_shared/change-procedure.md`](_shared/change-procedure.md),
[`_shared/gate-procedure.md`](_shared/gate-procedure.md),
[`_shared/review-procedure.md`](_shared/review-procedure.md).

## Normal operation
| Skill | Does |
|---|---|
| `/app-next` | Runs or resumes the next phase step from persisted state; stops at every gate |
| `/app-status` | Progress, blockers, approvals, next action (read-only) |
| `/app-review` | Independent review of the current/specified phase; gate prepare / audit / invalidate |
| `/app-approve` | Records the human's gate, CR or design-checkpoint decision (no arguments: the single pending item) |
| `/app-change` | Raises a change request against approved work (traced impact, `pending`); `/app-next` applies it once approved |

## Phase skills (also callable directly; `/app-next` selects them)
| Skill | Phase | Reviewer | Ends with |
|---|---|---|---|
| `/app-init` | P0 | — | G0 prepared |
| `/app-discover` | P1 step 1, one batch per run | discovery-reviewer | batch checkpointed; repeated until the frontier is empty or coverage accepted |
| `/app-analyze` | P1 step 2 | analysis-reviewer | P1 complete |
| `/app-spec` | P2 | spec-reviewer | G1 prepared (P1 + P2) |
| `/app-design` | P3, one design checkpoint per run | design-reviewer | checkpoint awaiting review; last run: G2 prepared |
| `/app-plan` | P4 step 1 | plan-reviewer | P4 in progress |
| `/app-test-design` | P4 step 2 | test-design-reviewer | G3 prepared |
| `/app-implement` | P5, one task per run (also P6 defect rework) | implementation-reviewer | task done; last run completes P5 |
| `/app-verify` | P6 self-correction loop | implementation-reviewer | loop step; last run: G4 prepared (P5 + P6) |
| `/app-release` | P7 | release-reviewer | G5 prepared |

Every phase skill runs `.factory/bin/factory preflight . --skill <name>` first and `postflight` last,
then its independent review, and stops after its own step.
