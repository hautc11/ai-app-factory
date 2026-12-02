---
name: app-discover
description: P1 step 1 Reference discovery — explore the reference app over ADB in bounded, resumable batches (01-discovery/exploration-state.yaml), capture raw observations and curate redacted EV evidence items. Manual only; /app-next repeats it until the frontier is empty or the human accepts coverage.
argument-hint: "[area or flow to explore] [--batch N screens]"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(.factory/bin/devicectl:*), Bash(shasum:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-discover — P1 Reference discovery, step 1 (capture)

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root).

## Purpose
Observe the reference app dynamically and turn observations into curated, redacted, hashed evidence
(`EV-###`), **one bounded batch per run** (default 5 screens; `--batch N`). Progress is checkpointed in the
committed, PII-free `01-discovery/exploration-state.yaml` after every observed screen, so a run can stop at any
time and the next run resumes at `last_position`. `F next` keeps returning `/app-discover` while any frontier
action is `untried` or any screen `pending`, until the frontier is empty or the human accepts the remaining
coverage (`DEC`, `coverage_accepted`). Modelling screens and writing the report is step 2 (`/app-analyze`).

## Required inputs
- `00-intake/product-brief.md` (package, version, device serial, test data), `00-intake/authorization.md`
  (mandatory P1 inputs, approved at G0).
- Reading: `.factory/tools/adb/README.md`, `.factory/foundation/standards/evidence-standard.md`,
  `.claude/rules/reference-access.md`, `safety.md`, `evidence.md`.

## Prerequisites
`F preflight <p> --skill app-discover` passes: P0 `approved` (G0 approved, fingerprints fresh); P1
`not_started` / `in_progress` / `rejected` / `stale`; no other phase active.

## Allowed tools
`.factory/bin/devicectl` observation and navigation commands (`devices`, `device-info`, `app-info`,
`launch`, `stop`, `restart`, `screenshot`, `ui-dump`, `find`, `tap`, `swipe`, `text`, `back`, `home`,
`wait-stable`, `observe`) on the brief's serial and package only, always with
`--target <p>/reference-app/raw/target.json`. `clear-data`, `uninstall`, `pull-apk` only after the human
approves that exact action in chat (passed via `--confirm`). Screen recording / logcat only when
authorized `yes`. Not allowed: `--allow-any-foreground`, root/`run-as`, static analysis, Figma, raw adb
outside devicectl.

## Steps
1. Protocol A. Write `<p>/reference-app/raw/target.json` = `{"serial": …, "package": …}` from the brief
   (git-ignored).
2. `devicectl app-info` → versionName/Code must equal the brief; mismatch → stop and ask.
3. Load the checkpoint `01-discovery/exploration-state.yaml`. First run: add one `areas` entry per area of
   the brief's scope (`coverage: not_started`). Later runs: resume at `last_position`; pick the batch from
   `frontier` entries with `status: untried` and `pending` screens (current area first). Log the batch in
   `sessions` (`date`, `batch: B<n>`). One raw session per run: `--session <p>/reference-app/raw/s<NN>`.
4. Explore (at most the batch size of new screens): `launch --wait-stable`, then for every screen and state
   `observe --label <screen-state>`; navigate with selector-based `tap`/`swipe`/`text` using only synthetic
   test data from the brief. Cover empty, filled, error and loading states where reachable. Repeat key
   observations for `reproduced ≥ 2`.
5. **After every observed screen, save the checkpoint** (before moving on): the screen as `visited` (stable
   kebab `key`, `area`), every action seen on it as a `frontier` entry (`untried`), the action just taken as
   `tried`, targets seen but not yet observed as `pending` screens, the `edges` (`from`, `to`, `action`) and
   `last_position`. Content stays **PII-free**: keys and action descriptions only — no captured text,
   account data, names or numbers.
6. Do not bypass anything: secure screens, real-account logins, payments, external links → mark the frontier
   entry `skipped` with a `note`, and raise a `Q-###`.
7. Curate: choose observations, redact personal data, copy to `01-discovery/evidence/EV-###_<desc>.<ext>`
   (unredacted originals stay in `reference-app/raw/` or `private-evidence/`, both git-ignored).
8. Append `EV-###` items to `01-discovery/evidence.yaml` with full provenance (`type`, `file`, `sha256` from
   `F hash <p>`, `captured_at` UTC, `captured_by`, `device`, `app_version`, `tool`, `command`,
   `redacted`, `private_original`, `reproduced`). Evidence is append-only. Link them in the checkpoint
   (`screens[].evidence`); update `areas[].coverage`.
9. Coverage acceptance: only when the **human** says in chat that the remaining frontier need not be
   explored, write `DEC-###` (category `scope`, `decided_by` = their name, their words) and set
   `coverage_accepted: DEC-###`. Never set it on your own judgement.
10. `F postflight <p> --skill app-discover`; P1 stays `in_progress`; `next_actions`: the next batch
   (`/app-discover`) while `F next` says so, else `/app-analyze`; `F check`; commit
   `<slug>: P1 discovery batch B<n>`. Stop after one batch.

## Outputs
| Path | Contract |
|---|---|
| `01-discovery/evidence.yaml` | ≥1 `EV`, schema-valid, provenance complete, `sha256` matches file |
| `01-discovery/evidence/` | curated, redacted files named `EV-###_<desc>.<ext>` |
| `01-discovery/exploration-state.yaml` | checkpoint (schema `exploration-state`): screens, frontier, edges, coverage, sessions, last position; PII-free; saved after every screen |
| `reference-app/raw/…` | raw sessions, **git-ignored**, never committed |

## Evidence and traceability
Every committed observation is an `EV` with reproducible `command`; static types are never produced here.
IDs are never reused; corrections add a new `EV`. Unreached areas become `Q-###` with `affects`.

## Self-review checklist
- [ ] Only the brief's device and package were used (target lock in every command).
- [ ] No personal data in committed files; `redacted: true` on each item.
- [ ] Every file hashed and referenced by exactly one `EV`.
- [ ] Raw captures, APKs and decompiled material are not staged (`git status`).
- [ ] Checkpoint saved after every observed screen; it contains no personal data; `coverage_accepted` set
      only from a human DEC.
- [ ] `F postflight --skill app-discover` passes.

## Independent review
Reviewer: `discovery-reviewer` (`.claude/agents/discovery-reviewer.md`), scope: evidence capture: provenance, redaction, device/package scope, authorization compliance. Run per
`.claude/skills/_shared/review-procedure.md` after postflight passes and before stopping; the record
`reviews/app-discover-NN.md` must not be `fail`.

## Quality gate
None directly (P1 is non-gated). The evidence is reviewed at G1 (`G1-01`, `G1-06`) after `/app-spec`.

## Failure handling
Protocol D, plus: devicectl exit 3 (device unavailable) / 4 (target mismatch) / 5 (authorization) → stop and
report; secure screen → record, do not circumvent; app crashes → capture as evidence (no personal data),
continue elsewhere or stop.

## Stop conditions
Stop when the batch is captured, curated and checkpointed, the human asks to stop (save the checkpoint
first), or any failure occurs. Never write `screens.yaml` or the discovery report (that is `/app-analyze`),
never start P2.
