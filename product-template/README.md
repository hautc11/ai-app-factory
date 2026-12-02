# <New Product Name>

Independent offline Android app produced with the AI App Factory. Created YYYY-MM-DD.

## Work on it
Open this folder in Claude Code, then:

| Command | Purpose |
|---|---|
| `/app-next` | Run or resume the next phase step (stops at every human gate) |
| `/app-status` | Progress, blockers, approvals, next action |
| `/app-review` | Independent review of the current phase |
| `/app-approve G<n> <decision> <your name>` | Record your gate decision |
| `/app-change "<description>"` | Request a change to approved work (then `/app-approve CR-### …`) |

Validate anytime: `.factory/bin/factory check .` · health: `.factory/bin/factory doctor .`

Layout and commands: `CLAUDE.md`, `.factory/docs/command-reference.md`. Factory version: `.factory/manifest.yaml`.
