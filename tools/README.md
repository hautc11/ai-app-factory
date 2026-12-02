# Tools

Helper tooling used by Claude Code during phases. Only documentation exists so far; scripts are added
when a phase needs them on a real product.

| Folder | Phase | Purpose |
|---|---|---|
| `adb/` | P0–P1, P6 | `devicectl`: device/app metadata, input, evidence capture with safety guards |
| `apk-analysis/` | P1 (authorized only) | Static inspection of the reference APK |
| `figma/` | P3 | Figma Bridge MCP conventions |
| `validation/` | all gates | Check artifacts and gate files before human review |
