---
name: factory-new
description: Create a new independent product repository from this factory — collects only missing product info, detects attached Android devices and the reference app's metadata where possible, runs the deterministic bootstrap (tools/factory/factoryctl.py new), validates the result and reports the next action. Manual only.
argument-hint: <product-name> [--dest <folder>] [--package <reference package>] [--device <serial>] [--approver <name>]
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash(.venv/bin/python tools/factory/factoryctl.py new:*), Bash(.venv/bin/python tools/factory/factoryctl.py doctor:*), Bash(.venv/bin/python tools/adb/devicectl devices:*), Bash(.venv/bin/python tools/adb/devicectl device-info:*), Bash(.venv/bin/python tools/adb/devicectl app-info:*), Bash(adb devices:*), Bash(git status:*), Bash(git log:*), Bash(git config --local --get:*)
---
# /factory-new — create a product repository

`C` = `.venv/bin/python tools/factory/factoryctl.py`, `D` = `.venv/bin/python tools/adb/devicectl`.
Architecture: `docs/architecture.md`. Rules: `product-template/.claude/rules/reference-access.md` (§Before G0),
`safety.md`.

## Purpose
One command from "I want a product" to an initialized, validated, independent product repository whose
next step is `/app-next`. All file work is done by the deterministic bootstrap script.

## Required inputs
| Input | Source | Required |
|---|---|---|
| New product name | argument | yes — the NEW identity, never the reference brand |
| Destination folder | `--dest`, else `<parent of this factory>/<slug>` | yes (confirm) |
| Reference package | `--package` or ask | optional now (P0 asks again) |
| Device serial | `--device`, or the only attached device | optional now |
| Approver name | `--approver` or offered by the human | optional; registered once in `product.yaml` (`product.approver`) as the default name for `/app-approve` — each decision still needs the human's own statement in chat |
| Remote URL | only if the human offers one | optional; needs explicit approval |

## Prerequisites
- Factory HEAD contains what should be installed: `git status` clean in `factory.yaml` sources, otherwise
  warn that uncommitted factory changes will **not** be included.
- Factory `.venv` exists (`/factory-doctor` reports it).

## Allowed tools
Read-only inspection, `C new|doctor`, `D devices|device-info|app-info` (named package only), git read-only.
Never: boot/wipe/install on a device, launch the reference app, list other packages, push, add a remote
without approval, write into the factory tree.

## Steps
1. Parse arguments. Derive the slug (lowercase kebab-case of the new name). If the name looks like the
   reference brand or package, say so and ask for a distinct name.
2. Devices: `D devices`. Exactly one device in state `device` → propose it; several → ask which; none →
   continue without (P0 will ask). Never boot an emulator.
3. Reference metadata (only when a package was named and a device chosen): `D app-info --serial <s>
   --package <pkg>` → versionName/versionCode, device model via `D device-info`. Package not installed →
   report it and continue without a version.
4. Ask **once**, in one message, for everything still missing (name confirmation, destination). Do not ask
   for information P0 collects (scope, authorization). The approver name is registered only if the human
   states it (never taken from the git identity or the agent).
5. Dry run: `C new <dest> --name "<Name>" --slug <slug> [--reference-package …] [--reference-version …]
   [--device …] [--device-model …] [--approver-name "<their name>"] --dry-run`. Show the plan (destination, factory version/commit, file counts).
6. Create: same command without `--dry-run`, plus `--trailer "Co-Authored-By: …"` from the session's
   attribution reminder. Remote: only if the human explicitly approved a URL in chat → `--remote <url>
   --approve-remote`. The script refuses non-empty or nested destinations and never pushes.
7. Report: path, slug, factory version/commit, git head, validation lines (check-foundation, check,
   doctor, next), and the next action:
   `cd <dest>` → open Claude Code there → `/app-next` (P0 `/app-init`).

## Outputs
A new git repository at `<dest>` (own history, one bootstrap commit, local only) with `.factory/manifest.yaml`
(factory version, commit, managed file hashes) and `.factory/product.yaml` (intake hints, registered approver).
Nothing in the factory. `new` refuses a factory commit whose Master Design System files are not approved
(`C ds-status`).

## Evidence and traceability
Device and package metadata go only into `.factory/product.yaml` `intake` as hints; P0 confirms them in
the product brief. The bootstrap commit names the factory version and commit.

## Self-review checklist
- [ ] Destination outside the factory and outside any other git repository; not overwritten.
- [ ] Only the named package was queried; no reference-app interaction beyond metadata.
- [ ] Validation lines all exit 0; otherwise reported verbatim.
- [ ] No remote unless approved in chat; nothing pushed.

## Quality gate
None (factory command). The product's first gate is G0, prepared by `/app-init` inside the product.

## Failure handling
| Situation | Action |
|---|---|
| `C new` exits 2 (refusal) | report the message; change nothing; ask for another destination/name |
| Validation fails (exit 1) | report the failing lines; suggest `/factory-doctor <dest>`; do not delete the repo without explicit approval |
| adb missing / device offline | continue without device data; P0 will ask |
| No repo-local git identity in the factory | ask the human for name/email to pass as `--git-user-name/--git-user-email`, never set a global identity |

## Stop conditions
After the report, or on refusal. Never start `/app-init` or any product work from the factory session.
