---
name: app-status
description: Read-only product status — phase states, gate records, open questions and change requests, validator summary and the next skill to run for products/<slug> (or a list of products). Manual only; changes nothing.
argument-hint: "[slug]"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash(.venv/bin/python tools/validation/factory.py status:*), Bash(.venv/bin/python tools/validation/factory.py check:*), Bash(.venv/bin/python tools/validation/factory.py preflight:*), Bash(git log:*), Bash(git status:*)
---
# /app-status — where is the product?

`F` = `.venv/bin/python tools/validation/factory.py`, `<p>` = `products/<slug>`.

## Purpose
Answer "where are we and what is next?" from the repository alone (context independence), without
changing anything.

## Required inputs
`<p>/status.yaml`, `decisions.yaml`, `questions.yaml`, `gates/`, `changes/`, git history;
`.claude/skills/phase-skills.yaml` for the next-skill hint.

## Prerequisites
None. Without a slug, list `products/*/status.yaml`; a missing product is reported, not created.

## Allowed tools
Read/Glob/Grep, `F status|check|preflight`, `git log|status`. No Write/Edit, no commits, no device, no Figma.

## Steps
1. No slug: list product folders with `current_phase` and state of that phase; stop.
2. `F status <p>`: phase table, gate statuses, open `Q`, open `CR`, `next_actions`, next skill.
3. `F check <p>`: summarize errors and warnings by code; highlight `APPROVAL`, `STALE`, `LIFECYCLE`.
4. Optionally `F preflight <p> --skill <next skill>` to show whether it could start now.
5. `git log --oneline -10 -- <p>` for recent activity; uncommitted changes from `git status`.
6. Report concisely; name what the human must do (e.g. decide G<n>) separately from what the next skill does.

## Outputs
None (chat report only). Writes nothing.

## Evidence and traceability
Cite file paths, IDs (`Q`, `CR`, `DEC`) and gate IDs exactly as the validator prints them.

## Self-review checklist
- [ ] Every statement comes from a file or a command output in this run.
- [ ] Errors are reported in full, not summarized away.
- [ ] Nothing was modified (`git status` unchanged).

## Quality gate
None; read-only.

## Failure handling
Validator missing (`.venv`) → report the setup command from `tools/validation/README.md`; unreadable
`status.yaml` → report the parse error.

## Stop conditions
Stop after the report. Never run the suggested next skill, never fix findings.
