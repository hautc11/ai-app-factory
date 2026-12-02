# Human approval gates

Gates G0–G5 are defined in `foundation/quality-gates/gates.md`.

- The agent prepares `products/<slug>/gates/G<n>.md` (template `foundation/templates/gate-review.md`),
  including evidence links, checklist results and its self-review, with `Decision: PENDING`.
- **Only a human decides.** The agent never writes `APPROVED`/`REJECTED`, unless the human states the
  decision in chat and asks the agent to record it verbatim with their name and date.
- Never start a gated next phase, merge gated work, or treat work as approved while the gate is pending
  or rejected. No exceptions for urgency or small changes.
- An approval covers the commit named in the gate file; later changes to approved artifacts go through
  change control (`spec-driven.md`).
- The same human-approval rule applies to change requests (`CR-###`).
