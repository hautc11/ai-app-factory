---
name: app-discover
description: P1 step 1 Reference discovery — observe the reference app over ADB on the approved device with .factory/bin/devicectl, capture raw observations, and curate redacted EV evidence items. Manual only; leaves P1 in progress for /app-analyze.
argument-hint: "[area or flow to explore]"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(.factory/bin/devicectl:*), Bash(shasum:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-discover — P1 Reference discovery, step 1 (capture)

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root).

## Purpose
Observe the reference app dynamically and turn observations into curated, redacted, hashed evidence
(`EV-###`). Modelling screens and writing the discovery report is step 2 (`/app-analyze`).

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
3. Plan the exploration from the brief's scope (areas, flows); one session per sitting:
   `--session <p>/reference-app/raw/s<NN>`.
4. Explore: `launch --wait-stable`, then for every screen and state `observe --label <screen-state>`; navigate
   with selector-based `tap`/`swipe`/`text` using only synthetic test data from the brief. Cover empty,
   filled, error and loading states where reachable. Repeat key observations for `reproduced ≥ 2`.
5. Do not bypass anything: secure screens, real-account logins, payments, external links → note them and
   raise a `Q-###`.
6. Curate: choose observations, redact personal data, copy to `01-discovery/evidence/EV-###_<desc>.<ext>`
   (unredacted originals stay in `reference-app/raw/` or `private-evidence/`, both git-ignored).
7. Append `EV-###` items to `01-discovery/evidence.yaml` with full provenance (`type`, `file`, `sha256` from
   `F hash <p>`, `captured_at` UTC, `captured_by`, `device`, `app_version`, `tool`, `command`,
   `redacted`, `private_original`, `reproduced`). Evidence is append-only.
8. `F postflight <p> --skill app-discover`; P1 stays `in_progress`; `next_actions: [/app-analyze]`;
   `F check`; commit `<slug>: P1 evidence capture`.

## Outputs
| Path | Contract |
|---|---|
| `01-discovery/evidence.yaml` | ≥1 `EV`, schema-valid, provenance complete, `sha256` matches file |
| `01-discovery/evidence/` | curated, redacted files named `EV-###_<desc>.<ext>` |
| `reference-app/raw/…` | raw sessions, **git-ignored**, never committed |

## Evidence and traceability
Every committed observation is an `EV` with reproducible `command`; static types are never produced here.
IDs are never reused; corrections add a new `EV`. Unreached areas become `Q-###` with `affects`.

## Self-review checklist
- [ ] Only the brief's device and package were used (target lock in every command).
- [ ] No personal data in committed files; `redacted: true` on each item.
- [ ] Every file hashed and referenced by exactly one `EV`.
- [ ] Raw captures, APKs and decompiled material are not staged (`git status`).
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
Stop when the planned areas are captured and curated, the human asks to stop, or any failure occurs.
Never write `screens.yaml` or the discovery report (that is `/app-analyze`), never start P2.
