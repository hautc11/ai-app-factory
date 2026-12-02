# Human approval gates

Gate checklists: `foundation/quality-gates/gates.yaml`. Approval records, fingerprints and invalidation:
`foundation/workflows/lifecycle.md`.

- The agent prepares `products/<slug>/gates/G<n>.md` from `gates/_template.md`: fingerprints
  (`factory.py fingerprint`), validator output, checklist results and self-review, with `status: pending`.
- **Only a human decides.** The agent never sets `approved` / `approved_with_conditions` / `rejected`,
  unless the human states the decision in chat and asks the agent to record it verbatim with their name and date.
- Never start a gated next phase, merge gated work, or treat work as approved while its gate is pending,
  rejected or stale. No exceptions for urgency or small changes.
- An approval covers the fingerprinted artifacts only; later changes go through change control
  (`spec-driven.md`) and make the gate and its downstream phases stale until re-approved.
- Change requests (`CR-###`) follow the same human-only decision rule.
