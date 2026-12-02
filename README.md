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
- Design in **Figma Free** via **Figma Bridge MCP**; tokens are versioned in the repo.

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

Inputs, outputs and exit criteria: [`foundation/workflows/phases.md`](foundation/workflows/phases.md).

## Structure
```
ai-app-factory/
├── CLAUDE.md                  Always-on agent instructions (13 principles)
├── README.md
├── .gitignore
│
├── .claude/                   ── Claude Code configuration
│   ├── rules/                 One file per principle (evidence, spec-driven, testing, …)
│   ├── skills/                Reusable phase skills (planned)
│   └── agents/                Sub-agent definitions (planned)
│
├── foundation/                ── Reusable method, shared by all products
│   ├── workflows/             Phase inputs, outputs, exit criteria
│   ├── standards/             Engineering, artifacts, independence, rule map
│   ├── templates/             Templates for every product artifact
│   ├── quality-gates/         Gate G0–G5 definitions
│   ├── design-system/         Token schema, Figma conventions
│   └── android-starter/       Starter project spec (not built yet)
│
├── tools/                     ── Helpers used by the agent
│   ├── adb/                   Observe reference apps on devices
│   ├── apk-analysis/          Static analysis — authorized only
│   ├── figma/                 Figma Bridge MCP usage
│   └── validation/            Artifact & gate checks (planned)
│
└── products/                  ── One folder per product
    └── <slug>/                STATUS, phase folders 00–07, gates/, changes/, app/
```
Full product layout: [`foundation/templates/product-layout.md`](foundation/templates/product-layout.md).

## Prerequisites
| Tool | Purpose |
|---|---|
| Claude Code | Primary agent |
| Android SDK (platform-tools, build-tools, cmdline-tools, emulator) | ADB access, builds |
| JDK 17+ | Gradle / Android builds |
| Emulator (AVD) or physical test device with USB debugging | Hosts the reference app |
| Figma desktop (Free) + Figma Bridge MCP (`figma-console`) | Design |
| apktool / jadx (optional) | Authorized static analysis only |
| git + SSH access to the remote | Artifact versioning |

## Getting started
1. Open this folder in Claude Code.
2. Ask: *"Start a new product from reference app `<package>` on device `<serial>`."*
3. Claude scaffolds `products/<slug>/`, runs P0 and prepares Gate G0 for your approval.
