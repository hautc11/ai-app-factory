# Figma Desktop Bridge — capability report

The Desktop Bridge is the factory's only Figma integration (decision: `tools/figma/README.md`).

| Field | Value |
|---|---|
| Tested | 2026-12-02 (re-tested styles, variables, page and mode limits in `AIF - Master Design System`) |
| Bridge | `figma-console-mcp` (local mode), Desktop Bridge plugin 2.1.2, WebSocket transport (port 9224, fallback from 9223) |
| Figma | Figma desktop app, Free plan, `figma.apiVersion` 1.0.0, editorType `figma` |
| Test location | Page `_Bridge Sandbox` → section `Bridge Capability Test`, created in the only connected file (an existing product file from another project). The user approved this. No existing page, node, style or variable was modified; no file-level style or variable was created. |
| Not assumed | Official Figma MCP / Dev Mode capabilities. Everything below goes through the community bridge plugin (Plugin API + WebSocket), not the official Figma MCP server. |

## Results
**Supported** = exercised in this test and verified by reading it back and/or a screenshot. **Unverified** = available
but not exercised (reason given). **Unsupported** = shown not to work.

| # | Capability | Status | How tested | Evidence / notes |
|---|---|---|---|---|
| 1 | Read current document and page | **Supported** | `figma_get_status`, `figma_execute` | File name, pages, current page, style/variable counts returned |
| 2 | Create frames | **Supported** | `figma_create_child` (FRAME), `figma_execute` (`createFrame`, `createSection`, `createPage`) | Frames `Test Screen`, `Card`, `Next Screen` |
| 3 | Create text nodes | **Supported** | `figma_create_child` (TEXT), `figma_execute` (`createText` after `loadFontAsync`) | Fonts must be loaded first (handled by `figma_set_text`) |
| 4a | Apply color | **Supported** | `figma_set_fills`, `figma_set_strokes`, Plugin API `fills` | Hex colors; CSS color formats accepted by the tool |
| 4b | Apply typography | **Supported** | `figma_set_text` (family, style, size), Plugin API `lineHeight` | Inter Semi Bold 22 / Bold 16 / Regular 14 with 20 px line height read back |
| 4c | Apply corner radius | **Supported** | Plugin API `cornerRadius`, `figma_bind_tokens` | 12, 16 and 20 read back |
| 5 | Auto-layout frames | **Supported** | `figma_set_layout` (vertical, gap, padding, HUG), child `layoutSizingHorizontal = FILL` | Card hugs content (height 99); component set re-sized to HUG |
| 6a | Create components | **Supported** | Plugin API `createComponent` | Two components with auto layout |
| 6b | Create instances | **Supported** (with caveat) | Plugin API `createInstance`; `figma_instantiate_component` | The tool **timed out after 15 s but still created the instance** (correct variant and override). Re-check the canvas after a timeout to avoid duplicates; prefer `createInstance` via `figma_execute` for local components |
| 6c | Instance overrides | **Supported** | `figma_set_instance_properties`, Plugin API `setProperties` | TEXT property `Label` and VARIANT `Style` changed |
| 6d | Main → instance propagation | **Supported** | Changed main component radius 12 → 20 | Instance radius followed (20), then restored |
| 7 | Component variants | **Supported** | Plugin API `combineAsVariants`, `addComponentProperty` (TEXT), `componentPropertyReferences` | `COMPONENT_SET` with `Style=Primary/Secondary` and a `Label` text property; `figma_analyze_component_set` read the variant axes and diffs |
| 8a | Read styles | **Supported** | `figma_get_text_styles` | 11 text styles read |
| 8b | Read variables | **Supported** | `figma_get_variables`, Plugin API `getLocalVariablesAsync` | 4 collections, 119 variables |
| 8c | Bind existing variables to nodes | **Supported** | `figma_set_fills` with `variableId`, `figma_bind_tokens` (padding, radius) | `boundVariables` read back on the sandbox clone |
| 8d | Create styles | **Supported** (2026-12-02, master file) | Plugin API `createTextStyle` | 15 text styles created and read back (family, style, size, line height, tracking). Paint styles not used (variables instead) |
| 8e | Create variables / collections / modes | **Supported**, modes **limited** (2026-12-02, master file) | Plugin API `createVariableCollection`, `createVariable`, `createVariableAlias`, `addMode` | 4 collections / 201 variables created, aliases and scopes set, values read back = repo payload (0 mismatches). `addMode` → error "Limited to 1 modes only" (**Free plan: 1 mode per collection**, verified) |
| 9 | Modify existing nodes | **Supported** | `figma_rename_node`, `figma_move_node`, `figma_set_strokes`, `figma_set_text`, `figma_set_layout`, `figma_clone_node` | **Caveat:** `figma_clone_node` placed the clone at **page root**, not in the original's parent. Re-parent it explicitly |
| 10a | Screenshot (PNG/SVG) | **Supported** | `figma_capture_screenshot` | Reflects live, unsaved state; PNG ≤ 1568 px, SVG saved as a file |
| 10b | Export assets to files | **Supported** | `figma_export_assets` (Local mode, PNG @2x) | 720×1280 and 440×146 PNG written to a local folder; runs as a background task |
| 11 | Read node properties | **Supported** | `figma_execute` (fills, fonts, layout, boundVariables, componentProperties, reactions), `figma_analyze_component_set` | All values matched what was set |
| 12 | Prototype connections | **Supported** | Plugin API `setReactionsAsync` (ON_CLICK → NAVIGATE, Smart Animate 300 ms), `page.flowStartingPoints` | Reaction and flow read back. Not played in presentation mode (playback is a manual check) |
| 13 | Nodes editable by a human in Figma | **Supported** (programmatic check) | 21 nodes: 0 locked, 0 hidden, no missing fonts, instances linked to their main component | Native node types (SECTION, FRAME, TEXT, COMPONENT_SET, COMPONENT, INSTANCE); no flattened or rasterized output. A visual click-through by a human is still recommended |

| 14 | Page limit | **Limited** (verified) | `createPage` for a 4th page | Error: "The Starter plan only comes with 3 pages" → **max 3 pages per file** |

## Operational findings
- **Connection:** the bridge works only while the Desktop Bridge plugin is running in the target file. Several old
  `figma-console` server instances were running (ports 9223/9225/9227), so this server fell back to 9224. Close stale
  instances if connection is flaky. Check with `figma_get_status { probe: true }` before working.
- **Target file safety:** tools act on the *active* connected file. Before writing, confirm `fileContext.fileName`
  and use `figma_navigate { lock: true }` when several files are open.
- **Timeouts are not failures:** a timed-out write can still complete (see 6b). Read back the state before retrying.
- **`figma_execute`** gives full Plugin API access. It covers anything the dedicated tools don't, but it bypasses the
  tools' guard rails, so keep its use scoped to the sandbox or product file.
- **Toolsets:** extra tools (`inspect`, `assets`, `variables`, `components`, …) must be enabled with
  `figma_enable_toolsets`. Tools that delete or overwrite must be called directly, not through `figma_call`.
- **Free-plan constraints relevant to the factory:** keep tokens in the repo as the source of truth
  (`foundation/design-system/tokens/` + `03-design/theme.json`); one variable mode per collection and 3 pages per file
  (both verified); no published team library (components live in the file); no Dev Mode (specs come from the
  bridge/exports into the repo). File organization: `foundation/design-system/README.md`.
- **Bound paints lose opacity:** a paint returned by `setBoundVariableForPaint` and assigned as-is gets opacity 1.
  Assign it, then re-assign `node.fills = node.fills.map(f => ({...f, opacity}))` and read it back.
- **Long scripts keep running after a timeout:** a timed-out `figma_execute` continued in the background and created
  duplicate text styles after a re-run. Use generous timeouts (120–180 s) for style/font work, re-read before
  retrying, and keep scripts idempotent (match by name).
- **Dynamic page access:** use `getMainComponentAsync()` (not `mainComponent`); after `setProperties` on an
  instance, previously collected nested instance IDs are invalid, so collect top-level instances first.
- **Fonts:** check `listAvailableFontsAsync()`; some families lack weights (DM Serif Display: Regular only).

## Re-test needed
| Item | When |
|---|---|
| Prototype playback | Manually in presentation mode during P3 |

## Sandbox state
The `_Bridge Sandbox` page (21 test nodes) was deleted from the file on 2026-12-02 after the test; the file is back
to its original single `UI` page.
