# AI App Factory

A reusable, agent-driven repository for building **independent Android offline applications** from
**reference applications** installed on Android emulators or physical devices.

Each product reproduces the reference app's *intended functionality, business logic and UX* but has its
own **visual identity** and **original implementation**, runs **fully offline**, and needs **no
dedicated backend**.

> Status: **foundation only.** No product and no automation framework has been implemented yet.

## Principles
- **Claude Code is the primary agent** (`CLAUDE.md`, `.claude/`).
- **Phase-based workflow** with **human-approved quality gates** (`foundation/workflows`, `foundation/quality-gates`).
- **Reference apps observed through ADB**; static APK analysis **only when authorized**.
- **Independent design & code** — behavior parity, never asset/code copying.
- **Design in Figma Free** via **Figma Bridge MCP**; tokens versioned in the repo.
- **All phase outputs are version-controlled artifacts** under `products/<product>/`.

## Phases (summary)
| Phase | Name | Gate |
|---|---|---|
| P0 | Intake & authorization | G0 |
| P1 | Reference discovery (ADB) | — |
| P2 | Functional specification | G1 |
| P3 | Product design (Figma) | G2 |
| P4 | Architecture & technical plan | G3 |
| P5 | Implementation | — |
| P6 | Verification (parity + independence) | G4 |
| P7 | Release preparation | G5 |

Details: [`foundation/workflows/phases.md`](foundation/workflows/phases.md).

## Structure
```
.claude/            rules, skills, agents for Claude Code
foundation/
  workflows/        phase definitions
  standards/        engineering, artifact, independence standards
  templates/        phase artifact templates
  quality-gates/    gate definitions & checklists
  design-system/    token schema, Figma conventions
  android-starter/  starter project spec (not yet built)
tools/
  adb/              reference-app observation helpers
  apk-analysis/     authorized-only static analysis helpers
  figma/            Figma Bridge MCP usage & conventions
  validation/       artifact & gate validation helpers
products/           one folder per product
```

## Prerequisites
| Tool | Purpose |
|---|---|
| Claude Code | Primary agent |
| Android SDK (platform-tools, build-tools, cmdline-tools, emulator) | ADB access, builds |
| JDK 17+ | Gradle / Android builds |
| An emulator (AVD) or physical device with USB debugging | Hosts the reference app |
| Figma desktop app (Free plan) + Figma Bridge MCP (`figma-console`) | Design |
| apktool / jadx (optional) | Authorized static analysis only |
| git + access to the remote | Artifact versioning |

## Getting started
1. Open this folder in Claude Code.
2. Ask: *"Start a new product from reference app `<package>` on device `<serial>`."*
3. Claude creates `products/<slug>/`, runs Phase 0 and prepares Gate G0 for your approval.
