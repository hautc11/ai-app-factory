---
name: factory-doctor
description: Read-only health check of the factory (manifest, git, foundation, tests, adb, user-level Figma MCP) and optionally of one product repository (version drift, local modifications, validator). Manual only.
argument-hint: "[product-path] [--tests]"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash(.venv/bin/python tools/factory/factoryctl.py doctor:*), Bash(.venv/bin/python tools/factory/factoryctl.py plan:*), Bash(.venv/bin/python tools/validation/factory.py check-foundation:*), Bash(.venv/bin/python tools/validation/factory.py selftest:*), Bash(.venv/bin/python -m unittest:*), Bash(git status:*), Bash(git log:*)
---
# /factory-doctor — is the factory (and a product) healthy?

`C` = `.venv/bin/python tools/factory/factoryctl.py`, `F` = `.venv/bin/python tools/validation/factory.py`.

## Purpose
Answer "can I create/update products right now, and what is wrong?" without changing anything.

## Required inputs
`factory.yaml`, git state, optionally a product path.

## Prerequisites
None. Missing `.venv` → report the setup commands from `docs/setup-guide.md`.

## Allowed tools
Read-only commands listed in the frontmatter. No writes, no device actions beyond `adb devices`, no MCP calls.

## Steps
1. `C doctor [<product>]` — python deps, factory git state, `factory.yaml` consistency, check-foundation,
   adb and attached devices, user-level `figma-console` MCP server (names only; values never read out),
   and for a product: installed version vs factory, pending managed changes, local modifications, product
   doctor and check, `.mcp.json` credential scan.
2. With `--tests`: `F selftest` and `.venv/bin/python -m unittest discover -s tools/<dir>/tests` for each
   `tools/*/tests`.
3. Report errors first, then warnings, each with the fix (command or document). Report MCP/adb status as
   "configured/detected", never as "verified working" — only a real call verifies them.

## Outputs
None (chat report).

## Evidence and traceability
Quote command outputs; cite file paths.

## Self-review checklist
- [ ] Nothing modified (`git status` unchanged).
- [ ] No secret values printed.

## Quality gate
None.

## Failure handling
A command fails to start → report its stderr and the setup step that fixes it.

## Stop conditions
After the report. Never run `/factory-update` or fix findings.
