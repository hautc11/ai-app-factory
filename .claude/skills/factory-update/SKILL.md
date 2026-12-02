---
name: factory-update
description: Controlled sync of factory-managed files (rules, skills, agents, foundation, tools) into an existing product repository — dry-run first, conflict detection, never touches product specs, design, tests, code or workflow history. Manual only.
argument-hint: <product-path> [--apply] [--keep-local <path>]… [--take-factory <path>]… [--add-missing-seeds]
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash(.venv/bin/python tools/factory/factoryctl.py update:*), Bash(.venv/bin/python tools/factory/factoryctl.py doctor:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git -C:*)
---
# /factory-update — sync a product with this factory

`C` = `.venv/bin/python tools/factory/factoryctl.py`. Policy: `factory.yaml` (`managed`, `seeded`,
`protected`), `docs/architecture.md` §Version management.

## Purpose
Bring a product's factory-managed files to the factory's current commit without ever overwriting product
work, and make every difference visible before anything is written.

## Required inputs
Product path (argument). `<product>/.factory/manifest.yaml` (installed version, file hashes), `factory.yaml`.

## Prerequisites
- Product working tree clean (`git -C <product> status --porcelain` empty) — the script refuses otherwise.
- Factory changes to install are committed (the script installs from HEAD).

## Allowed tools
`C update|doctor`, git read-only on both repositories, plus `git -C <product> add/commit` after a
successful apply. No edits by hand to product files; never push.

## Steps
1. `C doctor <product>` → installed vs factory version, local modifications.
2. Dry run (always first): `C update <product> --dry-run`. Report counts and every non-unchanged line:
   `ADD`, `UPDATE`, `REMOVE`, `LOCAL_MODIFIED` (kept), `CONFLICT`, `SEED_AVAILABLE`, `MISSING`, each with its
   class: **tooling** (scripts, skills, agents, docs, bin — apply directly) or **requirement** (rules,
   templates, gate checklists, workflows, standards, schemas, design system). Report every
   `RE-REVIEW RECOMMENDED` line: a requirement change that touches an approved phase (which phase, gate,
   factory version it was approved under, reason).
3. Conflicts: show for each path what changed on both sides (`git -C <product> diff` / factory `git log -- <src>`).
   Ask the human per path: keep local (`--keep-local`) or take the factory version (`--take-factory`,
   **discards the local change** — needs an explicit yes for that path). Never decide for them.
4. Apply only after the human says to: `C update <product> [resolutions] [--add-missing-seeds]`. `SEED`
   only creates missing template files; it never overwrites.
5. Validation lines must exit 0. Commit in the product: `git -C <product> add -A` and
   `git -C <product> commit -m "<slug>: factory update to <version> (<commit>)"` with the attribution
   trailer, using the product's repo-local identity. Never push.
6. Re-review recommendations are written to `.factory/manifest.yaml` `re_review_recommended` and shown by
   `factory status`. Approvals are **never** invalidated: `status.yaml` and gate records are not touched; each
   gate keeps the `factory_version` it was approved under, and checks introduced later are warnings for it.
   New requirements apply to unapproved phases, and to an approved phase only through a CR the human raises
   (`/app-change`). Tell the human which phases are affected and that the decision is theirs.
7. The Master Design System is distributed only when approved: `C update` refuses a factory commit whose
   fingerprinted DS files differ from the latest approved `ds-review-v*.md` (`C ds-status`).

## Outputs
Updated managed files and `.factory/manifest.yaml` (version, commit, hashes, history, `re_review_recommended`)
in the product; one commit there.

## Evidence and traceability
The product commit message and `.factory/manifest.yaml` `history` record from/to version and commit.

## Self-review checklist
- [ ] Dry run shown before apply; apply only on the human's go-ahead.
- [ ] Every `--take-factory` path explicitly approved.
- [ ] No protected path in the change set (the script refuses; verify in `git -C <product> diff --stat`).
- [ ] Validation exit 0 after apply.

## Quality gate
None. Does not change any product gate; reports when a re-review may be useful.

## Failure handling
Exit 2 with conflicts → nothing written; go to step 3. Exit 2 refusal (dirty tree, protected path, invalid
manifest) → report verbatim. Validation fails after apply → report; the human may revert the product commit
(`git -C <product> revert`), only with explicit approval.

## Stop conditions
After the dry-run report when no go-ahead was given; after commit; on any refusal.
