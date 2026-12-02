# Human approval gates

Gate checklists: `.factory/foundation/quality-gates/gates.yaml`. Approval records, fingerprints and invalidation:
`.factory/foundation/workflows/lifecycle.md`.

- The agent prepares `gates/G<n>.md` from `gates/_template.md`: fingerprints
  (`.factory/bin/factory fingerprint`), validator output, checklist results and self-review, with `status: pending`.
- **Only a human decides.** The agent never sets `approved` / `approved_with_conditions` / `rejected`
  on its own. A decision is recorded only through `/app-approve`, invoked by the human, with the decision
  and approver name stated by the human; it is recorded verbatim (`.factory/bin/factory approve`).
- Before a gate is prepared, every phase skill with a configured reviewer has an independent review
  record in `reviews/` whose verdict is not `fail` (`.claude/skills/phase-skills.yaml`).
- `/app-next` never approves, never skips a pending gate and never starts a phase whose gate is pending.
- Never start a gated next phase, merge gated work, or treat work as approved while its gate is pending,
  rejected or stale. No exceptions for urgency or small changes.
- An approval covers the fingerprinted artifacts only; later changes go through change control
  (`spec-driven.md`) and make the gate and its downstream phases stale until re-approved.
- Change requests (`CR-###`) follow the same human-only decision rule.
