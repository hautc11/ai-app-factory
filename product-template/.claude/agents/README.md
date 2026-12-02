# Agents

Reviewer subagents of a product repository (factory-managed; updated by `/factory-update`). Each is
invoked by the independent-review step of a phase skill (`.claude/skills/_shared/review-procedure.md`)
or by `/app-review`, and writes one record under `reviews/`. Mapping skill → reviewer:
`.claude/skills/phase-skills.yaml` (`reviewer`).

| Agent | Reviews |
|---|---|
| `discovery-reviewer` | P1 step 1 (/app-discover) |
| `analysis-reviewer` | P1 step 2 (/app-analyze) |
| `spec-reviewer` | P2 (/app-spec) |
| `design-reviewer` | P3 (/app-design) |
| `plan-reviewer` | P4 step 1 (/app-plan) |
| `test-design-reviewer` | P4 step 2 (/app-test-design) |
| `implementation-reviewer` | P5 (/app-implement) and P6 (/app-verify) |
| `release-reviewer` | P7 (/app-release) |

Reviewers are read-only except for their own record; the main session stays the orchestrator and owns
fixes, dispositions and gate preparation.
