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

Run with `.venv/bin/python tools/validation/factory.py …`. Exit code 1 when errors are found.

## Severity
Coverage checks are **warnings** while the producing phase is `in_progress` and **errors** once it is
`complete`, `in_review`, `approved`, `stale` or `rejected`. Artifacts of `not_started` phases are skipped.
Check codes are listed in `foundation/standards/traceability-standard.md` and `foundation/quality-gates/gates.yaml`.
