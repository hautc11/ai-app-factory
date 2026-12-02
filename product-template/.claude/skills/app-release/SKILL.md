---
name: app-release
description: P7 Release preparation — produce a reproducible release build from a tagged commit, list all third-party licenses, write release notes and a store listing in the new identity, and prepare gate G5. Manual only; never publishes or pushes; stops at G5.
argument-hint: <versionName>
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(.factory/bin/factory:*), Bash(./gradlew:*), Bash(shasum:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*), Bash(git tag:*), Bash(git worktree:*)
---
# /app-release — P7 Release preparation

Protocol: `.claude/skills/_shared/phase-protocol.md`. `F` = `.factory/bin/factory`,
`<p>` = `.` (this product repository root).

## Purpose
Prepare a release candidate and its store material under the product's own identity. Prepares G5.
Publishing to a store is outside this skill.

## Required inputs
`06-verification/verification-report.md`, `06-verification/independence-review.md`,
`03-design/brand-brief.md`, `app/` (G4 approved). Reading: `.claude/rules/independence.md`, `safety.md`,
`artifacts-and-context.md`. For release-note IDs: `02-spec/spec.yaml`, `changes/` (read only).

## Prerequisites
`F preflight <p> --skill app-release` passes: P6 approved (G4); P7 startable. Signing material, if any,
is supplied by the human outside git (`keystore.properties`/env, git-ignored).

## Allowed tools
`./gradlew assembleRelease|bundleRelease|dependencies`; `shasum`; local `git tag` (proposed name shown to the
human first) and a temporary `git worktree` for the reproducibility rebuild; `F`; git commit. Never: push,
store upload, generating/printing/committing signing keys, editing `app/`.

## Steps
1. Protocol A. Confirm `versionName`/`versionCode` with the human.
2. Licenses: `./gradlew :app:dependencies --configuration releaseRuntimeClasspath`, plus fonts and other
   bundled assets → `07-release/licenses.md` (name, version, license, compatibility). Incompatible or unknown
   license → stop and ask.
3. Release build from a clean tree; tag `<slug>-v<versionName>` locally after the human agrees; rebuild in
   a temporary worktree of the tag and compare sha256 of the unsigned outputs (G5-01). Record commands and
   hashes in `release-notes.md`. Without signing material: build unsigned and say so.
4. `07-release/release-notes.md`: version, changes citing `F`/`CR` IDs, known issues from the verification report.
5. `07-release/store-listing.md`: name, descriptions, screenshots plan — new identity only, newly written
   copy, no reference names or claims (G5-03).
6. Protocol C with `F postflight <p> --skill app-release`; gate G5 via
   `.claude/skills/_shared/gate-procedure.md` §Prepare. Remove the temporary worktree.

## Outputs
| Path | Contract |
|---|---|
| `07-release/release-notes.md` | `phase: P7`; build commands, tag, hashes; self-review |
| `07-release/licenses.md` | every dependency and bundled asset with a compatible license |
| `07-release/store-listing.md` | new identity only |
| `gates/G5.md` | `status: pending` |
| build outputs | git-ignored (`*.apk`, `*.aab`), never committed |

## Evidence and traceability
Release notes cite `F`, `CR`, `RUN`; the tag names the commit the G5 record reviews.

## Self-review checklist
- [ ] P7 exit criteria: reproducible build; licenses; new-identity listing.
- [ ] No secrets in files, logs or the report.
- [ ] All licenses compatible with distribution (G5-02).
- [ ] `F postflight --skill app-release` and `F gatecheck --gate G5` pass.

## Independent review
Reviewer: `release-reviewer` (`.claude/agents/release-reviewer.md`), scope: release notes, licenses, store listing: reproducibility, license compatibility, new identity only. Run per
`.claude/skills/_shared/review-procedure.md` after postflight passes and before gate preparation; the record
`reviews/app-release-NN.md` must not be `fail`.

## Quality gate
G5 — `GX-01…05`, `G5-01…03`. Decided only by the human.

## Failure handling
Protocol D, plus: rebuild hashes differ → report the difference, do not prepare G5 as pass on G5-01;
signing material missing → unsigned build, note it; tag name exists → stop and ask (never move or delete tags).

## Stop conditions
Stop after G5 is prepared and committed, or on failure. Never push, publish or upload.
