#!/usr/bin/env python3
"""init_project — create a product app from the AIF Android starter.

Copies foundation/android-starter to a new directory and customizes it:
  * package name (source folders + Kotlin packages), applicationId, namespace, Gradle project name
  * app name (launcher label)
  * theme: regenerates GeneratedTheme.kt from a theme JSON with tools/design-tokens/dstokens.py,
    renames the theme function call, sets window/launcher colors from the resolved tokens,
    and installs the bundled fonts the theme names
  * optional Room persistence (--with-room) behind the existing TaskRepository interface

Standard library only. The starter itself is never modified.

Example:
  foundation/android-starter/init_project.py --target products/acme/app \\
      --package com.example.acme --app-name "Acme Notes" \\
      --theme products/acme/03-design/theme.json \\
      --brand-font fonts/Fraunces.ttf --plain-font fonts/Inter.ttf
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

STARTER = Path(__file__).resolve().parent
REPO = STARTER.parent.parent
DSTOKENS = REPO / "tools" / "design-tokens" / "dstokens.py"

OLD_PACKAGE = "dev.aifactory.starter"
OLD_THEME_FN = "FactoryDefaultTheme"
# Fonts bundled with the starter, keyed by family name in the theme.
BUNDLED_FONTS = {"Manrope": "manrope_variable", "Inter": "inter_variable"}
# Copied paths that never belong in a product.
SKIP = {".gradle", ".kotlin", "build", ".idea", "captures", "optional", "init_project.py", "__pycache__"}
TEXT_SUFFIXES = {".kt", ".kts", ".xml", ".toml", ".properties", ".pro", ".md"}
KOTLIN_KEYWORDS = {"as", "break", "class", "continue", "do", "else", "false", "for", "fun", "if", "in",
                   "interface", "is", "null", "object", "package", "return", "super", "this", "throw",
                   "true", "try", "typealias", "typeof", "val", "var", "when", "while"}


class InitError(Exception):
    pass


def check_package(pkg: str) -> None:
    if not re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", pkg):
        raise InitError(f"invalid package {pkg!r}: use at least two lowercase segments, e.g. com.example.app")
    bad = [s for s in pkg.split(".") if s in KOTLIN_KEYWORDS]
    if bad:
        raise InitError(f"package segment(s) {bad} are Kotlin keywords")


def xml_escape(text: str) -> str:
    """Escape for an Android string resource (XML entities plus aapt's apostrophe/quote/@/? rules)."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = text.replace("\\", "\\\\").replace("'", "\\'").replace('"', '\\"')
    return "\\" + text if text[:1] in "@?" else text


def resource_name(path: Path) -> str:
    name = re.sub(r"[^a-z0-9_]", "_", path.stem.lower())
    return name if name[:1].isalpha() else "f_" + name


def sub_marker(path: Path, marker: str, pattern: str, repl: str) -> None:
    """Apply a regex substitution on the single line carrying `marker`; fail loudly if it is missing."""
    lines = path.read_text().splitlines(keepends=True)
    hits = [i for i, line in enumerate(lines) if marker in line]
    if len(hits) != 1:
        raise InitError(f"{path}: expected one '{marker}' marker, found {len(hits)}")
    i = hits[0]
    new, n = re.subn(pattern, repl, lines[i], count=1)
    if n != 1:
        raise InitError(f"{path}: marker line did not match: {lines[i].strip()}")
    lines[i] = new
    path.write_text("".join(lines))


def insert_after_marker(path: Path, marker: str, text: str) -> None:
    src = path.read_text()
    idx = src.find(marker)
    if idx < 0:
        raise InitError(f"{path}: marker '{marker}' missing")
    end = src.index("\n", idx) + 1
    path.write_text(src[:end] + text + src[end:])


def copy_starter(target: Path, force: bool) -> None:
    if target.exists():
        if any(target.iterdir()) and not force:
            raise InitError(f"{target} exists and is not empty (use a new directory)")
    def ignore(_dir: str, names: list[str]) -> set[str]:
        return {n for n in names if n in SKIP or n.endswith(".iml")}
    shutil.copytree(STARTER, target, ignore=ignore, dirs_exist_ok=True)


def rename_package(target: Path, pkg: str) -> None:
    old_rel = Path(*OLD_PACKAGE.split("."))
    new_rel = Path(*pkg.split("."))
    for src_set in (target / "app" / "src").iterdir():
        old_dir = src_set / "java" / old_rel
        if not old_dir.is_dir():
            continue
        new_dir = src_set / "java" / new_rel
        new_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old_dir), str(new_dir))
        # Remove now-empty parents of the old package (dev/aifactory).
        parent = old_dir.parent
        while parent != src_set / "java" and parent.exists() and not any(parent.iterdir()):
            parent.rmdir()
            parent = parent.parent
    pattern = re.compile(re.escape(OLD_PACKAGE) + r"\b")
    for f in (target / "app").rglob("*"):
        if f.is_file() and f.suffix in TEXT_SUFFIXES:
            text = f.read_text()
            if OLD_PACKAGE in text:
                f.write_text(pattern.sub(pkg, text))


def resolve_theme(theme: str) -> dict:
    out = subprocess.run([sys.executable, str(DSTOKENS), "resolve", "--theme", theme],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise InitError(f"dstokens resolve failed:\n{out.stderr or out.stdout}")
    return json.loads(out.stdout)


def apply_theme(target: Path, pkg: str, theme: str, brand_font: Path | None, plain_font: Path | None,
                allow_font_fallback: bool) -> list[str]:
    notes: list[str] = []
    check = subprocess.run([sys.executable, str(DSTOKENS), "check", "--theme", theme], capture_output=True, text=True)
    if check.returncode != 0:
        raise InitError(f"theme fails the design check (fix it first):\n{check.stdout}{check.stderr}")
    resolved = resolve_theme(theme)
    src = target / "app" / "src" / "main" / "java" / Path(*pkg.split("."))
    theme_dir = src / "designsystem" / "theme"
    generated = theme_dir / "GeneratedTheme.kt"
    gen = subprocess.run([sys.executable, str(DSTOKENS), "kotlin", "--theme", theme,
                          "--package", f"{pkg}.designsystem.theme", "--out", str(generated)],
                         capture_output=True, text=True)
    if gen.returncode != 0:
        raise InitError(f"dstokens kotlin failed:\n{gen.stderr or gen.stdout}")
    m = re.search(r"^fun (\w+Theme)\(", generated.read_text(), re.M)
    if not m:
        raise InitError("generated theme has no '<Name>Theme(' function")
    sub_marker(theme_dir / "AppTheme.kt", "starter:theme-function", r"\b\w+Theme\(", f"{m.group(1)}(")

    light = resolved["modes"]["light"]["color"]
    dark = resolved["modes"]["dark"]["color"]
    res = target / "app" / "src" / "main" / "res"
    hexre = r"#[0-9A-Fa-f]{6,8}"
    sub_marker(res / "values" / "colors.xml", "starter:surface-light", hexre, light["surface"].upper())
    sub_marker(res / "values" / "colors.xml", "starter:primary-light", hexre, light["primary"].upper())
    sub_marker(res / "values-night" / "colors.xml", "starter:surface-dark", hexre, dark["surface"].upper())

    fonts = resolved["selection"]["fonts"]
    font_dir = res / "font"
    used: set[str] = set()
    for role, family, given in (("brand", fonts["brand"], brand_font), ("plain", fonts["plain"], plain_font)):
        if given:
            if given.suffix.lower() not in {".ttf", ".otf"} or not given.is_file():
                raise InitError(f"--{role}-font must be an existing .ttf/.otf file: {given}")
            name = resource_name(given)
            shutil.copyfile(given, font_dir / f"{name}{given.suffix.lower()}")
            notes.append(f"{role} font '{family}': bundled {given.name}; add its license to licenses/ and 07-release/licenses.md")
        elif family in BUNDLED_FONTS:
            name = BUNDLED_FONTS[family]
        elif allow_font_fallback:
            name = BUNDLED_FONTS["Manrope" if role == "brand" else "Inter"]
            notes.append(f"WARNING: theme {role} font '{family}' not supplied; kept {name} (--allow-font-fallback)")
        else:
            raise InitError(f"theme {role} font '{family}' is not bundled with the starter; pass --{role}-font "
                            f"<file.ttf> (offline-first: fonts must be bundled) or --allow-font-fallback")
        used.add(name)
        sub_marker(theme_dir / "Fonts.kt", f"starter:{role}-font", r"R\.font\.\w+", f"R.font.{name}")
    for f in font_dir.iterdir():
        if f.stem not in used:
            f.unlink()
    lic = target / "licenses"
    for family, file in (("Manrope", "Manrope-OFL.txt"), ("Inter", "Inter-OFL.txt")):
        if BUNDLED_FONTS[family] not in used and (lic / file).exists():
            (lic / file).unlink()
    return notes


def apply_room(target: Path, pkg: str) -> None:
    app = target / "app"
    room_dir = app / "src" / "main" / "java" / Path(*pkg.split(".")) / "data" / "tasks" / "room"
    room_dir.mkdir(parents=True, exist_ok=True)
    for f in sorted((STARTER / "optional" / "room").glob("*.kt")):
        (room_dir / f.name).write_text(f.read_text().replace(OLD_PACKAGE, pkg))
    gradle = app / "build.gradle.kts"
    insert_after_marker(gradle, "// starter:plugins", "    alias(libs.plugins.ksp)\n")
    insert_after_marker(gradle, "// starter:dependencies",
                        "    implementation(libs.androidx.room.runtime)\n"
                        "    implementation(libs.androidx.room.ktx)\n"
                        "    ksp(libs.androidx.room.compiler)\n")
    gradle.write_text(gradle.read_text() + '\nksp {\n    arg("room.schemaLocation", "$projectDir/schemas")\n}\n')
    props = target / "gradle.properties"
    props.write_text(props.read_text().rstrip("\n") +
                     "\n# KSP needs Kotlin source-set access under AGP 9 built-in Kotlin (Room enabled).\n"
                     "android.disallowKotlinSourceSets=false\n")
    container = app / "src" / "main" / "java" / Path(*pkg.split(".")) / "core" / "AppContainer.kt"
    text = container.read_text()
    text = text.replace(f"import {pkg}.data.tasks.DataStoreTaskRepository\n", "")
    text = text.replace(f"import {pkg}.data.tasks.TaskRepository\n",
                        f"import {pkg}.data.tasks.TaskRepository\nimport {pkg}.data.tasks.room.AppDatabase\n"
                        f"import {pkg}.data.tasks.room.RoomTaskRepository\n")
    container.write_text(text)
    sub_marker(container, "val taskRepository", r"DataStoreTaskRepository\(dataStore\)",
               "RoomTaskRepository(AppDatabase.build(context).taskDao())")
    text = container.read_text()
    text = re.sub(r"    // starter:task-repository.*\n", "    // starter:task-repository (Room enabled)\n", text)
    container.write_text(text)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--target", required=True, type=Path, help="new project directory (must be new or empty)")
    p.add_argument("--package", required=True, help="Kotlin package, e.g. com.example.notes")
    p.add_argument("--application-id", help="defaults to --package")
    p.add_argument("--app-name", required=True, help="launcher label")
    p.add_argument("--project-name", help="Gradle rootProject.name (default: last package segment)")
    p.add_argument("--theme", default="factory-default",
                   help="theme id or path to a theme JSON, e.g. products/<slug>/03-design/theme.json")
    p.add_argument("--brand-font", type=Path, help="bundled .ttf/.otf for typography.brand when not shipped")
    p.add_argument("--plain-font", type=Path, help="bundled .ttf/.otf for typography.plain when not shipped")
    p.add_argument("--allow-font-fallback", action="store_true",
                   help="keep Manrope/Inter when the theme names fonts that are not supplied (prototype only)")
    p.add_argument("--with-room", action="store_true", help="switch the task repository to Room (adds KSP + Room)")
    p.add_argument("--force", action="store_true", help="allow a non-empty target directory")
    a = p.parse_args(argv)
    created, target = False, None
    try:
        check_package(a.package)
        app_id = a.application_id or a.package
        check_package(app_id)
        target = a.target.resolve()
        if target == STARTER or STARTER in target.parents:
            raise InitError("target must be outside the starter directory")
        created = not target.exists()
        copy_starter(target, a.force)
        rename_package(target, a.package)
        gradle = target / "app" / "build.gradle.kts"
        sub_marker(gradle, "starter:namespace", r'"[^"]+"', f'"{a.package}"')
        sub_marker(gradle, "starter:application-id", r'"[^"]+"', f'"{app_id}"')
        project = a.project_name or a.package.rsplit(".", 1)[-1]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", project):
            raise InitError(f"invalid project name {project!r}")
        sub_marker(target / "settings.gradle.kts", "starter:project-name", r'"[^"]+"', f'"{project}"')
        name = xml_escape(a.app_name)
        sub_marker(target / "app" / "src" / "main" / "res" / "values" / "strings.xml", "starter:app-name",
                   r">[^<]*<", lambda _m: f">{name}<")
        notes = apply_theme(target, a.package, a.theme, a.brand_font, a.plain_font, a.allow_font_fallback)
        if a.with_room:
            apply_room(target, a.package)
            notes.append("Room enabled: commit app/schemas/ and add a Migration for every version bump")
    except InitError as e:
        print(f"init_project: {e}", file=sys.stderr)
        if created and target.exists():
            shutil.rmtree(target)  # only a directory this run created; never a pre-existing one
        return 2
    print(f"Created {target}\n  package {a.package} · applicationId {app_id} · project {project}\n"
          f"  app name {a.app_name!r} · theme {a.theme}" + (" · Room" if a.with_room else ""))
    for n in notes:
        print(f"  - {n}")
    print("Next: cd into the target, then ./gradlew assembleDebug testDebugUnitTest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
