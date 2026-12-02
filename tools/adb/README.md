# Android Device Toolkit (`devicekit` / `devicectl`)

Python 3 (stdlib only) wrapper around the installed `adb` CLI for observing and driving apps on an
**approved test device**. Rules: `.claude/rules/reference-access.md`, `.claude/rules/safety.md`.

```bash
tools/adb/devicectl --help              # all commands
tools/adb/devicectl <command> --help    # options of one command
```

## Safety model
| Protection | How |
|---|---|
| Explicit device | `--serial` is required for every device operation; adb always runs with `-s <serial>` (no `ANDROID_SERIAL`/default device). The device must be listed in `adb devices` with state `device`. |
| Right application | `--package` is validated (name format + `pm path`). Input actions (`tap`, `swipe`, `text`, `back`) are **refused unless the package is in the foreground** (override: `--allow-any-foreground`). `launch --activity` must belong to the package. |
| Target lock | `--target file.json` (or env `DEVICEKIT_TARGET`) with `{"serial": …, "package": …}`; any other device/package is refused before adb runs. |
| Session binding | A session directory remembers its serial and package; reusing it for another device/app is refused. |
| Risky operations | `clear-data`, `uninstall`, `pull-apk` need `--confirm <op>:<serial>:<package>`, passed **only after a human approved that exact action**. `pull-apk` also needs `--authorization products/<slug>/00-intake/authorization.md` with "APK extraction from device" = yes, and a git-ignored `--dest`. |
| No security bypass | No root, `su`, `run-as`, backup extraction, or permission changes. Secure screens (FLAG_SECURE) are reported as errors, not circumvented. |
| No shell injection | `subprocess` argument arrays with `shell=False`; every device-side argument is `shlex.quote`d (adb joins shell arguments into one remote command string). |
| Bounded execution | Every adb call has a timeout (`--timeout`, default 15 s; screenshots/dumps 30 s, pull 180 s). Stabilization is bounded by `--stable-timeout`. |

## Commands
| Command | Purpose | Needs `--package` |
|---|---|---|
| `devices` | List devices and states | – |
| `device-info` | Model, Android/SDK, ABI, screen size/density, emulator flag | – |
| `app-info` | versionName/Code, min/target SDK, install times, permissions, APK paths, launcher activity | yes |
| `launch [--activity A]` | Start launcher (or given) activity, waits for launch | yes |
| `stop` / `restart` | Force-stop (data kept) / force-stop + launch | yes |
| `screenshot --out F` / `ui-dump --out F` | PNG / uiautomator XML | – |
| `find --id/--text/--desc [--contains]` | Element lookup, returns bounds and centers | optional filter |
| `tap` | By selector (`--id/--text/--desc`, `--index` if ambiguous) with `--x/--y` fallback, or plain coordinates | yes* |
| `swipe` | `--x1 --y1 --x2 --y2` or `--direction up/down/left/right`, `--duration` | yes* |
| `text --value V` | Type printable ASCII into the focused field | yes* |
| `back` / `home` | Android Back / Home | back: yes* |
| `wait-stable` | Wait until UI hierarchy is unchanged for `--samples` consecutive samples | – |
| `observe [--label L]` | Evidence capture (below) | yes |
| `clear-data`, `uninstall`, `pull-apk` | Authorization required (above) | yes |

\* unless `--allow-any-foreground`. Add `--wait-stable` to any action to wait for the UI to settle afterwards.

Element selectors: `--id` accepts `pkg:id/name` or bare `name`; matching is exact unless `--contains`
(case-insensitive substring). Zero-size nodes are ignored. Several matches → error listing them; choose with `--index`.

## Sessions, action log and evidence
Default session: `tools/adb/out/sessions/<serial>_<YYYYMMDD>/` (git-ignored). For product work pass
`--session products/<slug>/reference-app/raw/<session-name>` (git-ignored by the repo rules).

```
<session>/
├── session.json                 bound serial + package
├── actions.jsonl                one JSON object per command: ts, serial, package, action, params,
│                                status ok|error, result or error {code, message, hint}, duration_ms
└── observations/
    └── 0001_20261202T034422Z/
        ├── screenshot.png
        ├── ui.xml
        └── meta.json            captured_at (UTC), foreground package/activity, previous_action,
                                 stability result, sha256 of files, capture commands, redacted:false
```
`observe` waits for stability (configurable `--interval`, `--samples`, `--stable-timeout`; `--require-stable`
fails instead of capturing; `--no-stabilize` skips). Raw observations are **not** evidence yet: curate and
redact them into `01-discovery/evidence/` as `EV-###` items (`foundation/standards/evidence-standard.md`).

## Output and exit codes
JSON on stdout (`{"ok": true, "result": …}`) or stderr (`{"ok": false, "error": {code, message, hint}}`).
Exit: 0 ok · 1 error · 2 invalid argument · 3 device unavailable · 4 target/package mismatch ·
5 authorization required · 6 timeout · 7 element not found / not stable.

## Examples
```bash
tools/adb/devicectl devices
tools/adb/devicectl app-info -s emulator-5554 -p com.example.app
tools/adb/devicectl launch -s emulator-5554 -p com.example.app --wait-stable
tools/adb/devicectl tap -s emulator-5554 -p com.example.app --text "Add" --x 980 --y 2150
tools/adb/devicectl observe -s emulator-5554 -p com.example.app --label home \
  --session products/my-app/reference-app/raw/s01
```

## Tests
```bash
python3 -m unittest discover -s tools/adb/tests -v
```
Unit tests use a scripted fake adb (no device). Device verification: see the toolkit's last test report in
the commit history; re-verify on the approved device after changes.

## Known limits
- `input text` supports printable ASCII only (no Unicode, no literal `%s`).
- Stability uses UI-hierarchy sampling (~1–2 s per uiautomator dump), so 2 samples take a few seconds;
  views with continuous animation (video, spinners) may never stabilize — use `--no-stabilize`.
- Foreground activity is reported as `dumpsys` shows it (activity aliases appear under the alias name).
- WebView/Compose content is visible in `ui.xml` only as far as the app exposes accessibility nodes.
