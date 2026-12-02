# Reference application access

Applies to P1 (and behavior comparison in P6). Device and data safety: see `safety.md`.

## Dynamic observation via ADB (allowed once G0 is approved)
- Only the device serial and package named in the product brief.
- Allowed: launching/navigating the app, screenshots, screen recordings, `uiautomator` UI dumps,
  package metadata (`dumpsys package`). Helpers: `tools/adb/`.
- Store raw captures in git-ignored `reference-app/raw/`; unredacted material in `private-evidence/`;
  commit only curated, redacted evidence as `EV-###` items (`evidence.md`).

## Static analysis (only when authorized)
- APK extraction, manifest/resource inspection, decompilation are allowed **only** for the activities
  marked authorized in `00-intake/authorization.md`. Default: not authorized.
- Outputs stay in git-ignored `reference-app/apk/` and `decompiled/`.
- Commit only findings re-expressed in your own words; use them per `independence.md`.
