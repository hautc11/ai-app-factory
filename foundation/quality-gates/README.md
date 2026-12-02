# Quality gates

- [`gates.yaml`](gates.yaml) — normative checklists: common items (all gates) + per-gate items.
  `auto` items map to `factory.py check` codes; `manual` items are judged by agent then human.
- Gate → covered phases: `foundation/workflows/workflow.yaml`. Approval record and invalidation:
  `foundation/workflows/lifecycle.md`. Rule: `.claude/rules/quality-gates.md`.
- Prepare a gate: copy `templates/product-workspace/gates/_template.md` to `products/<slug>/gates/G<n>.md`,
  paste fingerprints and validator output, fill the checklist, set `status: pending`.
