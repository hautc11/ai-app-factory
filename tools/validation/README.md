# Validation

`factory.py` validates the foundation and product workspaces against the normative definitions
(`foundation/workflows/workflow.yaml`, `foundation/standards/ids.yaml`, `foundation/quality-gates/gates.yaml`,
`foundation/schemas/`).

## Setup (once)
```bash
python3 -m venv .venv && .venv/bin/pip install -r tools/validation/requirements.txt
```

## Commands
| Command | Purpose |
|---|---|
| `factory.py check-foundation` | Workflow consistency (dependencies, inputs produced upstream, duplicate artifacts, gate coverage), templates valid, checklist codes known |
| `factory.py check products/<slug> [--json]` | Required artifacts, schemas, placeholders, ID validity/uniqueness, broken references, basis rules, traceability coverage, lifecycle, approvals, versioning, downstream invalidation |
| `factory.py fingerprint products/<slug> --gate G<n>` | Fingerprints block for a gate record |
| `factory.py hash products/<slug>` | sha256 of evidence files |
| `factory.py trace products/<slug>` | Generate `_views/traceability.md` |
| `factory.py selftest` | Built-in tests on a temporary workspace |
| `factory.py init <slug> --name "<Name>"` | Create `products/<slug>/` from the workspace template (P0 start; never overwrites) |
| `factory.py preflight products/<slug> --skill <name>` | Entry check of a phase skill: phase state, dependencies, phase isolation, mandatory inputs, skill `requires`, upstream integrity |
| `factory.py postflight products/<slug> --skill <name>` | Exit check: produced outputs filled (no placeholders, non-empty lists, self-review results, column rules); a phase's final skill must validate as `complete` / `in_review` |
| `factory.py gatecheck products/<slug> --gate G<n>` | Prepared gate record: `pending`, commit set, fresh fingerprints, every checklist item with a result (auto items agree with `check`), validator output and self-review sections |
| `factory.py status products/<slug> [--json]` | Phase states, gates, open questions / CRs, next skill to run |

Phase skills and their registry: `.claude/skills/` (`phase-skills.yaml`); `check-foundation` also validates the
registry against `workflow.yaml` and the structure of each `SKILL.md`. `AIF_SKILLS_DIR` overrides the skills
directory (tests, staging).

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
