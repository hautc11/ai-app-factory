# Figma tooling

## Integration decision
**Use the Figma Desktop Bridge** — the `figma-console` MCP server talking to the *Figma Desktop Bridge* plugin
running in the open file (Plugin API over a local WebSocket). It is the only channel for reading and writing designs.

**Do not use** the official Figma MCP servers (Dev Mode MCP server, remote `mcp.figma.com`) or Figma REST API
integrations for design work. Reasons: they need Dev Mode or paid seats, are largely read-only, and
render the last *saved* version. The bridge works on the Free plan, can create and edit nodes, and reads the live,
unsaved state. Capabilities tested: `foundation/design-system/figma-capabilities.md`.

## Setup
- Figma desktop app (Free plan), signed in, with the product file open.
- In that file: Plugins → Development → **Figma Desktop Bridge** → Run.
- Check with `figma_get_status { probe: true }`; confirm `fileContext.fileName` before any write, and
  `figma_navigate { lock: true }` when several files are open.

## Usage
- Workflow per `foundation/design-system/README.md`: create tokens as Variables, build components in a
  `Components` section, screens named `S-###/ST-###`, screenshot-validate each change.
- Export screen PNGs to `products/<slug>/03-design/screens/` and record the Figma file URL and
  node IDs per screen state in `03-design/design-map.yaml`.
- Design ↔ code comparison (P6) also goes through the bridge (`figma_capture_screenshot`,
  `figma_export_assets`, node reads), not through the REST-based `figma-code-check` skill.
- Tested capabilities, caveats (instantiate timeout, clone placement) and Free-plan limits:
  `foundation/design-system/figma-capabilities.md`.
