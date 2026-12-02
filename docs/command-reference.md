# Command reference

Installed into every product as `.factory/docs/command-reference.md`. All skills are manually invoked
(`disable-model-invocation: true`); they never invoke each other — `/app-next` reads the selected phase
skill's `SKILL.md` and executes it.

## Factory repository (Claude Code opened in the factory)
| Command | Arguments | Does | Writes |
|---|---|---|---|
| `/factory-new` | `<product-name> [--dest D] [--package P] [--device S]` | asks only for missing info, detects devices and the named package's metadata, dry-run, bootstraps, validates, reports next action | new product repo |
| `/factory-update` | `<product-path> [--apply] [--keep-local P]… [--take-factory P]… [--add-missing-seeds]` | dry-run sync of managed files, conflict report, apply on go-ahead, commit in product | product managed files + lock |
| `/factory-doctor` | `[product-path] [--tests]` | factory + product health (read-only) | — |
| `/factory-feedback` | `<summary> [--product P] [--category C]` | records `feedback/FB-###.md` | factory `feedback/` |

Script behind them: `.venv/bin/python tools/factory/factoryctl.py <new|update|doctor|feedback|plan>`
(`--help` per command). Exit codes: 0 ok, 1 validation failed, 2 refused (nothing written).

## Product repository (Claude Code opened in the product)
### Navigation
| Command | Arguments | Does |
|---|---|---|
| `/app-next` | `[--dry-run]` | `factory next .` decides; runs/resumes exactly one step; stops at gates |
| `/app-status` | — | phases, gates (approver/date), reviews, open Q/CR, blockers, next action, factory version |
| `/app-review` | `[P<n>\|<skill>]`, `prepare G<n>`, `audit G<n>`, `invalidate` | independent review by the reviewer subagent → `reviews/<skill>-NN.md`; gate (re)preparation; stale marking |
| `/app-approve` | `<G<n>\|CR-###> <approved\|approved_with_conditions\|rejected> [name] [conditions]` | validates the gate, records your decision verbatim, sets phase states |
| `/app-change` | `"<description>"` | raises `changes/CR-###.md` (next ID, `pending`) with traced impact: IDs, artifacts, stale gates, tests; tells you the `/app-approve CR-###` command |

### Phase skills (selected by `/app-next`; may be run directly)
| Command | Phase | Reviewer | Ends with |
|---|---|---|---|
| `/app-init` | P0 Intake & authorization | — | G0 prepared |
| `/app-discover` | P1 step 1 evidence capture | discovery-reviewer | evidence curated |
| `/app-analyze` | P1 step 2 model + report | analysis-reviewer | P1 complete |
| `/app-spec` | P2 Functional spec | spec-reviewer | G1 prepared |
| `/app-design` | P3 Product design (Figma bridge) | design-reviewer | G2 prepared |
| `/app-plan` | P4 step 1 architecture + backlog | plan-reviewer | P4 in progress |
| `/app-test-design` | P4 step 2 test plan | test-design-reviewer | G3 prepared |
| `/app-implement` | P5 Implementation, one task per run (`[T-###] [--batch N]`; first run creates `app/`) | implementation-reviewer (light per task, full at the end) | task done; last run: P5 complete |
| `/app-verify` | P6 Verification | implementation-reviewer | G4 prepared |
| `/app-release` | P7 Release preparation | release-reviewer | G5 prepared |

### What `/app-next` does in each state (`factory next .`)
| `action` | Meaning | Agent does |
|---|---|---|
| `run_skill` | a phase step is due or must be resumed (incl. rework after rejection or a CR, failed review); for P5 includes the next ready `task` | executes that skill |
| `apply_cr` | a CR is approved but not applied | edits its artifacts, bumps versions, `factory cr-applied` (CR applied, phases stale) |
| `invalidate` | an approved CR changed approved inputs | `/app-review invalidate` procedure |
| `human_decision` | gate or CR pending | stops; tells you the `/app-approve` command |
| `blocked` | unauthorized change to approved artifacts, or no phase can proceed | stops; lists blockers |
| `done` | all phases approved | stops |

### Tools (`.factory/bin/`)
| Tool | Main commands |
|---|---|
| `factory` | `check .`, `status .`, `next .`, `preflight . --skill S`, `postflight . --skill S`, `fingerprint . --gate G`, `gatecheck . --gate G`, `approve . --gate G --decision D --approver N --statement T`, `cr-impact . --ids …`, `cr-new . --title … --change … --reason … --ids …`, `cr-applied . --cr CR-###`, `trace .`, `hash .`, `doctor .`, `check-foundation`, `selftest` |
| `devicectl` | `devices`, `device-info`, `app-info`, `launch`, `screenshot`, `ui-dump`, … (`--help`) |
| `dstokens` | `check --theme 03-design/theme.json`, `kotlin`, `figma`, `figma-script` |
| `init-android` | P5 only: create `app/` from the Android starter (`--target app --package … --app-name … --theme 03-design/theme.json`) |

### Approval rules (enforced)
- Gates are prepared by phase skills (`status: pending`) and decided only through `/app-approve` with a
  human-stated decision and name; the validator refuses agent names, stale fingerprints, missing or
  failed reviews.
- Approved artifacts change only through an approved `CR-###` (`/app-change` → `/app-approve CR-###` →
  `/app-next` applies); affected gates become stale and are re-prepared by the normal flow. A rejected CR
  changes nothing.
