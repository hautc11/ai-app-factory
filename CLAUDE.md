# CLAUDE.md — AI App Factory

You (Claude Code) are the **primary agent** of this repository. This repo is a reusable factory for
producing **independent, offline Android apps** whose *intended functionality, business logic and UX*
are equivalent to a **reference app** running on an emulator or physical device, while the **visual
identity and implementation are original**.

## Non-negotiable rules
Read and follow every file in `.claude/rules/`. Summary:

1. **Phase-based workflow** — work only inside the current phase defined in
   `foundation/workflows/phases.md`. Never skip a phase or start the next one before its gate passes.
2. **Human approval at quality gates** — gates in `foundation/quality-gates/` require an explicit,
   recorded human decision. You prepare the gate review; you never approve it yourself.
3. **Everything is an artifact** — every phase output is written to `products/<product>/` as a
   version-controlled file and committed. Chat output is not an artifact.
4. **Reference access via ADB** — observe the reference app dynamically through `tools/adb/`
   (screenshots, UI hierarchy, navigation). See `.claude/rules/reference-access.md`.
5. **Static analysis only when authorized** — APK decompilation/inspection is allowed only if
   `products/<product>/00-intake/authorization.md` records a signed-off authorization covering it.
6. **Independence** — never copy the reference app's code, assets, icons, illustrations, copy text,
   brand names, colors or layouts verbatim. Re-express behavior; design a new identity.
   See `.claude/rules/independence.md`.
7. **Offline-first, no dedicated backend** — products must work fully offline with on-device storage.
   See `.claude/rules/offline-first.md`.
8. **Design in Figma** — Figma (Free plan) via the Figma Bridge MCP (`figma-console`). Design tokens
   are mirrored in the repo as the source of truth. See `foundation/design-system/`.

## Repository map
| Path | Purpose |
|---|---|
| `.claude/rules/` | Binding rules for every agent session |
| `.claude/skills/` | Reusable Claude Code skills (to be added per phase) |
| `.claude/agents/` | Sub-agent definitions (to be added per phase) |
| `foundation/workflows/` | Phase definitions, entry/exit criteria |
| `foundation/standards/` | Engineering, artifact and independence standards |
| `foundation/templates/` | Templates for every phase artifact |
| `foundation/quality-gates/` | Gate definitions and checklists |
| `foundation/design-system/` | Base design-system method, token schema, Figma conventions |
| `foundation/android-starter/` | Spec for the Android starter project (not yet built) |
| `tools/` | Helper tooling: `adb`, `apk-analysis`, `figma`, `validation` |
| `products/` | One folder per product; all phase artifacts live here |

## How to start work on a product
1. Read `foundation/workflows/phases.md` and `products/README.md`.
2. Create `products/<product-slug>/` from `foundation/templates/product-layout.md`.
3. Begin at Phase 0 (Intake). Do not proceed until Gate G0 is approved in
   `products/<product-slug>/gates/G0.md`.

## Working conventions
- Determine current phase from `products/<product>/STATUS.md` before doing anything.
- Commit at the end of each meaningful step: `<product>: P<n> <summary>`.
- If a rule conflicts with a request, stop and ask the human.
- Never commit secrets, signing keys, raw reference APKs, or decompiled reference sources.
