# MCP setup (Figma Desktop Bridge)

The factory uses one MCP server: **`figma-console`** (Figma Desktop Bridge), from P3 (design) and
optionally P6 (design ↔ build comparison). The official Figma MCP is not used. Details and capabilities:
`tools/figma/README.md` (in products: `.factory/tools/figma/README.md`).

## Where the configuration lives
| Item | Location | In git? |
|---|---|---|
| MCP connection (`figma-console` command, args, tokens) | **user level**: `~/.claude.json` (`claude mcp add --scope user`) | never |
| Which server a product needs | `<product>/.factory/product.yaml` → `integrations.figma.mcp_server: figma-console` | yes |
| Product Figma file key, page/frame mappings | `<product>/03-design/design-map.yaml` (`figma_file`, `entries`) | yes |
| Optional project-level server | `<product>/.mcp.json` with `${ENV_VAR}` references only | only without secrets |

Never copy credentials, tokens or user config into a product repository. `/factory-doctor <product>` flags
a `.mcp.json` that contains literal credentials, and reports whether the user-level server exists (by
name only; values are never read out).

## Setup (once per machine)
1. Install Figma desktop and the Figma Desktop Bridge plugin; open the plugin in the file you work on.
2. Register the server at user scope, following the plugin's instructions, e.g.:
   ```bash
   claude mcp add --scope user figma-console -- <command from the Desktop Bridge docs>
   ```
3. `/factory-doctor` → `mcp: user-level figma-console server configured`.
4. In a Claude Code session, `figma_get_status` must answer before P3 starts. Doctor's check is
   configuration only; it does not prove the bridge is connected.

## Project-level needs
A product needs MCP only for the servers named in `.factory/product.yaml` `integrations`. If a future
phase needs another server, add its **name** there with a `DEC` (category `dependency` when it reaches a
network service) and document local setup here; keep connection config at user level.

## Figma Free organization
One master design-system file (approved v0.1; never modified from products) and one product file at a time,
duplicated from the master by the human (the bridge cannot duplicate files); archive finished product files
as `.fig` locally. See `foundation/design-system/README.md`.
