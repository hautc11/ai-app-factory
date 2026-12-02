# Review — phase skills vs. master workflow (non-normative)

Date: 2026-12-02 · Reviewer: claude-code · Scope: `.claude/skills/app-*` (registry `phase-skills.yaml`,
shared `_shared/phase-protocol.md`, `app-review/gate-procedure.md`) against `workflow.yaml`, `phases.md`,
`lifecycle.md`, `gates.yaml`, `.claude/rules/*.md`, `foundation/standards/`, workspace templates and the
toolkit. Normative sources were **not** changed; every item below that needs a foundation change is a
proposal for human decision.

Deterministic part: `factory.py check-foundation` verifies the registry against `workflow.yaml` (one final
skill per phase, every output produced by a skill, `produces`/`requires` paths valid, steps ordered) and
each `SKILL.md` (name, `disable-model-invocation: true`, all 11 sections, runs pre/postflight with its own
`--skill`). Result at review time: 0 errors.

## A. Inconsistencies in the master workflow and foundation

| # | Severity | Where | Inconsistency | Proposed resolution | How the skills handle it now |
|---|---|---|---|---|---|
| A1 | high | `testing.md` ("each test names its `TC-###` (`test_ref`)"), `test-plan.yaml` template (`test_ref` "once written") vs `lifecycle.md` / `spec-driven.md` | `test_ref` is filled in P5, but `test-plan.yaml` is approved at G3; any edit is an `APPROVAL` error without a CR. | Move `test_ref` to `task-status.yaml` (or `test-results.yaml`), or exclude it from fingerprints. | `/app-test-design` leaves `test_ref` empty; `/app-implement` records test references in task-status `notes`. |
| A2 | high | `artifact-standard.md` (artifact `status: draft → in_review → approved`) vs fingerprint approval (`lifecycle.md`) | Setting `status: approved` in an artifact after the gate decision changes its fingerprint → `APPROVAL` error. | State that the gate record is the only approval record; artifacts stop at `in_review` (or exclude `status` from hashing). | Gate procedure sets `in_review` **before** fingerprinting and never writes `approved` into artifacts. |
| A3 | high | `phases.md` P0 exit ("version captured", device reachable) vs `reference-access.md` (ADB observation incl. `dumpsys package` only after G0) | P0 cannot read the reference version over ADB without breaking the rule. | Allow device listing and package metadata in P0, or require the version from the human. | `/app-init` runs `devicectl devices` only; the version comes from the human, or `app-info` after an explicit chat yes recorded as `DEC`. |
| A4 | high | `independence.md` / `independence-standard.md` (G4 checklist: deps listed in `07-release/licenses.md`) and starter README ("add font licenses to `07-release/licenses.md`" in P5) vs `workflow.yaml` (licenses.md is a P7 output) | G4 and P5 depend on an artifact that only P7 produces; P5 writing it breaks phase isolation. | Make a dependency/license inventory a P5 or P6 output, or move the check to G5 only. | `/app-verify` lists dependencies inside `independence-review.md`; `/app-release` writes `licenses.md`. |
| A5 | medium | `lifecycle.md` | No transition back from `complete` (P1, P5). G1 rejection or P2 gaps may need P1 rework; P6 failures need P5 code fixes, but P6 may not edit `app/` and P5 cannot restart. | Add `complete → in_progress` (agent, on human instruction, recorded as `DEC`) and define the P6→P5 loop. | Preflight refuses a `complete` phase with "ask the human"; `/app-verify` reports failures instead of fixing. |
| A6 | medium | `lifecycle.md` | For a gate covering two phases (G1, G4) it is not stated which phases become `rejected`; the validator only checks the gated phase. | Specify: gated phase `rejected`, non-gated phase stays `complete` unless the human reopens it. | Gate procedure §Record applies exactly that. |
| A7 | medium | `lifecycle.md` table vs `factory.py` `check_lifecycle` | Table: dependency must be `approved` (or `complete` for P1→P2, P5→P6). Validator also accepts `in_review` for a non-gated dependency, a state such phases never take. | Align: drop `in_review` from the validator or document it. | Preflight reuses the validator rule. |
| A8 | medium | `workflow.yaml` P7 inputs vs `release-notes.md` template ("reference `F-` / `CR-` IDs") | Release notes cite spec IDs but `spec.yaml` is not a P7 input. | Add `02-spec/spec.yaml` to P7 inputs. | `/app-release` reads it as a non-mandatory reference. |
| A9 | medium | `workflow.yaml` P6 inputs vs `tools/figma/README.md` ("Design ↔ code comparison (P6)") | P6 compares design and build but `03-design/design-map.yaml` is not a P6 input; no G4 item covers design parity. | Add design-map to P6 inputs and a G4 item, or drop the comparison from P6. | `/app-verify` treats it as optional, read-only. |
| A10 | medium | `phases.md` (P1–P7 all "one phase") vs the requested skill set | 10 phase skills for 8 phases: P1 and P4 are split (discover/analyze, plan/test-design), but lifecycle states and `status.yaml` have no sub-step notion. | Accept sub-steps as skill-level only (registry `step`), or add an optional `step` field to `status.yaml`. | Registry `step`/`final`/`requires`; progress derived from filled outputs (`factory.py status`). |
| A11 | low | `lifecycle.md` | Stale phases "set `state: stale` … and return to `in_progress`", but the agent-allowed transitions list only `not_started → in_progress → complete|in_review`. | List `→ stale` and `stale/rejected → in_progress` as agent transitions. | `/app-review invalidate` sets `stale`; phase skills set `in_progress` on rework. |
| A12 | low | `gates.yaml` GX-04 (manual) | "Self-review section completed" is now checkable. | Make GX-04 `auto` with a new check code (postflight's self-review rule). | `postflight` enforces filled self-review tables. |
| A13 | low | `traceability-standard.md` TR-07 vs `factory.py check_design` | TR-07 asks for the **first state** of each feature screen; the validator accepts any state of the screen. | Align wording or check. | — |
| A14 | low | Templates | Placeholders differ: `<New Product Name>` (brief, status, brand brief) vs `<Product name>` (theme.json); the workspace README names only the first. | Use one placeholder. | `factory.py init` and postflight handle both. |
| A15 | low | `workflow.yaml` gate record `commit` vs commit conventions | The record names the "commit under review", but the record itself is committed afterwards; ordering is undefined. | Document: commit outputs first, then record that SHA in the gate commit. | Gate procedure fixes that order. |
| A16 | low | `safety.md` / brief template | P5/P6 run the **product** app on "the test device named in the brief", but the brief has only a reference-app device row. | Add a row for product test devices, or state that the same device is used. | Skills use the brief's device; never boot one. |
| A17 | low | `.claude/agents/README.md`, `tools/README.md`, root `README.md` | Stale text: agents "planned"; tools "only documentation exists so far"; android-starter "not built yet"; status "no automation". | Refresh these docs. | Root README skills line and skills README updated; others left. |
| A18 | info | `phases.md` P3 / `theming.md` | Duplicating the master Figma file is a human step (the bridge cannot duplicate files); not stated in the phase guide. | Mention it in `phases.md` P3. | `/app-design` asks the human. |
| A19 | info | `gates.yaml` G5-01 | "Reproducible from a tagged commit" has no defined procedure or artifact. | Define it (rebuild from tag, compare unsigned hashes) in release-notes template. | `/app-release` records commands and hashes in release notes. |

## B. Inconsistencies in the skills (found and fixed during review, or remaining)

| # | Status | Finding |
|---|---|---|
| B1 | remaining | `.claude/skills/` could not be written from the session that built the skills (permission hook); files were staged and installed separately. |
| B2 | by design | All 12 skills use `disable-model-invocation: true`, including the read-only `/app-status`, because the request asked for manually invoked workflows. |
| B3 | by design | `/app-review` and `/app-status` own no phase (`phase: null` in the registry); `/app-review` is the only skill that writes gate decisions, and only from the human's chat statement. |
| B4 | limitation | Postflight cannot judge content quality (e.g. an unchanged `theme.json` passes); manual gate items (G2-02, G1-05, …) remain human judgement. |
| B5 | limitation | `allowed-tools` pre-approves tools in Claude Code; it does not restrict others. Prohibitions are stated in each skill's **Allowed tools** section. |

## Self-review
| Criterion | Result (pass/fail/n.a.) | Note |
|---|---|---|
| Every phase P0–P7 has exactly one final skill; every output produced | pass | `check-foundation` |
| Skills stop after their own step; none prepares a later phase | pass | Stop conditions in each SKILL.md |
| Reuses toolkit and templates instead of duplicating them | pass | factory.py, devicectl, dstokens, init_project.py, templates |
| Normative files unchanged | pass | Only proposals above |
