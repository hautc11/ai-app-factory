# Agents

Sub-agent definitions for Claude Code live here as `<agent-name>.md` with frontmatter
(`name`, `description`, `tools`, `model`). None are implemented yet.

Planned roles:
| Agent | Role |
|---|---|
| `reference-explorer` | Read-only ADB exploration of the reference app (P1) |
| `spec-writer` | Drafts the functional specification (P2) |
| `independence-reviewer` | Reviews designs/code for copied identity or code (G2, G4) |
| `android-implementer` | Implements features against the spec and design (P5) |
| `qa-verifier` | Runs tests and records results against the test plan (P6) |

Claude Code (main session) remains the orchestrator and owns gate preparation.
