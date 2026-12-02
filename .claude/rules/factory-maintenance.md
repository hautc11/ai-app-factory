# Factory maintenance

Applies to every change in this factory repository.

## What lives where
- The factory holds the method; **products are separate git repositories** created by `/factory-new`
  (`tools/factory/factoryctl.py new`). Never create product workspaces, nested repositories or submodules here.
- `factory.yaml` declares what products receive: `managed` (factory-owned, synced by `/factory-update`),
  `seeded` (copied once, product-owned), `protected` (never written by a sync).
- Product rules, skills and reviewer agents live in `product-template/.claude/`; they are the canonical
  copies and also govern how foundation documents are written.

## Changing managed or seeded sources
1. Approved artifacts stay unchanged unless a human approves a change: the Master Design System v0.1
   fingerprinted files (`foundation/design-system/review/ds-review-v0.1.md`) and anything a human review
   approved. Edit them only after an explicit approval in chat, recorded in a new review record.
2. Bump `factory.yaml` `factory.version` (patch: text/fix, minor: new capability, major: product layout change
   — also bump `layout` and document migration in `docs/architecture.md`).
3. Run `.venv/bin/python tools/validation/factory.py check-foundation`, `selftest`, and every
   `tools/*/tests` suite; all must pass before committing.
4. Commit with the repo-local git identity; never push unless asked.

## Feedback loop
Problems found in products arrive as `feedback/FB-###.md` (`/factory-feedback`); resolve them here and
record the resolving commit in the item.
