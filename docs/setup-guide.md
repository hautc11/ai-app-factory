# Setup guide

Everything needed once per machine, plus how the pieces fit. Normal operation: `QUICK_START.md`.

## 1. Prerequisites
| Tool | Needed for | Check |
|---|---|---|
| Claude Code (CLI or desktop) | primary agent | `claude --version` |
| git | factory and product repositories | `git --version` |
| Python 3.9+ | factory tools | `python3 --version` |
| Android SDK platform-tools (`adb`) | devices from P0 | `adb version` |
| JDK 17 + Android SDK build tools | P5–P7 builds | `java -version` |
| Emulator (AVD) or physical test device, USB debugging on | reference app, product tests | `adb devices` |
| Figma desktop (Free) + Figma Desktop Bridge plugin + `figma-console` MCP | P3 design, P6 comparison | `/factory-doctor` |
| apktool / jadx (optional) | static analysis, only when authorized in P0 | — |

## 2. Factory checkout
```bash
git clone <factory-remote> ai-app-factory
```
```bash
cd ai-app-factory && python3 -m venv .venv && .venv/bin/pip install -r tools/validation/requirements.txt
```
Set a **repo-local** git identity (used for factory commits and copied into new products' bootstrap commit):
```bash
git config --local user.name "<Your Name>" && git config --local user.email "<you@example.com>"
```
Check everything:
```bash
.venv/bin/python tools/factory/factoryctl.py doctor
```
(or `/factory-doctor` in Claude Code).

## 3. Python for product repositories
Product tools run through `.factory/bin/*`, which pick the interpreter in this order: `$AIF_PYTHON`,
`<product>/.venv/bin/python`, the path stored in `<product>/.factory/python` (git-ignored; written by
`/factory-new`, defaults to the factory's `.venv` python), then `python3`. For a self-contained product
environment use `/factory-new … --setup-venv` (needs network access to PyPI once) or later:
```bash
python3 -m venv .venv && .venv/bin/pip install -r .factory/tools/validation/requirements.txt
```

## 4. Devices (ADB)
- Start the emulator or connect the test device yourself; the factory never boots, wipes or installs.
- `adb devices` must list it as `device`. The product brief (P0) names the one serial and reference
  package the product may use (`.claude/rules/reference-access.md`).
- Before G0 only device listing and the named package's metadata are read; observation starts after G0.

## 5. Figma (Desktop Bridge MCP)
See [`mcp-setup.md`](mcp-setup.md). Summary: the `figma-console` MCP server is configured **at user
level** (`claude mcp add --scope user …`), never in a product repository; product repositories only name
the server (`.factory/product.yaml` `integrations.figma.mcp_server`) and keep their Figma file key and
node mappings in `03-design/design-map.yaml`.

## 6. Product repositories
- Created by `/factory-new` outside the factory and outside any other git repository; each has its own
  history, starting with one bootstrap commit. No submodules, no nesting.
- Remote: none by default. Add one only when you decide to (`/factory-new … ` asks; or later
  `git remote add origin <url>` yourself). Nothing is pushed automatically.
- Layout and ownership: [`architecture.md`](architecture.md).

## 7. Keeping products current
Factory changes reach products only through `/factory-update <product-path>`: dry-run first, conflicts
reported, product work never overwritten, each change classified tooling / requirement; approved phases
touched by a requirement change are marked "re-review recommended" (never invalidated). Problems found in a
product go back with `/factory-feedback`. Master Design System changes go through `/factory-design-system`
and reach products only after a human approves the new `ds-review-vX.Y.md`.

## 8. Troubleshooting
| Symptom | Fix |
|---|---|
| `.factory/bin/factory: Missing dependencies` | set up Python (§3) |
| `/app-*` skill reports "not a product repository" | open Claude Code in the product folder, not the factory |
| `factoryctl new` refuses: nested | choose a destination outside any git repository |
| `factoryctl update` exit 2 with CONFLICT | decide per file: `--keep-local` or `--take-factory` (§`/factory-update`) |
| `F gatecheck` REVIEW error | run `/app-review` for the phase; fix `fail` findings |
| Doctor: figma-console not configured | `mcp-setup.md` |
| `factoryctl new/update` refuses: design-system files differ | a DS change awaits its review/approval (`factoryctl ds-status`, `/factory-design-system`) |
| `F preflight --skill app-analyze`: EXPLORATION | discovery frontier still open: `/app-next` continues `/app-discover`, or accept the coverage in chat (DEC) |
