# Rule: Reference application access

## Dynamic observation (default, always allowed for an approved intake)
Through ADB (`tools/adb/`), the agent may:
- list devices, launch/stop the reference app, navigate it via input events;
- capture screenshots, screen recordings and UI hierarchy dumps (`uiautomator dump`);
- read package metadata (`dumpsys package`, version, permissions, activities);
- record observed behavior, flows, states, validations and error messages.

Constraints:
- Use only the device/serial and package named in `00-intake/product-brief.md`.
- Do not sign in with real personal accounts or enter real personal/financial data; use test data.
- Redact personal data from screenshots/dumps before committing.
- Do not modify, uninstall, or clear data of apps other than the reference app without asking.

## Static analysis (authorized only)
APK extraction, decompilation (apktool/jadx), resource or manifest inspection are permitted **only** if
`00-intake/authorization.md` records an authorization with scope, purpose, basis and approver.
- Outputs stay in git-ignored paths (`reference/apk/`, `reference/decompiled/`).
- Only *derived findings* (behavior, rules, data shapes, described in your own words) may be committed.
- Never copy code, resources, strings or assets from decompiled output into a product.
