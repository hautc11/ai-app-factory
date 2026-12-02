# Architecture — factory and product repositories

Version: factory 0.2.1, product layout 1 (2026-12-02). Supersedes the in-repo `products/<slug>/` layout.

## 1. Two kinds of repositories
| | Factory repository (this one) | Product repository (one per app) |
|---|---|---|
| Purpose | the method: workflow, standards, templates, design system, starter, tools, skills | one app's artifacts, decisions, approvals and code |
| Created by | git clone | `/factory-new` → `tools/factory/factoryctl.py new` |
| Location | anywhere | outside the factory and outside any git repository (refused otherwise) |
| History | factory commits | own history, starting with a bootstrap commit naming the factory version and commit |
| Remote | factory remote | none by default; added only after explicit approval; never pushed automatically |
| Claude Code commands | `/factory-new`, `/factory-update`, `/factory-doctor`, `/factory-feedback` | `/app-next`, `/app-status`, `/app-review`, `/app-approve`, phase skills `/app-init` … `/app-release` |

No submodules and no nested repositories: products carry a **copy** of the factory-managed files, pinned by
`.factory/manifest.yaml`, so each product builds and validates on its own and survives factory changes.

## 2. Product repository layout
```
<product>/
├── CLAUDE.md                 managed   agent instructions (imports PRODUCT.md)
├── PRODUCT.md, README.md     seeded    product-owned notes / readme
├── .gitignore                managed
├── .claude/
│   ├── settings.json         managed   permissions (push / remote changes ask)
│   ├── rules/                managed   13 principles as rules
│   ├── skills/               managed   app-* skills, phase-skills.yaml, _shared procedures
│   └── agents/               managed   8 reviewer subagents
├── .factory/
│   ├── manifest.yaml         lock      factory name, version, layout, commit, history, managed file hashes
│   ├── product.yaml          seeded    slug, name, intake hints, integrations (MCP server names only)
│   ├── python                local     interpreter pointer (git-ignored)
│   ├── bin/                  managed   factory, devicectl, dstokens, init-android wrappers
│   ├── foundation/           managed   workflows, standards, schemas, quality-gates, templates, design-system, android-starter
│   ├── tools/                managed   validation, adb, design-tokens, figma, apk-analysis
│   └── docs/                 managed   command-reference, mcp-setup
├── 00-intake/ … 07-release/  seeded    phase artifacts (protected)
├── status.yaml, decisions.yaml, questions.yaml, gates/, changes/, reviews/, _views/   seeded (protected)
└── app/                      created in P5 by init-android (protected)
```
In foundation documents, `products/<slug>/` denotes the product root (`.`). `factory.py` detects the
layout: installed under `.factory/` it treats the repository root as the product and reads the slug
from `.factory/product.yaml`. No Android source exists until P5 creates `app/`; the starter template
sits under `.factory/foundation/android-starter/` as a managed template.

## 3. Ownership classes (`factory.yaml`)
| Class | Written by | Update behavior |
|---|---|---|
| `managed` | factory | `/factory-update` replaces a file only if the product copy is unchanged since install (hash in the lock); local edit + factory change = CONFLICT; nothing is written while any conflict is unresolved |
| `seeded` | factory once, then product | never overwritten; a template file that is *missing* in an older product is reported (`SEED_AVAILABLE`) and created only with `--add-missing-seeds` |
| `protected` | product only | any sync plan that would write these paths is refused, whatever the mappings say: phase folders, `app/`, gates, changes, reviews, status/decisions/questions, product config, lock |

## 4. Version management
- `factory.yaml` `factory.version` (semver) and `layout`; content is always installed from a **git commit**
  of the factory (default HEAD; `--from-worktree` is for development and is recorded as `<sha>-dirty`).
- Product lock `.factory/manifest.yaml`: version, commit, ref, source remote, `history` of bootstrap/updates,
  sha256 of every managed file (+ `local_override` for kept local changes), seeded hashes (informational).
- `/factory-update`: dry-run → per-file actions (`ADD`, `UPDATE`, `REMOVE`, `SAME`, `UNCHANGED`,
  `LOCAL_MODIFIED`, `MISSING`, `CONFLICT`, `SEED_AVAILABLE`) → explicit resolutions (`--keep-local`,
  `--take-factory`) → apply → product validation → commit in the product. Requires a clean product tree.
- Approvals are never invalidated by updates (0.3.0): gate records store `factory_version`; an approved
  artifact stays valid against the factory version it was approved under. `/factory-update` classifies each
  change as **tooling** (applies directly) or **requirement** (rules, templates, gate checklists, workflows,
  standards, schemas, design system); requirement changes that touch an approved phase are reported and
  written to the lock as `re_review_recommended` (`factory status` shows them). Checks and outputs added
  later carry `since:` in `gates.yaml` / `workflow.yaml` and are warnings for gates approved under an older
  version. New requirements apply to unapproved phases, and to approved ones only through a human CR.
- **Master Design System releases** (0.3.0): fingerprinted DS files are distributable only when they match
  the latest approved `foundation/design-system/review/ds-review-vX.Y.md`. `/factory-design-system` makes a
  change, syncs/reads back the master Figma file, and creates a pending record (`factoryctl ds-review`); a
  human decides (`factoryctl ds-approve`). `new`/`update` refuse otherwise; `check-foundation` errors on an
  uncovered change and warns on a pending one.

## 5. Workflow, gates and reviews
Phases P0–P7 and gates G0–G5 are unchanged (`foundation/workflows/workflow.yaml`, `lifecycle.md`). Additions:
- **Independent review**: each phase skill (except P0) names a reviewer subagent in `phase-skills.yaml`.
  After postflight, the reviewer writes `reviews/<skill>-NN.md` (schema `review-record`). `factory.py`
  enforces it: `REVIEW` errors when an `in_review`/`approved` phase lacks a passing latest review;
  `gatecheck` refuses a gate without them; gates.yaml `GX-06` (auto, code `REVIEW`).
- **`factory next`** derives the next action from persisted state only (pending gate/CR → human decision;
  stale → invalidate; unauthorized change → blocked; otherwise the due phase step, including resume after
  a missing/failed review and rework after rejection).
- **`factory approve`** is the only writer of gate/CR decisions; it re-runs `gatecheck`, refuses agent
  names, missing statements, stale fingerprints and missing/failed reviews, then records the decision
  verbatim and updates phase states.

- **Change requests** (0.2.1): `/app-change` raises `changes/CR-###.md` with impact traced by
  `factory cr-new` (reverse trace links from the seed IDs → affected IDs, artifacts, approved artifacts,
  stale gates/phases, test cases, tasks), `status: pending`. `/app-approve CR-###` decides. `factory next`
  returns `apply_cr` for an approved, unapplied CR; `/app-next` owns application
  (`_shared/change-procedure.md` §Apply): edit only the CR's artifacts, bump versions, then
  `factory cr-applied` marks the CR `applied` and the affected phases `stale`; the next `/app-next` reworks
  the earliest stale phase and re-prepares its gate. Rejected CRs change nothing. Stale marking is
  precise: a stale gate makes its gated phase stale, and a non-gated covered phase (P1, P5) only if its
  own inputs/outputs changed.
- **Task-by-task P5** (0.2.1): `app-implement` is `per_task` in the registry; `factory next` returns
  `run_skill app-implement` with `task` = the in-progress task, else the first `todo` whose `depends_on`
  are done, until all tasks are done; then the completion run (full build/lint/tests, postflight, full
  review). Each task gets a light reviewer check recorded in task-status `notes`.

- **Checkpoints and loops** (0.3.0, `lifecycle.md`): discovery checkpoint (`exploration-state.yaml`,
  frontier-driven batches, coverage acceptance by DEC), design checkpoints (`design-progress.yaml`, DC1
  visual direction then one flow per checkpoint, human decisions via `factory approve --checkpoint`), and
  the P6 self-correction loop (`defects.yaml` BUG-###, RCA classes, task `rework` of a complete P5 while P6
  works, 3-iteration cap, full regression before G4, equivalence report). Registry fields `resume` / `after`
  / `may_be_empty` drive `factory next` / preflight; new check codes EXPLORATION, DESIGN_PROGRESS, DEFECTS,
  REGRESSION, EQUIVALENCE (G1-07, G2-05, G4-05…08).
- **Simpler approval** (0.3.0): `factory pending` lists what awaits a human; `factory approve` without a
  target decides the single pending item; `product.approver` (registered at `/factory-new`) is the default
  name; the verbatim statement is always required.

## 6. MCP
User-level `figma-console` connection config; product repositories hold only the server name
(`.factory/product.yaml`) and Figma document references/mappings (`03-design/design-map.yaml`). See `mcp-setup.md`.

## 7. Decisions (factory level)
| ID | Decision | Why |
|---|---|---|
| AD-01 | Products are independent repos with copied, hash-locked factory files | independence, reproducibility, no submodule friction |
| AD-02 | Factory content installed from git commits, not the working tree | every product names an exact factory state |
| AD-03 | Phase skills moved from the factory to `product-template/.claude/skills/` and adapted (`F` = `.factory/bin/factory`, product root `.`) | reuse, single canonical copy |
| AD-04 | Rules moved to `product-template/.claude/rules/`; the factory imports the ones that apply to it | single canonical copy |
| AD-05 | `foundation/templates/product-workspace/` stays the single source of artifact directories; `product-template/` holds the repo skeleton; `factory.yaml` composes them | avoids duplicating templates referenced by standards |
| AD-06 | Before G0, only device listing and the named package's metadata may be read (`reference-access.md`) | lets `/factory-new` and `/app-init` capture the version (skills-review A3) |
| AD-07 | Gate decisions are written only by `factory approve` via `/app-approve` | deterministic, testable human-only approval |
| AD-08 | Reviews are living artifacts `reviews/`, required by gates | persisted, independent findings |
| AD-09 | `/app-next` (action `apply_cr`) is the single owner of applying approved CRs | one clear owner; human decides via `/app-approve` |
| AD-10 | P5 runs one backlog task per invocation (`per_task`) | small reviewable increments; resumable from state |
| AD-11 | Long phases are checkpointed in committed artifacts (exploration state, design progress, defects), not gates | resumable from the repo; human checkpoints without gate overhead |
| AD-12 | Defect rework reopens tasks, not the complete P5 phase | P5 is not approved until G4, so no approved artifact changes; lifecycle stays simple |
| AD-13 | Approvals are bound to the factory version they were made under; updates only recommend re-review | factory evolution never silently invalidates human decisions |
| AD-14 | The Master Design System is versioned by its review records; distribution requires an approved one | only human-approved DS reaches products |

## 8. Migration of the previous layout
The factory held no product workspaces (`products/` contained only a README), so nothing was migrated.
`factory.py init --dest` still creates a bare workspace for tests; it is not a supported way to start products.
