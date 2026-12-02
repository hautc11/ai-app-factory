# Figma tooling

- Figma desktop app (Free plan), signed in, with the product file open.
- **Figma Bridge MCP** (`figma-console` server in Claude Code) connects Claude Code to the open file
  through the Desktop Bridge plugin. Check status with the `figma_get_status` tool.
- Workflow per `foundation/design-system/README.md`: create tokens as Variables, build components in a
  `Components` section, screens named `S-###/ST-###`, screenshot-validate each change.
- Export screen PNGs to `products/<slug>/03-design/screens/` and record the Figma file URL and
  node IDs per screen state in `03-design/design-map.yaml`.
- Optional: the `figma-code-check` skill (REST API with personal access token) for design ↔ code
  comparison in P6. Tokens go in environment variables, never in the repo.
- Tested capabilities, caveats (instantiate timeout, clone placement) and Free-plan limits:
  `foundation/design-system/figma-capabilities.md`.
