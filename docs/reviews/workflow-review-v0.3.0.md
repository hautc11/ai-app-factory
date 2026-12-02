---
review: WF-REVIEW-0.3.0
subject: Master workflow changes in factory 0.3.0 (seven improvements)
status: approved             # only a human sets approved | approved_with_conditions | rejected
prepared_by: claude-code
prepared_at: 2026-12-02
approver: hautc11
decided_at: 2026-12-02
decision_notes: "Approved in chat by the user, verbatim: \"Ok. Approve. Push đi.\" No conditions stated; the open points in section 4 remain follow-ups."
base_commit: 6fd4b42
---
# Workflow review — factory 0.3.0

**Decision requested:** approve, approve with conditions, or reject the master workflow changes below as
the method for products created or updated from factory 0.3.0. Only a human decides; record it in this
file's frontmatter with the decision quoted verbatim. Changelog: [`../../CHANGELOG.md`](../../CHANGELOG.md).

## 1. Changes to normative workflow sources
| # | Improvement | Normative changes | Enforcement |
|---|---|---|---|
| 1 | Discovery checkpoints | `workflow.yaml` P1 output `01-discovery/exploration-state.yaml` (`since: 0.3.0`); schema `exploration-state`; template; `lifecycle.md` §Checkpoints; `phases.md` P1 exit; registry `app-discover.resume: exploration`, `app-analyze.after: exploration` | `EXPLORATION` check, G1-07; `factory next` batches; preflight of `app-analyze` |
| 2 | Master Design System workflow | factory skill `/factory-design-system`; `factoryctl ds-status/ds-review/ds-approve`; distribution guard | `Source.validate` refuses unapproved DS; `check-foundation` DS check |
| 3 | Design checkpoints (P3) | P3 output `03-design/design-progress.yaml`; schema `design-progress`; ids `other.checkpoint`; `lifecycle.md`; `phases.md` P3 exit; registry `app-design.resume: design` | `DESIGN_PROGRESS` check, G2-05; `factory approve --checkpoint`; `factory next` checkpoint |
| 4 | Self-correction loop (P6/P5) | P6 outputs `defects.yaml`, `06-verification/evidence/`; ID `BUG`; task status `rework` (+`defects`); test-run `kind`; `lifecycle.md` §Defect rework (rework of a complete P5 while P6 works; cap 3); `phases.md` P5/P6 exits; registry `app-verify.resume: verification` | `DEFECTS`, `REGRESSION` checks, G4-05/06; preflight/postflight rework mode; `factory next` loop steps |
| 5 | Simpler approval | `factory pending`; `approve` without target / approver; `product.approver` in `.factory/product.yaml`; `/factory-new --approver` | verbatim statement still mandatory; agent names refused |
| 6 | Factory updates vs approvals | gate-record `factory_version`/`factory_commit`; `since:` on outputs/checks; `lifecycle.md` §Factory versions; update classification and `re_review_recommended` in the lock | relaxed severities for older approvals; `update` never writes `status.yaml` or gates |
| 7 | Equivalence report | P6 output `equivalence-report.md` (template); P6 input `01-discovery/evidence.yaml` | `EQUIVALENCE` check, G4-07; manual G4-08 (key flows on both apps) |

Self-correction flow implemented by `/app-verify` + `/app-implement` (matches the requested diagram):
Execute Test → Pass? → yes: Record Result · no: Capture Evidence → Root Cause Analysis → Implementation
issue? → yes: Fix Source Code (`/app-implement`, task `rework`) → Rebuild and Retest (`/app-verify`,
targeted run) → Pass? … · no: Create CR (test/spec) or Report Blocker (environment). Record Result →
Regression Test (full run, `kind: regression`) → Prepare G4.

## 2. Decisions taken in the design (for your review)
| # | Decision | Alternative not taken |
|---|---|---|
| D1 | Defect rework keeps P5 `complete` and reopens tasks (`rework`), allowed only while P6 is working | reopening P5 to `in_progress` (needs new lifecycle transitions, loses the P6 context) |
| D2 | Coverage acceptance is a `scope` DEC cited in `coverage_accepted` | a separate gate |
| D3 | Design checkpoints are recorded in `design-progress.yaml` by `factory approve --checkpoint` (verbatim statement), not gate records | a mini-gate per flow (heavier, fingerprints per batch) |
| D4 | Gate records without `factory_version` (pre-0.3.0) count as older: new requirements are warnings for them | treating absent as current (would break existing approvals) |
| D5 | Requirement-type sources: rules, templates, gate checklists, workflows, standards, schemas, design system; skills, agents, tools and docs are tooling | classifying skills/agents as requirements (more noise) |
| D6 | DS version = the latest approved `ds-review-vX.Y.md`; no separate version file | a VERSION file (one more fingerprint to maintain) |
| D7 | Equivalence `intentionally_different` must cite a recorded DEC or an approved/applied CR; coverage % is recomputed and must match within 0.5 | free-text justification |
| D8 | `REGRESSION` requires the latest run to be `kind: regression` with every TC passing and no defect `fixed` but untested | comparing commit order (not available offline in the validator) |

## 3. Verification evidence
| Check | Result | How |
|---|---|---|
| Foundation consistency | 0 errors | `.venv/bin/python tools/validation/factory.py check-foundation` |
| Built-in selftest | 17/17 pass (incl. legacy approval stays valid, open frontier blocks P1 completion) | `factory.py selftest` |
| Validation unit tests | 33 pass (6 new: discovery resume/acceptance, design checkpoints + checkpoint approval, defect loop + regression, equivalence report, pending/approve with factory_version, registered approver) | `unittest discover -s tools/validation/tests` |
| factoryctl integration tests | 10 pass (3 new: update classification + re-review recommendation without invalidation, approver registration, DS guard/review/approval with v0.1 record untouched) | `unittest discover -s tools/factory/tests` |
| adb, design-tokens suites | 34 and 23 pass | `unittest discover -s tools/adb/tests`, `tools/design-tokens/tests` |
| Fresh product (worktree before commit, then HEAD after commit) | check-foundation, check, doctor 0 errors; `next` → `/app-init`; new artifacts seeded; `pending` empty; `product.approver` registered | `factoryctl new` in a temp folder |
| Android / Figma / MCP | **not verified** — no device run, no Figma write, no MCP call was made for this change | — |

## 4. Open points
- `/factory-design-system` Figma steps (sync, file-name check, parity read-back) are documented, not executed.
- The design-system README still says "v0.1, approved"; the skill updates it on the next DS release.
- Products already approved at G1/G2/G4 under 0.2.x will show "re-review recommended" after `/factory-update`.

## Self-review
| Criterion | Result (pass/fail/n.a.) | Note |
|---|---|---|
| Approved DS v0.1 record and fingerprinted files unchanged | pass | `factoryctl ds-status`: no change |
| Human-only decisions preserved (gates, CRs, checkpoints, DS) | pass | all writers refuse agent names and need a statement |
| Approvals never invalidated by factory updates | pass | factoryctl test asserts `status.yaml` and gate record unchanged |
| Normative sources consistent (`check-foundation`) | pass | 0 errors |
| No Android/Figma/MCP verification claimed | pass | §3 last row |

## Decision (human)
**Approved** by hautc11 on 2026-12-02 (chat: "Ok. Approve. Push đi."). No conditions. Later changes to the normative workflow sources go through a new workflow review.
