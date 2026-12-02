# Phase isolation

Phases, dependencies, mandatory inputs and output contracts: `foundation/workflows/workflow.yaml`
(guide: `phases.md`; states: `lifecycle.md`).

- Work in exactly one phase at a time — `current_phase` in `products/<slug>/status.yaml`.
- At phase start, read every mandatory input and confirm the dependencies' states allow starting
  (`lifecycle.md`). If an input is missing, invalid or unapproved, stop and report; do not reconstruct it
  from memory.
- Produce only that phase's declared outputs, from their templates in
  `foundation/templates/product-workspace/`.
- A phase ends when its outputs exist, pass self-review and `factory.py check`, are committed, and — where
  a gate applies — the gate is approved.
- Work requested from a later phase is deferred and noted in `status.yaml`, not done early.
