# ADB tooling

Requires Android SDK `platform-tools` on `PATH` and a device/emulator with USB debugging enabled.

Common commands (to be wrapped in scripts later; outputs go to `products/<slug>/reference-app/raw/`):
```bash
adb devices -l                                        # list devices
adb -s <serial> shell pm list packages | grep <name>  # find package
adb -s <serial> shell dumpsys package <pkg> | grep -E "versionName|versionCode"
adb -s <serial> shell monkey -p <pkg> -c android.intent.category.LAUNCHER 1   # launch
adb -s <serial> exec-out screencap -p > screen.png    # screenshot
adb -s <serial> shell uiautomator dump /sdcard/ui.xml && adb -s <serial> pull /sdcard/ui.xml
adb -s <serial> shell screenrecord /sdcard/rec.mp4    # recording (Ctrl+C to stop)
adb -s <serial> shell input tap <x> <y>               # navigate
adb -s <serial> shell input text "<text>"
```
Rules: `.claude/rules/reference-access.md`. Redact personal data before committing curated copies.

Planned scripts: `capture-screen.sh` (screenshot + UI dump, named by screen ID), `device-info.sh`.
