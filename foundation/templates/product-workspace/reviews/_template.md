---
product: <slug>
artifact: review
skill: app-<name>
phase: P<n>
reviewer: <agent-name>
reviewed_at: YYYY-MM-DD
commit: <sha>
verdict: pass
findings: {blocking: 0, major: 0, minor: 0}
---
# Review — <skill> #NN

Written by the reviewer subagent (`.claude/skills/_shared/review-procedure.md`). Copy to
`reviews/<skill>-NN.md`; never edit findings or verdict afterwards (append `## Dispositions` only).

## Scope
Outputs reviewed, commit, rules and checklist items applied.

## Findings
| ID | Severity | Where | Finding | Suggested fix |
|---|---|---|---|---|

## Checks run
Commands and results (e.g. `.factory/bin/factory check .`: 0 errors).
