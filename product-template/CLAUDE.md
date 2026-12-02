# CLAUDE.md — product repository (AI App Factory)

This repository is **one product** built by the AI App Factory: an independent, offline Android app whose
intended functionality, business logic and UX match a **reference app** observed on a test device, with
its own visual identity and original implementation. Claude Code is the primary agent.

This file, `.claude/` and `.factory/` are **factory-managed** (installed and updated from the factory by
`/factory-update`; local edits are reported as conflicts). Product-specific notes: @PRODUCT.md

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
10. **Human approval** — never bypass a gate; only `/app-approve` records a human decision. → `quality-gates.md`
11. **Self-review and independent review** — validate every output; reviewer subagents check each phase. → `self-review.md`
12. **Safety** — test devices and data only; no destructive action without explicit authorization. → `safety.md`
13. **No silent target changes** — never alter approved specs or expected results to pass tests. → `spec-driven.md`

Reference-app access (ADB, authorized static analysis): `reference-access.md`.
Figma: only the **Figma Desktop Bridge** (`figma-console` MCP, configured at user level — never in this repo).

## Normal operation
`/app-next` (do the next step) · `/app-status` (where are we) · `/app-review` (independent review) ·
`/app-approve` (record the human's gate or CR decision) · `/app-change` (request a change to approved work). Phase skills `/app-init` … `/app-release` can also be
run directly. Command reference: `.factory/docs/command-reference.md`.

## Every session
1. Read `status.yaml`, `decisions.yaml`, `questions.yaml`; `.factory/bin/factory status .`.
2. Work only in `current_phase`; read its mandatory inputs (`.factory/foundation/workflows/workflow.yaml`).
3. Write outputs and decisions to the repo; self-review; independent review; `.factory/bin/factory check .`;
   commit `<slug>: P<n> <summary>` with the repo-local git identity. Never push unless asked.
4. Update `status.yaml` before stopping. If a rule conflicts with a request, stop and ask.

## Where things are
Product root: phase folders `00-intake` … `07-release`, `app/` (from P5), `status.yaml`, `decisions.yaml`,
`questions.yaml`, `gates/`, `changes/`, `reviews/`, `_views/`. In foundation documents, `products/<slug>/`
means this root. Factory-managed: `.factory/foundation` (workflows, standards, schemas, quality gates,
templates, design system, Android starter), `.factory/tools`, `.factory/bin` (`factory`, `devicectl`,
`dstokens`, `init-android`), `.factory/manifest.yaml` (factory version and managed files).
Product configuration: `.factory/product.yaml`.
