# factory — bootstrap and sync of product repositories

`factoryctl.py` is the deterministic part of `/factory-new`, `/factory-update`, `/factory-doctor` and
`/factory-feedback`. Manifest: `factory.yaml`. Architecture: `docs/architecture.md`.

```bash
.venv/bin/python tools/factory/factoryctl.py new ../notely --name "Notely" --dry-run
.venv/bin/python tools/factory/factoryctl.py new ../notely --name "Notely" --reference-package com.example.ref --device emulator-5554
.venv/bin/python tools/factory/factoryctl.py update ../notely --dry-run
.venv/bin/python tools/factory/factoryctl.py doctor ../notely
.venv/bin/python tools/factory/factoryctl.py ds-status                       # Master Design System approval state
.venv/bin/python tools/factory/factoryctl.py ds-review --version 0.2         # after a DS change: pending review record
.venv/bin/python tools/factory/factoryctl.py ds-approve --version 0.2 --decision approved --approver "<name>" --statement "<words>"
```

| Guarantee | How |
|---|---|
| Independent repo, no nesting | refuses destinations inside the factory or any git work tree; own `git init`, bootstrap commit |
| No overwrite | refuses an existing non-empty destination |
| Exact provenance | content from `git archive <ref>` (default HEAD); lock records version + commit + file hashes |
| Local-only git | remote only with `--remote URL --approve-remote`; never pushes |
| Product work never overwritten | `protected` paths refused; seeded files never synced; local edits → CONFLICT; all-or-nothing apply |
| Validated output | runs the product's own `factory check-foundation`, `check`, `doctor`, `next` |
| Only approved DS distributed | `new`/`update` refuse when fingerprinted DS files differ from the latest approved `ds-review-v*.md` |
| Approvals never invalidated | `update` classifies tooling / requirement changes; requirement changes touching approved phases → `re_review_recommended` in the lock; `status.yaml` and gate records untouched |
| Registered approver | `new --approver-name` writes `product.approver` (default name for `/app-approve`; statements still required) |

Exit codes: 0 ok · 1 validation failed · 2 refused / conflicts (nothing written).
Tests: `.venv/bin/python -m unittest discover -s tools/factory/tests -v` (builds a temporary factory git repo
from the working tree and creates products in a temp folder).
