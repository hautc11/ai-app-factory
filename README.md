# AI App Factory

A reusable, agent-driven repository for building **independent Android offline applications** from
**reference applications** installed on Android emulators or physical devices.

Each product reproduces the reference app's *intended functionality, business logic and UX* with its
own **visual identity** and **original implementation**, runs **fully offline**, and needs **no
dedicated backend**.

> **Status:** factory 0.3.0 — products are separate repositories. Start with [`QUICK_START.md`](QUICK_START.md);
> a full example project, command by command: [`docs/walkthrough.md`](docs/walkthrough.md).

## How it works
- **Factory vs product repositories.** This repository holds the method. Every product is its own git
  repository created by `/factory-new` and kept current by `/factory-update`
  ([`docs/architecture.md`](docs/architecture.md)).
- **Claude Code is the primary agent.** Factory commands: `/factory-new`, `/factory-update`,
  `/factory-doctor`, `/factory-feedback`, `/factory-design-system`. In a product: `/app-next`, `/app-status`, `/app-review`,
  `/app-approve`, `/app-change` and the phase skills ([`docs/command-reference.md`](docs/command-reference.md)).
- **Phase-based** with **human-approved gates** and **independent reviewer subagents**; every output is a
  version-controlled artifact.
- Reference apps are observed **through ADB**; static APK analysis only **when authorized**.
- Design in **Figma Free** via the **Figma Desktop Bridge** (`figma-console` MCP, user-level config)
  ([`docs/mcp-setup.md`](docs/mcp-setup.md)).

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
├── CLAUDE.md, README.md, QUICK_START.md
├── factory.yaml               Factory manifest: version, managed / seeded / protected product files
├── .claude/
│   ├── skills/                /factory-new, /factory-update, /factory-doctor, /factory-feedback, /factory-design-system
│   └── rules/                 factory-maintenance.md (product rules are imported from product-template)
├── product-template/          Product repo skeleton: CLAUDE.md, PRODUCT.md, .gitignore,
│   ├── .claude/               rules (13 principles), skills (/app-*), agents (8 reviewers), settings
│   └── .factory/              bin/ wrappers, product.yaml template
├── foundation/                Workflows, standards, schemas, quality gates, workspace templates,
│                              Master Design System v0.1, Android starter
├── tools/                     factory/ (bootstrap+sync), validation/, adb/, design-tokens/, figma/, apk-analysis/
├── docs/                      setup-guide, command-reference, walkthrough, architecture, mcp-setup
└── feedback/                  FB-### items from product work
```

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
See [`QUICK_START.md`](QUICK_START.md) (normal operation) and [`docs/setup-guide.md`](docs/setup-guide.md)
(one-time setup). Health check:
```bash
.venv/bin/python tools/factory/factoryctl.py doctor
```
