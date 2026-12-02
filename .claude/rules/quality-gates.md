# Rule: Human approval at quality gates

- Gates are defined in `foundation/quality-gates/gates.md`.
- The agent prepares `products/<product>/gates/G<n>.md` from `foundation/templates/gate-review.md`,
  fills in evidence links and checklist results, and sets `Decision: PENDING`.
- **The agent never sets `APPROVED` or `REJECTED`.** Only a human edits the decision, approver name
  and date (or explicitly instructs the agent in chat to record their decision verbatim).
- An approval applies to the exact commit referenced in the gate file. Material changes to
  gated artifacts after approval require re-review.
