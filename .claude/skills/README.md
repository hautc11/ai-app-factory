# Skills

Manually invoked Claude Code phase workflows (`/app-…`), one folder per skill with a `SKILL.md`
(`disable-model-invocation: true`). Registry: [`phase-skills.yaml`](phase-skills.yaml) (skill → phase,
step, outputs). Shared procedures: [`_shared/phase-protocol.md`](_shared/phase-protocol.md),
[`app-review/gate-procedure.md`](app-review/gate-procedure.md). Skills cite `.claude/rules/` instead of
restating them; normative contracts stay in `foundation/workflows/workflow.yaml`.

| Skill | Phase | Ends with |
|---|---|---|
| `/app-init` | P0 | G0 prepared |
| `/app-discover` | P1 step 1 (capture) | evidence curated, P1 in progress |
| `/app-analyze` | P1 step 2 (model, report) | P1 complete |
| `/app-spec` | P2 | G1 prepared (P1 + P2) |
| `/app-design` | P3 | G2 prepared |
| `/app-plan` | P4 step 1 (architecture, backlog) | P4 in progress |
| `/app-test-design` | P4 step 2 (test plan) | G3 prepared |
| `/app-implement` | P5 | P5 complete |
| `/app-verify` | P6 | G4 prepared (P5 + P6) |
| `/app-release` | P7 | G5 prepared |
| `/app-review` | gates | prepare / audit / record / invalidate |
| `/app-status` | — | read-only report |

Every phase skill runs `factory.py preflight <product> --skill <name>` first and
`factory.py postflight <product> --skill <name>` last, and stops after its own step.
`factory.py check-foundation` verifies the registry against `workflow.yaml` and each SKILL.md's structure.
Review of these workflows against the master workflow: `foundation/workflows/skills-review.md`.
