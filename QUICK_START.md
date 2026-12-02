# Quick start

Normal operation only. First-time setup: [`docs/setup-guide.md`](docs/setup-guide.md). All commands:
[`docs/command-reference.md`](docs/command-reference.md). Example project from start to G5:
[`docs/walkthrough.md`](docs/walkthrough.md).

## 1. Create a product (in this factory, in Claude Code)
```
/factory-new <product-name>
```
Answer the few questions it asks (destination, device, reference package). It creates a separate git
repository for the product, validates it and tells you where it is.

## 2. Open the product repository in Claude Code
```bash
cd <path-printed-by-factory-new>
```
```bash
claude
```

## 3. Work on the product
| Command | When |
|---|---|
| `/app-next` | Every time you want progress: it runs the next step and stops at each gate |
| `/app-status` | To see progress, blockers, approvals and what comes next |
| `/app-review` | To get an independent review of the current phase |
| `/app-approve` | When something waits for you (a gate, a change request or a design checkpoint): it shows what is pending and asks for your decision |
| `/app-change "<what should change>"` | To change something already approved; then `/app-approve` and `/app-next` applies it |

Repeat `/app-next` → (review the gate package in `gates/G<n>.md`, or the design screenshots) → `/app-approve`
until G5 is approved. Long phases continue in batches: discovery until you accept coverage, design one
checkpoint at a time, verification until no defect is open. Register your name once with
`/factory-new <name> --approver "<your name>"`; you still state each decision in your own words.
