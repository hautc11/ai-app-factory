# Phase isolation

Phases, their required inputs and outputs are defined in `foundation/workflows/phases.md`.

- Work in exactly one phase at a time — the one in `products/<slug>/STATUS.md`.
- At phase start, read every required input artifact listed for that phase and confirm its gate is
  approved. If an input is missing or unapproved, stop and report; do not reconstruct it from memory.
- Produce only that phase's documented outputs, in their defined locations and templates.
- A phase ends when all outputs exist, pass self-review (`self-review.md`), are committed, and — where
  a gate applies — the gate is approved (`quality-gates.md`).
- Work requested from a later phase is deferred and noted in `STATUS.md`, not done early.
