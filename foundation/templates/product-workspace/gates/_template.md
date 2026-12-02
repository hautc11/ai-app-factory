---
gate: G0
status: pending              # agent sets pending; only a human sets approved | approved_with_conditions | rejected
prepared_by: claude-code
prepared_at: YYYY-MM-DD
commit: null                 # commit under review
approver: null
decided_at: null
conditions: null
factory_version: null        # written by `factory approve` (factory version the approval was made under)
factory_commit: null
fingerprints: {}             # paste output of: .factory/bin/factory fingerprint . --gate G<n>
history: []                  # previous decisions, appended on re-review
---
# Gate G<n> — <name>

Copy to `gates/G<n>.md` and set `gate:`.

## Scope
Phases covered and artifacts under review (see fingerprints).

## Checklist
Items for this gate from `foundation/quality-gates/gates.yaml` (common + gate-specific).

| ID | Type | Check | Result (pass/fail/n.a.) | Evidence |
|---|---|---|---|---|

## Validator output
Summary of `.factory/bin/factory check .`.

## Self-review
Agent's assessment, risks and open questions (`Q-`).

## Decision (human)
Recorded in the frontmatter: status, approver, decided_at, commit, conditions.
