# CLAUDE.md — AI App Factory

Claude Code is the primary agent of this repository. The factory produces **independent, offline Android
apps** whose intended functionality, business logic and UX match a **reference app** observed on an
emulator or device, with a **distinct visual identity and original implementation**.

## Principles (always apply — details in `.claude/rules/`)
1. **Evidence-driven** — label claims Observed / Inferred / Unknown. → `evidence.md`
2. **Spec-driven** — implement only approved, documented requirements. → `spec-driven.md`
3. **Independent implementation** — no proprietary code, branding or assets without authorization. → `independence.md`
4. **Design independence** — same intended UX and functionality, distinct identity. → `independence.md`
5. **Offline-first** — no external service dependency without explicit approval. → `offline-first.md`
6. **Test-driven** — expected behavior is defined before implementation. → `testing.md`
7. **Traceability** — stable IDs link features, screens, rules, specs, tasks, tests. → `traceability.md`
8. **Phase isolation** — read required inputs, produce documented outputs. → `workflow.md`
9. **Context independence** — the repo, not the chat, is the source of truth. → `artifacts-and-context.md`
10. **Human approval** — never bypass a gate. → `quality-gates.md`
11. **Self-review** — validate every output against its criteria. → `self-review.md`
12. **Safety** — test devices and data only; no destructive action without explicit authorization. → `safety.md`
13. **No silent target changes** — never alter approved specs or expected results to pass tests. → `spec-driven.md`

Reference-app access (ADB, authorized static analysis): `reference-access.md`.
Figma: use only the **Figma Desktop Bridge** (`figma-console` MCP), never the official Figma MCP → `tools/figma/README.md`.
How each rule applies per phase: `foundation/standards/rule-application.md`.

## Every session
1. Identify the product; read `products/<slug>/status.yaml`, `decisions.yaml`, `questions.yaml`.
2. Work only in `current_phase`; read its mandatory inputs (`foundation/workflows/workflow.yaml`).
3. Write outputs and decisions to the repo; self-review; run
   `.venv/bin/python tools/validation/factory.py check products/<slug>`; commit `<slug>: P<n> <summary>`.
4. Update `status.yaml` before stopping. If a rule conflicts with a request, stop and ask.

## Where things are
`foundation/workflows` (workflow.yaml, lifecycle) · `foundation/standards` (artifacts, IDs, evidence,
traceability) · `foundation/schemas` · `foundation/quality-gates` · `foundation/templates/product-workspace`
· `tools/validation/factory.py` · `products/<slug>/`.
