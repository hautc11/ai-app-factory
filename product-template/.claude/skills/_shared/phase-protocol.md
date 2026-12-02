# Phase protocol (shared by all phase skills)

Not a skill. Every `app-*` phase skill follows this protocol; its own SKILL.md adds the phase-specific
steps. Normative sources win over this file: `.factory/foundation/workflows/workflow.yaml` (inputs/outputs),
`lifecycle.md` (states), `.factory/foundation/quality-gates/gates.yaml` (checklists), `.claude/rules/*.md`.
`F` = `.factory/bin/factory`. `<p>` = `.` — this product repository's root (in foundation documents,
`products/<slug>/` means this root). `<slug>` = `product.slug` in `.factory/product.yaml`.

## A. Start (every skill)
1. Confirm this is a product repository: `.factory/product.yaml` and `.factory/manifest.yaml` exist.
   Otherwise stop: products are created from the factory with `/factory-new`.
2. Read `status.yaml`, `decisions.yaml`, `questions.yaml`, `.factory/product.yaml` and `git log --oneline -15`.
3. Run `F preflight <p> --skill <skill>`. Any `ERROR` or `RESULT: FAIL` → stop, report the output verbatim,
   change nothing. `INFO` lines are instructions (e.g. set `current_phase`).
4. Read every mandatory input of the phase (`workflow.yaml` `inputs`) and the skill's extra reading list.
   Never reconstruct a missing or unapproved input from memory or chat.
5. Set in `status.yaml`: `current_phase: P<n>`, `phases.P<n>.state: in_progress` (if it was `not_started`;
   keep `rejected`/`stale` until the rework is done, then `in_progress`), `updated`, `meta.updated`.

## B. Work
- Produce only the phase's declared outputs, starting from the files seeded at bootstrap from
  `.factory/foundation/templates/product-workspace/` (never re-create a template by hand).
- Never edit `.factory/` (factory-managed; changed only by `/factory-update` from the factory). Factory
  problems found here are reported for `/factory-feedback`, not patched locally.
- Keep `meta.product`/frontmatter `product`, `artifact`, `phase`; `version` stays as is until the phase
  is approved (afterwards only via an approved `CR`, `lifecycle.md`).
- Set artifact `status: draft` while working. Do **not** set `status: approved` in any artifact: the gate
  record is the approval record, and editing a fingerprinted file after approval breaks its fingerprint.
- Every decision or clarification the human gives in chat is written first: `DEC-###` in
  `decisions.yaml` (with `decided_by` = their name, `source: chat`), then acted on.
- Everything unknown becomes a `Q-###` in `questions.yaml` (`raised_in: P<n>`, `status: open`). Never fill
  an unknown with an assumption.
- Commit coherent increments as `<slug>: P<n> <summary>` (repo-local git identity, trailer from the
  session's attribution reminder). Never push unless the human asks.

## C. Finish (every skill)
1. Fill the `## Self-review` table of each Markdown output: each criterion `pass` / `fail` / `n.a.` with a
   note (`.claude/rules/self-review.md`). A `fail` that cannot be fixed → stop and report.
2. Run what can be run (validators, builds, tests) and `F check <p>`.
3. Run `F postflight <p> --skill <skill>`. Fix every error and repeat. Never edit approved artifacts,
   expected results or assertions to turn a check green (`.claude/rules/spec-driven.md`).
3a. Independent review (skills whose registry entry has a `reviewer`): commit the outputs, then follow
   `.claude/skills/_shared/review-procedure.md`. Verdict `fail` → fix the blocking findings, re-run
   postflight, commit, and request a new review; never edit or delete a review record to pass. A gate
   cannot be prepared while the latest review of a covered skill is missing or `fail` (`F gatecheck`).
4. Non-final skill: `status.yaml` keeps `P<n>: in_progress`; add `next_actions` naming the next skill
   (`F status <p>` shows it).
   Final skill of a non-gated phase (P1, P5): set `P<n>: complete`.
   Final skill of a gated phase: follow `.claude/skills/_shared/gate-procedure.md` §Prepare, which sets
   `P<n>: in_review`.
5. Run `F check <p>` once more (must show 0 errors), update `next_actions`, `notes`, `meta.updated`, commit.
6. Report: outputs, checks run with results, open `Q`, what the human must decide, the next skill to run.
   **Stop. Never start the next skill or phase** (`/app-next` starts the next one when the human runs it).

## D. Failure handling (common)
| Situation | Action |
|---|---|
| Preflight fails | Stop; report; suggest `/app-status`. No file changes. |
| Reviewer verdict `fail` twice on the same finding | Stop; report the disagreement for the human to decide (`DEC`). |
| `.factory/` missing or modified (manifest mismatch) | Stop; ask the human to run `/factory-doctor` or `/factory-update` from the factory. |
| Input missing / invalid / unapproved | Stop; report the path and the validator message. |
| Approved artifact needs a change | Stop; tell the human to raise it with `/app-change "<description>"` (or, when they ask you to, follow `_shared/change-procedure.md` §Create). Never edit the approved artifact. |
| Rule conflict or ambiguous request | Stop and ask (`CLAUDE.md`: precedence in `rule-application.md`). |
| Destructive or risky action needed | Ask in chat for that exact action; proceed only on an explicit yes (`safety.md`). |
| Tool / device / Figma unavailable | Stop; record the blocker in `status.yaml` `notes` and `next_actions`; commit what is valid. |
| Postflight cannot be made green | Leave the phase `in_progress`; report every remaining error. |

## E. Stop conditions (common)
The skill ends — without starting anything else — when any of these holds:
- its phase step is done and reported (C.6);
- a failure from D occurred;
- the human must decide (gate, CR, scope, authorization, `Q` that blocks the work).
