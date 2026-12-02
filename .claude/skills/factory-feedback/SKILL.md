---
name: factory-feedback
description: Record a factory problem or improvement found while working on a product (workflow gap, unclear rule, skill defect, tool bug) as feedback/FB-###.md in the factory, with the product's factory version as context. Manual only.
argument-hint: "<summary> [--product <path>] [--category bug|gap|improvement|question]"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash(.venv/bin/python tools/factory/factoryctl.py feedback:*), Bash(git status:*), Bash(git log:*), Bash(git add feedback/:*), Bash(git commit:*)
---
# /factory-feedback — feed product experience back into the factory

`C` = `.venv/bin/python tools/factory/factoryctl.py`.

## Purpose
Products never patch factory-managed files locally; problems found there come back to the factory as
structured, versioned feedback items that a maintainer triages into factory changes.

## Required inputs
Summary (argument), details from the human or from the product session's report, optional product path.

## Prerequisites
None.

## Allowed tools
Read (factory and the named product, read-only), `C feedback`, git add/commit of `feedback/` only.

## Steps
1. Restate the observation in neutral terms: what happened, where (file / skill / rule / gate item), the
   expected behavior, and the product's factory version (from `--product`). No product secrets, no
   reference-app content beyond what is needed (never copy evidence images or reference strings).
2. Check `feedback/` for an open item on the same topic; if one exists, say so and ask whether to add
   to it instead of creating a duplicate.
3. `C feedback --title "<summary>" --body "<details>" --category <c> [--product <path>]`.
4. Commit `factory: feedback FB-### <summary>` with the attribution trailer. Never push.
5. Report the file and, if the fix is obvious, which factory files it would touch — do not change them here.

## Outputs
`feedback/FB-###.md` (frontmatter: id, title, category, status open, raised_at, factory/product versions).

## Evidence and traceability
The item cites files, skills and gate IDs; triage later links it to the factory commit that resolves it.

## Self-review checklist
- [ ] No secrets, personal data or reference-app material in the item.
- [ ] Not a duplicate of an open item.

## Quality gate
None.

## Failure handling
`C feedback` fails → report stderr; nothing committed.

## Stop conditions
After the commit. Never edit foundation, template or tool files in this skill.
