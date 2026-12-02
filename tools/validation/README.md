# Validation

`factory.py` validates the foundation and product workspaces against the normative definitions
(`foundation/workflows/workflow.yaml`, `foundation/standards/ids.yaml`, `foundation/quality-gates/gates.yaml`,
`foundation/schemas/`).

## Setup (once)
```bash
python3 -m venv .venv && .venv/bin/pip install -r tools/validation/requirements.txt
```

## Commands
`<product>` is a product repository root (`.` inside one, where the command is `.factory/bin/factory`).

| Command | Purpose |
|---|---|
| `factory.py check-foundation` | Workflow consistency, templates valid, checklist codes known, skill registry ↔ workflow, SKILL.md structure, reviewer agents present |
| `factory.py check <product> [--json]` | Required artifacts, schemas, placeholders, IDs, references, basis, traceability, lifecycle, approvals, invalidation, reviews (`REVIEW`) |
| `factory.py fingerprint <product> --gate G<n>` | Fingerprints block for a gate record |
| `factory.py hash <product>` | sha256 of evidence files |
| `factory.py trace <product>` | Generate `_views/traceability.md` |
| `factory.py selftest` | Built-in tests on a temporary workspace |
| `factory.py init <slug> --name N --dest D` | Bare workspace from the template (tests only; products are created with `/factory-new`) |
| `factory.py preflight <product> --skill S` | Entry check of a phase skill: phase state, dependencies, isolation, inputs, upstream integrity |
| `factory.py postflight <product> --skill S` | Exit check: outputs filled; final skill → phase validates as complete / in review |
| `factory.py gatecheck <product> --gate G<n>` | Prepared gate: `pending`, commit, fresh fingerprints, full checklist, sections, passing reviews |
| `factory.py status <product> [--json]` | Phases, gates with approvers, reviews, open Q/CR, factory version, next action |
| `factory.py next <product> [--json]` | Next action for `/app-next` (`run_skill`, `invalidate`, `human_decision`, `blocked`, `done`) |
| `factory.py approve <product> --gate G<n>\|--cr CR-### --decision D --approver NAME --statement TEXT [--conditions C]` | Record a human decision (re-validates; refuses agent names, stale gates, missing reviews) |
| `factory.py doctor <product>` | Product repo health: layout, managed-file integrity vs `.factory/manifest.yaml`, registry, agents |

Layouts: in the factory the skill registry is `product-template/.claude/skills/phase-skills.yaml`; installed
in a product (`.factory/tools/validation/`), it is the product's `.claude/skills/`. `AIF_SKILLS_DIR` overrides it.

## Tests
```bash
.venv/bin/python tools/validation/factory.py selftest
.venv/bin/python -m unittest discover -s tools/validation/tests -v
```

Run with `.venv/bin/python tools/validation/factory.py …`. Exit code 1 when errors are found.

## Severity
Coverage checks are **warnings** while the producing phase is `in_progress` and **errors** once it is
`complete`, `in_review`, `approved`, `stale` or `rejected`. Artifacts of `not_started` phases are skipped.
Check codes are listed in `foundation/standards/traceability-standard.md` and `foundation/quality-gates/gates.yaml`.
