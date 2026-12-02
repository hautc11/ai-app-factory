# APK analysis (authorized only)

**Do not use unless `products/<slug>/00-intake/authorization.md` authorizes the specific activity.**

Tools: `apktool` (manifest/resources), `jadx` (decompilation), `aapt2`/`apkanalyzer` from Android SDK
build-tools/cmdline-tools.

```bash
adb -s <serial> shell pm path <pkg>                   # locate APK(s) on device
adb -s <serial> pull <path> products/<slug>/reference/apk/
apktool d <apk> -o products/<slug>/reference/decompiled/apktool
jadx -d products/<slug>/reference/decompiled/jadx <apk>
```
- All outputs stay in git-ignored folders.
- Commit only findings written in your own words (e.g. into `01-discovery/observations.md`).
- Never copy code/resources into a product.
