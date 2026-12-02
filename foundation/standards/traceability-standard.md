# Traceability standard

Rule: `.claude/rules/traceability.md`. ID registry (prefixes, patterns, where defined):
`foundation/standards/ids.yaml`.

## ID rules
- Format `PREFIX-NNN`, zero-padded, ≥3 digits; unique within the product; never reused or renumbered.
- Items are not deleted after approval: set `scope: out_of_scope` with a `scope_decision`, or supersede
  via a new item and a `DEC`.
- States (`ST`) are globally numbered, not per screen.

## Link fields
| From | Field | To |
|---|---|---|
| any supported item | `evidence` / `questions` | `EV` / `Q` |
| `S` | `states` | `ST` (nested) |
| navigation | `from`, `to` | `S` / `ST` |
| `F` | `screens` | `S` |
| `F` | `offline.decision`, `scope_decision` | `DEC` |
| `FL` | `features`, `steps[].screen/state` | `F`, `S`, `ST` |
| `BR`, `E` | `features` | `F` |
| design-map entry | `screen`, `state` | `S`, `ST` |
| `T` | `implements`, `depends_on`, `tests`, `decision` | `F/FL/BR/E/NFR`, `T`, `TC`, `DEC` |
| `TC` | `verifies` | `F/FL/BR/NFR` |
| task-status / test-results | `id` / `tc` | `T` / `TC` |
| `DEC`, `Q` | `affects` | any |

## Requirements (checked by `factory.py check`, code in brackets)
| # | Requirement | Code | From |
|---|---|---|---|
| TR-01 | IDs match `ids.yaml` patterns and are unique | IDS | always |
| TR-02 | Every reference resolves to a defined ID | IDS | always |
| TR-03 | Every supported item satisfies its basis requirements | BASIS | P1 |
| TR-04 | Every in-scope screen is used by an in-scope feature or flow | TRACE_SPEC | P2 |
| TR-05 | No in-scope spec item is `unknown` | NO_UNKNOWN | P2 in review |
| TR-06 | Every in-scope feature has an offline strategy | OFFLINE | P2 |
| TR-07 | Every state used by an in-scope flow, and the first state of each in-scope feature screen, has a design-map entry | TRACE_DESIGN | P3 |
| TR-08 | Every in-scope F/FL/BR/E/NFR is implemented by ≥1 task | TRACE_TASKS | P4 |
| TR-09 | Every in-scope F/FL/BR/NFR is verified by ≥1 test case | TRACE_TESTS | P4 |
| TR-10 | Every task in the backlog has a status entry; all done at G4 | TASKS_DONE | P5 |
| TR-11 | Every test case has a result in the latest run | TRACE_RESULTS | P6 |

`factory.py trace` renders `_views/traceability.md`: spec item → evidence → screens → tasks → test cases → latest result.
