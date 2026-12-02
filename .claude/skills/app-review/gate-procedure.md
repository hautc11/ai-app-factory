# Gate procedure (used by the final skill of a gated phase and by /app-review)

`F` = `.venv/bin/python tools/validation/factory.py`; `<p>` = `products/<slug>`; gate → covered phases:
`foundation/workflows/workflow.yaml` `gates`; checklist: `foundation/quality-gates/gates.yaml`; record
format: `foundation/workflows/lifecycle.md`. Only a human decides (`.claude/rules/quality-gates.md`).

## Prepare (agent)
1. Preconditions: postflight of the phase's final skill passes; every other covered phase is `complete`
   (G1: P1, G4: P5); outputs committed (`<slug>: P<n> …`). Note that commit's SHA.
2. Set every covered Markdown/YAML output `status: in_review` (frontmatter / `meta.status`) **before**
   fingerprinting, then commit (`<slug>: P<n> ready for G<n>`) and use this commit's SHA as `commit`.
3. If `gates/G<n>.md` exists (re-review after rejection or stale): move the previous decision into
   `history` (`decision, approver, decided_at, commit, conditions`), keep the file.
   Otherwise copy `gates/_template.md` to `gates/G<n>.md` and set `gate: G<n>`.
4. Frontmatter: `status: pending`, `prepared_by: claude-code`, `prepared_at: <today>`, `commit: <sha>`,
   `approver/decided_at/conditions: null`, `fingerprints:` = output of `F fingerprint <p> --gate G<n>`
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

## Record a decision (agent, only on the human's explicit statement in chat)
Required from the human in chat: decision (`approved` | `approved_with_conditions` | `rejected`), their
name, and conditions (if any). Date = today unless they state one. Quote their words in the report.
1. `F gatecheck <p> --gate G<n>` must still pass (fingerprints fresh). If not: do not record; report that
   the artifacts changed after preparation and the gate must be re-prepared.
2. Frontmatter: `status`, `approver`, `decided_at`, `conditions` exactly as stated; keep `commit`,
   `fingerprints`. Append under `## Decision (human)` a verbatim quote of the decision with name and date.
3. `status.yaml`: approved / approved_with_conditions → every covered phase `approved`;
   rejected → the gated phase `rejected` (non-gated covered phase stays `complete`; reopening it needs the
   human's instruction, recorded as a `DEC`). Conditions → one `DEC-###` (category `process`, `source: gate`)
   and a `next_actions` entry each.
4. Do not touch the fingerprinted artifacts (their `status` stays `in_review`; the gate record is canonical).
5. `F check <p>` → 0 errors. Commit `<slug>: G<n> decision`. Stop; do not start the next phase.
