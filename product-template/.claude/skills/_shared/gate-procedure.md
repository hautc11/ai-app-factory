# Gate procedure (used by the final skill of a gated phase, /app-review prepare and /app-approve)

`F` = `.factory/bin/factory`; `<p>` = `.` (this product repository root); gate → covered phases:
`.factory/foundation/workflows/workflow.yaml` `gates`; checklist: `.factory/foundation/quality-gates/gates.yaml`; record
format: `.factory/foundation/workflows/lifecycle.md`. Only a human decides (`.claude/rules/quality-gates.md`).

## Prepare (agent)
1. Preconditions: postflight of the phase's final skill passes; every other covered phase is `complete`
   (G1: P1, G4: P5); outputs committed (`<slug>: P<n> …`); the latest review record of every covered skill
   with a reviewer has verdict `pass` or `pass_with_findings` (`review-procedure.md`).
2. Set every covered Markdown/YAML output `status: in_review` (frontmatter / `meta.status`) **before**
   fingerprinting, then commit (`<slug>: P<n> ready for G<n>`) and use this commit's SHA as `commit`.
3. If `gates/G<n>.md` exists (re-review after rejection or stale): move the previous decision into
   `history` (`decision, approver, decided_at, commit, conditions, factory_version`), keep the file.
   Otherwise copy `gates/_template.md` to `gates/G<n>.md` and set `gate: G<n>`.
4. Frontmatter: `status: pending`, `prepared_by: claude-code`, `prepared_at: <today>`, `commit: <sha>`,
   `approver/decided_at/conditions/factory_version/factory_commit: null` (written by `F approve`), `fingerprints:` = output of `F fingerprint <p> --gate G<n>`
   (paste the indented lines verbatim; any `# MISSING` line → stop).
5. Body: `## Scope` (covered phases, artifacts); `## Checklist` table with header
   `| ID | Type | Check | Result (pass/fail/n.a.) | Evidence |` and one row for **every** common item
   (`GX-*`) and every item of the gate, copied from `gates.yaml`. Auto items: result from `F check`
   (pass only when that code has no error). Manual items: agent's judgement with evidence (file, ID, EV).
   `## Validator output`: summary of `F check <p>` (counts + every warning). `## Self-review`: risks,
   low-confidence items, open `Q`, deviations. Leave `## Decision (human)` empty.
6. Set covered gated phase `in_review` in `status.yaml` (non-gated covered phase stays `complete`);
   `next_actions: ["Human decision on G<n>"]`.
7. `F gatecheck <p> --gate G<n>` and `F check <p>` → 0 errors. Commit `<slug>: G<n> prepared`. Stop.

## Record a decision (`/app-approve` only — the human invokes it and states the decision)
Required from the human in chat: decision (`approved` | `approved_with_conditions` | `rejected`) in their own
words, and conditions (if any). Name: stated by them, or the `product.approver` registered in
`.factory/product.yaml` (shown to them first). Date = today unless they state one. Quote their words.
`/app-approve` without arguments finds the single pending item (`F pending <p>`).
1. `F approve <p> --gate G<n> --decision <d> --approver "<name>" --statement "<verbatim>" [--conditions "<c>" …]`
   does the deterministic part: it re-runs `gatecheck` (refuses on stale fingerprints, missing review or a
   non-pending record), writes `status`, `approver`, `decided_at`, `conditions`, `factory_version` /
   `factory_commit` (the factory the approval was made under) and the verbatim quote under
   `## Decision (human)`, and sets phase states: approved / approved_with_conditions → every covered phase
   `approved`; rejected → the gated phase `rejected` (a non-gated covered phase stays `complete`; reopening
   it needs the human's instruction, recorded as a `DEC`).
2. Conditions → one `DEC-###` each (category `process`, `source: gate`) and a `next_actions` entry.
3. Do not touch the fingerprinted artifacts (their `status` stays `in_review`; the gate record is canonical).
4. `F check <p>` → 0 errors. Commit `<slug>: G<n> decision`. Stop; do not start the next phase.
