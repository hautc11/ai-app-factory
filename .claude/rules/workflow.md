# Rule: Phase-based workflow

- The phases, entry criteria and exit criteria in `foundation/workflows/phases.md` are binding.
- Before acting on a product, read `products/<product>/STATUS.md` to determine the current phase.
- Only produce artifacts belonging to the current phase. If work from a later phase is requested,
  stop and ask the human whether to advance (which requires the intermediate gate).
- A phase is complete only when all its exit artifacts exist, are committed, and — where a gate
  applies — the gate file records `Decision: APPROVED` by a named human.
- Rework after a gate rejection stays in the same phase; update `STATUS.md` accordingly.
