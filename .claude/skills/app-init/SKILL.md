---
name: app-init
description: P0 Intake & authorization — create products/<slug> from the workspace template, record the reference app, test device, scope and per-activity authorization, and prepare gate G0. Manual only; stops at G0.
argument-hint: <slug> --name "<New Product Name>"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.venv/bin/python tools/validation/factory.py:*), Bash(tools/adb/devicectl devices:*), Bash(tools/adb/devicectl device-info:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*)
---
# /app-init — P0 Intake & authorization

Protocol: `.claude/skills/_shared/phase-protocol.md` (A start · C finish · D failure · E stop).
`F` = `.venv/bin/python tools/validation/factory.py`, `<p>` = `products/<slug>`.

## Purpose
Start a product: create the workspace, write the product brief and the authorization record from the
human's statements, and prepare G0. No interaction with the reference app happens in P0.

## Required inputs
- From the human in chat (`workflow.yaml` P0 `inputs: []`, external): reference package name and
  version; dedicated test device serial/AVD; new product name; in/out of scope; test accounts or
  synthetic data; gate approver; an explicit yes/no for every row of `00-intake/authorization.md`.
- Templates: `foundation/templates/product-workspace/` (copied by `F init`).
- Reading: `.claude/rules/reference-access.md`, `safety.md`, `independence.md`, `foundation/workflows/phases.md` (P0 row).

## Prerequisites
- `F preflight <p> --skill app-init` passes: the workspace does not exist yet, or P0 is
  `in_progress` / `rejected` / `stale`.
- P0 is the first phase (`depends_on: []`); no other phase may be active.

## Allowed tools
Read/Write/Edit/Glob/Grep; `F init|preflight|postflight|check|fingerprint|gatecheck|status`;
`tools/adb/devicectl devices` and `device-info` (device only, no reference-app interaction); git
add/commit (no push). Not allowed: launching or observing the reference app, `app-info` without the
human's explicit P0 authorization (see Steps 3), any static analysis, Figma.

## Steps
1. Collect the required facts. Ask for everything missing in one message; never guess a version, device,
   scope or authorization. Choose the slug from the **new** product name (lowercase kebab-case), never
   the reference brand.
2. Protocol A (preflight). If the workspace is absent: `F init <slug> --name "<New Product Name>"`
   (copies the template, fills placeholders, sets P0 `in_progress`; refuses to overwrite).
3. Device: `tools/adb/devicectl devices` → the named serial must be listed with state `device`.
   Never boot, wipe or pick another device. The reference version comes from the human; reading it with
   `devicectl app-info` is package metadata and needs the human's explicit yes in chat for P0 (record a
   `DEC`, category process), because `reference-access.md` allows ADB metadata only after G0.
4. Fill `00-intake/product-brief.md`: every `Value` cell, goal (own words), scope, constraints
   (offline-first, minSdk/targetSdk, locales), approver.
5. Fill `00-intake/authorization.md`: each row `yes` or `no` exactly as the human stated; purpose, legal
   basis, restrictions, authorized by, date. Reuse of reference code/branding/assets is `no` unless the
   rights holder's written authorization is cited.
6. Record human decisions as `DEC-###` and unknowns as `Q-###`.
7. Protocol C (self-review, `F check`, `F postflight <p> --skill app-init`), then gate G0 via
   `.claude/skills/app-review/gate-procedure.md` §Prepare.

## Outputs
| Path | Contract |
|---|---|
| `00-intake/product-brief.md` | template frontmatter (`phase: P0`), all `Value` cells filled, self-review table filled |
| `00-intake/authorization.md` | every activity `yes`/`no`, signer and date |
| `status.yaml`, `decisions.yaml`, `questions.yaml`, `gates/`, `changes/` | living artifacts created by `F init` |
| `gates/G0.md` | gate record, `status: pending` |

## Evidence and traceability
No `EV` items in P0 (evidence starts in P1). Every human statement that fixes scope, device or
authorization is a `DEC` (`source: chat`, `decided_by` = their name). Commits: `<slug>: P0 …`,
`<slug>: G0 prepared`.

## Self-review checklist
- [ ] P0 exit criteria (`phases.md`): device listed by `adb devices`; version captured; each static activity yes/no.
- [ ] Slug and product name are new and unrelated to the reference brand.
- [ ] No credentials, real personal data or secrets in any file.
- [ ] Every authorization comes from the human verbatim; nothing inferred.
- [ ] `F postflight --skill app-init` and `F check` report 0 errors.

## Quality gate
G0 — `GX-01…05`, `G0-01…04` (`foundation/quality-gates/gates.yaml`). Prepared by this skill with
`status: pending`; only the human decides (`/app-review record G0`).

## Failure handling
Protocol D, plus: device absent or not `device` → stop and ask (never boot one); human cannot answer an
authorization row → it stays unfilled, postflight fails, stop and ask; workspace exists with P0 approved →
stop (changes need a `CR`).

## Stop conditions
Stop after `gates/G0.md` is prepared and committed, or on any failure. Never start P1 (`/app-discover`),
never touch the reference app.
