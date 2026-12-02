# CLAUDE.md — AI App Factory (factory repository)

Claude Code is the primary agent. This repository is the **factory**: the reusable method, templates,
skills and tools that create and maintain **independent product repositories** — offline Android apps
whose intended functionality, business logic and UX match a reference app observed on a device, with a
distinct visual identity and original implementation. Product work never happens here.

## Commands (manually invoked skills, `.claude/skills/`)
`/factory-new <name>` create a product repo · `/factory-update <path>` controlled sync ·
`/factory-doctor [path]` health · `/factory-feedback <summary>` record product feedback ·
`/factory-design-system <X.Y> "<change>"` versioned Master Design System change (human-approved review).
Inside a product repo: `/app-next`, `/app-status`, `/app-review`, `/app-approve`, `/app-change` (+ phase skills).
Docs: `QUICK_START.md`, `docs/setup-guide.md`, `docs/command-reference.md`, `docs/architecture.md`.

## Principles
The 13 product principles and their rules are canonical in `product-template/.claude/rules/` (installed
into every product). In the factory they apply to the method itself; read the relevant rule before
changing what it governs. Always apply here:
- @product-template/.claude/rules/safety.md
- @product-template/.claude/rules/self-review.md
- @product-template/.claude/rules/independence.md
- Factory maintenance (versioning, managed artifacts, approvals): `.claude/rules/factory-maintenance.md`.
- Only a human approves; record an approval only when the human states it in chat, verbatim with name and date.
- Figma: only the Figma Desktop Bridge (`figma-console` MCP, user-level config); never modify production Figma files.
- Devices for factory-level checks: scan `adb devices`, use any attached emulator, never boot one.

## Every session
1. `git status`, `git log --oneline -10`; read `factory.yaml` and the documents for the area you change.
2. Change sources, bump `factory.yaml` version when managed/seeded sources change.
3. Run `.venv/bin/python tools/validation/factory.py check-foundation`, `selftest`, and
   `.venv/bin/python -m unittest discover -s tools/<dir>/tests` for each tool suite.
4. Commit with the repo-local identity; never push unless asked.

## Where things are
`factory.yaml` (manifest) · `product-template/` (product repo skeleton: CLAUDE.md, rules, skills, agents,
`.factory/bin`) · `foundation/` (workflows, standards, schemas, quality gates, workspace templates, design
system, Android starter) · `tools/` (`factory/` bootstrap+sync, `validation/factory.py`, `adb/`,
`design-tokens/`, `figma/`, `apk-analysis/`) · `docs/` · `feedback/`.
