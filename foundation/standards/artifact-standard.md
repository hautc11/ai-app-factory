# Artifact standard

## Format policy
| Use | Format | Why |
|---|---|---|
| Itemized data with IDs and links (evidence, screens, spec items, tasks, tests, results, decisions, questions, status) | **YAML** (tokens: JSON) validated by `foundation/schemas/` | Machine checks: IDs, references, coverage, invalidation |
| Narrative, rationale, reviews, approvals | **Markdown** with YAML frontmatter | Human review |
| Derived overviews (traceability matrix) | Generated Markdown in `_views/` | Never hand-edited; no drift |

Each fact has **one canonical home**. Markdown documents cite IDs; they do not restate itemized YAML data.

## Canonical artifacts
Normative list with phases, formats and schemas: `foundation/workflows/workflow.yaml`.

| Artifact | Canonical for |
|---|---|
| `status.yaml` | Phase states, current phase, next actions (handoff) |
| `decisions.yaml` | All decisions (`DEC`): product, scope, architecture, dependency, design, process |
| `questions.yaml` | Open questions (`Q`) |
| `01-discovery/evidence.yaml` | Evidence items (`EV`) and their provenance |
| `01-discovery/screens.yaml` | Screens (`S`), states (`ST`), navigation |
| `02-spec/spec.yaml` | Features, flows, rules, entities, NFRs, offline strategy per feature |
| `03-design/theme.json` | Product theme over the Master Design System tokens (repo wins over Figma) |
| `03-design/design-map.yaml` | Screen state → Figma node → exported image |
| `04-architecture/backlog.yaml` | Tasks (`T`) and what they implement |
| `04-architecture/test-plan.yaml` | Test cases (`TC`) and expected results — the verification baseline |
| `05-implementation/task-status.yaml` | Task progress (kept apart so the approved backlog stays unchanged) |
| `06-verification/test-results.yaml` | Test runs and per-`TC` results |
| `gates/G<n>.md` (frontmatter) | Approval record and approved fingerprints |
| `changes/CR-###.md` (frontmatter) | Change requests to approved artifacts |

## Metadata
- YAML/JSON artifacts start with `meta: {product, artifact, version, status, updated}`.
- Markdown artifacts start with frontmatter `{product, artifact, phase, version, status, updated}`
  (`foundation/schemas/markdown-frontmatter.schema.json`) and end with a `## Self-review` section.
- `status`: `draft` → `in_review`. Artifacts never carry `approved`: the gate record (`gates/G<n>.md`) is the
  only approval record (editing a fingerprinted artifact after approval would break its fingerprint).
  Versioning: `foundation/workflows/lifecycle.md`.

## Naming
- Product slug: lowercase kebab-case of the **new** product name.
- Evidence files: `01-discovery/evidence/EV-###_<short-desc>.<ext>` (curated, redacted).
- Design exports: `03-design/screens/<S-###>_<ST-###>.png`.
- Commits: `<slug>: P<n> <summary>`, `<slug>: G<n> prepared|decision`, `<slug>: CR-### <summary>`.

## Workspace
Template: `foundation/templates/product-workspace/`, seeded into the product repository root by `/factory-new`
(`products/<slug>/` in older text means that root). Review records: `reviews/<skill>-NN.md` (schema `review-record`). Git-ignored per
product: `reference-app/` (raw captures, APKs, `decompiled/`) and `private-evidence/` (unredacted).
