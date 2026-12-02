# AI App Factory

A reusable, agent-driven repository for building **independent Android offline applications** from
**reference applications** installed on Android emulators or physical devices.

Each product reproduces the reference app's *intended functionality, business logic and UX* with its
own **visual identity** and **original implementation**, runs **fully offline**, and needs **no
dedicated backend**.

> **Status:** foundation only — no product and no automation framework implemented yet.

## How it works
- **Claude Code is the primary agent.** Always-on instructions: [`CLAUDE.md`](CLAUDE.md);
  modular rules: [`.claude/rules/`](.claude/rules); how they apply:
  [`rule-application.md`](foundation/standards/rule-application.md).
- **Phase-based** with **human-approved gates**; every output is a **version-controlled artifact**.
- Reference apps are observed **through ADB**; static APK analysis only **when authorized**.
- Design in **Figma Free** via the **Figma Desktop Bridge** (`figma-console` MCP + Desktop Bridge plugin), not the official Figma MCP; tokens are versioned in the repo.

## Phases
| Phase | Name | Gate |
|---|---|---|
| P0 | Intake & authorization | G0 |
| P1 | Reference discovery (ADB) | — |
| P2 | Functional specification | G1 |
| P3 | Product design (Figma) | G2 |
| P4 | Architecture, plan & test cases | G3 |
| P5 | Implementation (tests first) | — |
| P6 | Verification | G4 |
| P7 | Release preparation | G5 |

Normative contracts: [`workflow.yaml`](foundation/workflows/workflow.yaml) · guide:
[`phases.md`](foundation/workflows/phases.md) · states, approvals, invalidation:
[`lifecycle.md`](foundation/workflows/lifecycle.md).

## Structure
```
ai-app-factory/
├── CLAUDE.md                  Always-on agent instructions (13 principles)
├── README.md
├── .gitignore
│
├── .claude/                   ── Claude Code configuration
│   ├── rules/                 One file per principle (evidence, spec-driven, testing, …)
│   ├── skills/                Manually invoked phase skills /app-init … /app-release, /app-review, /app-status
│   └── agents/                Sub-agent definitions (planned)
│
├── foundation/                ── Reusable method, shared by all products
│   ├── workflows/             workflow.yaml (master workflow), phase guide, lifecycle
│   ├── standards/             Artifacts, IDs, evidence, traceability, independence, rule map
│   ├── schemas/               JSON Schemas for machine-readable artifacts
│   ├── templates/             product-workspace/ — full product template
│   ├── quality-gates/         gates.yaml — G0–G5 checklists
│   ├── design-system/         Master Design System: tokens, themes, components, a11y, Compose mapping
│   └── android-starter/       Starter project spec (not built yet)
│
├── tools/                     ── Helpers used by the agent
│   ├── adb/                   Observe reference apps on devices
│   ├── design-tokens/         dstokens.py — resolve/check tokens, Compose + Figma exports
│   ├── apk-analysis/          Static analysis — authorized only
│   ├── figma/                 Figma Desktop Bridge usage
│   └── validation/            factory.py — structure, IDs, references, approvals
│
└── products/                  ── One folder per product
    └── <slug>/                status.yaml, phase folders 00–07, gates/, changes/, app/
```
Product workspace template: [`foundation/templates/product-workspace/`](foundation/templates/product-workspace).

## Prerequisites
| Tool | Purpose |
|---|---|
| Claude Code | Primary agent |
| Android SDK (platform-tools, build-tools, cmdline-tools, emulator) | ADB access, builds |
| JDK 17+ | Gradle / Android builds |
| Emulator (AVD) or physical test device with USB debugging | Hosts the reference app |
| Figma desktop (Free) + Figma Desktop Bridge plugin + `figma-console` MCP | Design (official Figma MCP not used) |
| Python 3.9+ with `.venv` (`tools/validation/requirements.txt`) | Artifact validation |
| apktool / jadx (optional) | Authorized static analysis only |
| git + SSH access to the remote | Artifact versioning |

## Getting started
1. Open this folder in Claude Code.
2. Ask: *"Start a new product from reference app `<package>` on device `<serial>`."*
3. Claude copies the workspace template to `products/<slug>/`, runs P0 and prepares Gate G0 for your approval.

Validate anytime:
```bash
.venv/bin/python tools/validation/factory.py check products/<slug>
```
