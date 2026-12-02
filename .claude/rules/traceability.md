# Traceability

Stable IDs link every artifact. IDs are never reused or renumbered; retired items are marked `retired`.

| Prefix | Item | Defined in |
|---|---|---|
| `OBS` | Evidence item | `01-discovery/` |
| `Q` | Open question | `STATUS.md` |
| `S` | Screen (and states `S-###/<state>`) | `01-discovery/`, `03-design/` |
| `F` | Feature | `02-spec/` |
| `BR` | Business rule | `02-spec/` |
| `FL` | UX flow | `02-spec/` |
| `E` | Data entity | `02-spec/` |
| `NFR` | Non-functional requirement | `02-spec/` |
| `ADR` | Architecture decision | `04-architecture/adr/` |
| `T` | Implementation task | `04-architecture/backlog.md` |
| `TC` | Test case | `04-architecture/test-plan.md` |
| `CR` | Change request | `changes/` |

- Chain: `OBS → F/BR/FL/S/E → T → TC → test code / result`.
- `products/<slug>/traceability.md` holds the matrix and is updated whenever an ID is added or changed.
- Commits, code (KDoc/test names) and tests reference the IDs they implement or verify.
- Gate reviews check that no in-scope item lacks a forward link (spec → task → test) and no task or
  test lacks a backward link.
