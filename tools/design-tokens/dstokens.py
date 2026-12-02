#!/usr/bin/env python3
"""dstokens — resolve, check and export the AI App Factory Master Design System tokens.

Standard library only. Canonical sources: foundation/design-system/tokens/
  primitives.json   raw values (palette spec, space, radius scales, sizes, motion, opacity, shadow)
  semantic.json     meaning-based roles (color light/dark, typography, spacing, shape, elevation, motion, state)
  components.json   component tokens + theme-selectable treatments
  themes/*.json     theme = seeds + scale/treatment selections + overrides (products add their own theme)

Commands:
  resolve  --theme T [--out F]                 fully resolved token set (JSON)
  check    --theme T | --all                   references, cycles, theme validity, WCAG contrast, target sizes
  kotlin   --theme T --package P [--out F]     Jetpack Compose theme source (not compile-verified here)
  figma    --theme T [--out F]                 payload for creating Figma variables / text styles
  figma-script --theme T [--out F]             figma-apply.js with the payload inlined (run via figma_execute)
  build    [--check]                           regenerate tokens/build/ for every shipped theme (or verify it)

--theme accepts a shipped theme id (themes/<id>.json) or a path to a theme JSON (e.g. a product's
03-design/theme.json). `extends` is resolved against the shipped themes directory.
Exit codes: 0 ok, 1 check errors / stale build, 2 invalid input.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOKENS = ROOT / "foundation" / "design-system" / "tokens"
THEMES = TOKENS / "themes"
BUILD = TOKENS / "build"
REF = re.compile(r"^\{([A-Za-z0-9_.\-]+)\}$")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
MODES = ("light", "dark")
ELEVATION_STYLES = ("tonal", "shadow", "tonalShadow")

# Material 3 ColorScheme parameters (androidx.compose.material3.lightColorScheme / darkColorScheme).
M3_COLOR_ROLES = [
    "primary", "onPrimary", "primaryContainer", "onPrimaryContainer", "inversePrimary",
    "secondary", "onSecondary", "secondaryContainer", "onSecondaryContainer",
    "tertiary", "onTertiary", "tertiaryContainer", "onTertiaryContainer",
    "background", "onBackground", "surface", "onSurface", "surfaceVariant", "onSurfaceVariant",
    "surfaceTint", "inverseSurface", "inverseOnSurface",
    "error", "onError", "errorContainer", "onErrorContainer",
    "outline", "outlineVariant", "scrim",
    "surfaceBright", "surfaceContainer", "surfaceContainerHigh", "surfaceContainerHighest",
    "surfaceContainerLow", "surfaceContainerLowest", "surfaceDim",
]
EXTENDED_ROLES = ["success", "warning", "info"]


class TokenError(Exception):
    pass


# --------------------------------------------------------------------------------------------- color math
_M = ((0.4124564, 0.3575761, 0.1804375), (0.2126729, 0.7151522, 0.0721750), (0.0193339, 0.1191920, 0.9503041))
_MI = ((3.2404542, -1.5371385, -0.4985314), (-0.9692660, 1.8760108, 0.0415560), (0.0556434, -0.2040259, 1.0572252))
_WHITE = (0.95047, 1.0, 1.08883)


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    if not isinstance(h, str) or not HEX.match(h):
        raise TokenError(f"invalid hex color {h!r} (expected #RRGGBB)")
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def rgb_to_hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, int(math.floor(c + 0.5)))):02X}" for c in rgb)


def _lin(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _delin(c: float) -> float:
    v = 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055 if c > 0 else 12.92 * c
    return v * 255.0


def _f(t: float) -> float:
    d = 6 / 29
    return t ** (1 / 3) if t > d ** 3 else t / (3 * d * d) + 4 / 29


def _finv(t: float) -> float:
    d = 6 / 29
    return t ** 3 if t > d else 3 * d * d * (t - 4 / 29)


def rgb_to_lch(rgb) -> tuple[float, float, float]:
    lr, lg, lb = (_lin(c) for c in rgb)
    x, y, z = (row[0] * lr + row[1] * lg + row[2] * lb for row in _M)
    fx, fy, fz = _f(x / _WHITE[0]), _f(y / _WHITE[1]), _f(z / _WHITE[2])
    L, a, b = 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def lch_to_rgb(L: float, C: float, H: float) -> tuple[float, float, float]:
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    fy = (L + 16) / 116
    x, y, z = _WHITE[0] * _finv(fy + a / 500), _WHITE[1] * _finv(fy), _WHITE[2] * _finv(fy - b / 200)
    return tuple(_delin(row[0] * x + row[1] * y + row[2] * z) for row in _MI)


def _in_gamut(rgb) -> bool:
    return all(-0.5 <= c <= 255.5 for c in rgb)


def tone_color(hue: float, chroma: float, tone: float) -> str:
    """Color at CIELAB L* = tone with the seed hue; chroma is reduced until the color fits sRGB."""
    if tone <= 0:
        return "#000000"
    if tone >= 100:
        return "#FFFFFF"
    if _in_gamut(lch_to_rgb(tone, chroma, hue)):
        return rgb_to_hex(lch_to_rgb(tone, chroma, hue))
    lo, hi = 0.0, chroma
    for _ in range(32):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _in_gamut(lch_to_rgb(tone, mid, hue)) else (lo, mid)
    return rgb_to_hex(lch_to_rgb(tone, lo, hue))


def luminance(h: str) -> float:
    r, g, b = (_lin(c) for c in hex_to_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def generate_palettes(spec: dict, seeds: dict) -> dict:
    out = {}
    for role in spec["roles"]:
        derived = spec.get("derived", {}).get(role)
        if role in seeds:
            _, chroma, hue = rgb_to_lch(hex_to_rgb(seeds[role]))
        elif derived:
            _, _, hue = rgb_to_lch(hex_to_rgb(seeds[derived["from"]]))
            chroma = derived["chroma"]
        else:
            raise TokenError(f"theme has no seed for palette role '{role}'")
        out[role] = {str(t): tone_color(hue, chroma, t) for t in spec["tones"]}
    return out


# --------------------------------------------------------------------------------------------- loading
def load_json(path: Path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise TokenError(f"file not found: {path}")
    except json.JSONDecodeError as e:
        raise TokenError(f"invalid JSON in {path}: {e}")


def deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def theme_path(ref: str, themes_dir: Path = THEMES) -> Path:
    return Path(ref) if ref.endswith(".json") else themes_dir / f"{ref}.json"


def load_theme(ref: str, themes_dir: Path = THEMES, _chain: tuple = ()) -> dict:
    data = load_json(theme_path(ref, themes_dir))
    tid = data.get("meta", {}).get("id", ref)
    if tid in _chain:
        raise TokenError(f"theme extends cycle: {' -> '.join(_chain + (tid,))}")
    parent = data.get("extends")
    if not parent:
        return data
    merged = deep_merge(load_theme(parent, themes_dir, _chain + (tid,)), data)
    merged["meta"] = data.get("meta", {})
    merged["extends"] = parent
    return merged


def load_sources(tokens_dir: Path = TOKENS) -> tuple[dict, dict, dict]:
    return (load_json(tokens_dir / "primitives.json"), load_json(tokens_dir / "semantic.json"),
            load_json(tokens_dir / "components.json"))


# --------------------------------------------------------------------------------------------- resolving
class Resolver:
    """Resolves `{a.b.c}` references against a tree; unwraps `$value`; drops `$`-prefixed metadata."""

    def __init__(self, tree: dict):
        self.tree = tree
        self.errors: list[str] = []

    def _err(self, msg: str) -> None:
        if msg not in self.errors:
            self.errors.append(msg)

    def lookup(self, path: str, stack: tuple = ()):
        node = self.tree
        for part in path.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                self._err(f"unresolved reference {{{path}}}" + (f" (via {' -> '.join(stack)})" if stack else ""))
                return None
        return self.value(node, stack + (path,))

    def value(self, node, stack: tuple = ()):
        if isinstance(node, str):
            m = REF.match(node)
            if not m:
                return node
            if m.group(1) in stack:
                self._err(f"reference cycle: {' -> '.join(stack + (m.group(1),))}")
                return None
            return self.lookup(m.group(1), stack)
        if isinstance(node, dict):
            if "$value" in node:
                return self.value(node["$value"], stack)
            return {k: self.value(v, stack) for k, v in node.items() if not k.startswith("$")}
        if isinstance(node, list):
            return [self.value(v, stack) for v in node]
        return node


def _round_to(x: float, step: int) -> int:
    return int(math.floor(x / step + 0.5)) * step


def _set_path(tree: dict, dotted: str, value) -> bool:
    parts = dotted.split(".")
    node = tree
    for p in parts[:-1]:
        if not isinstance(node, dict) or p not in node:
            return False
        node = node[p]
    if not isinstance(node, dict) or parts[-1] not in node:
        return False
    node[parts[-1]] = value
    return True


def _apply_density(node, step_dp: int):
    if isinstance(node, dict):
        if node.get("$density") is True and "$value" in node:
            return node["$value"] + step_dp
        return {k: _apply_density(v, step_dp) for k, v in node.items()}
    return node


def apply_treatments(name: str, spec: dict, selection: dict, errors: list) -> dict:
    spec = copy.deepcopy(spec)
    treatments = spec.pop("$treatments", {})
    chosen = {}
    for tname, t in treatments.items():
        opt = selection.get(tname, t["default"])
        if opt not in t["options"]:
            errors.append(f"theme: components.{name}.{tname} = '{opt}' is not one of {sorted(t['options'])}")
            opt = t["default"]
        chosen[tname] = opt
        spec.update(copy.deepcopy(t["options"][opt]))
    for tname in selection:
        if tname not in treatments:
            errors.append(f"theme: components.{name}.{tname} is not a treatment of '{name}' "
                          f"(available: {sorted(treatments) or 'none'})")
    spec["treatment"] = chosen
    return spec


def validate_theme(theme: dict, prim: dict, comp: dict, errors: list) -> None:
    meta = theme.get("meta", {})
    for key in ("id", "name", "version"):
        if key not in meta:
            errors.append(f"theme: meta.{key} is required")
    seeds = theme.get("color", {}).get("seeds", {})
    for role in ("primary", "secondary", "tertiary", "error"):
        if role not in seeds:
            errors.append(f"theme: color.seeds.{role} is required")
    for role, h in seeds.items():
        if role not in prim["palette"]["roles"]:
            errors.append(f"theme: color.seeds.{role} is not a palette role {prim['palette']['roles']}")
        elif not (isinstance(h, str) and HEX.match(h)):
            errors.append(f"theme: color.seeds.{role} = {h!r} is not #RRGGBB")
    choices = [("typography.scale", theme.get("typography", {}).get("scale", "default"), prim["typeScales"]),
               ("shape.scale", theme.get("shape", {}).get("scale", "default"), prim["radius"]["scales"]),
               ("spacing.density", theme.get("spacing", {}).get("density", "default"), prim["spacingScales"]),
               ("elevation.style", theme.get("elevation", {}).get("style", "tonalShadow"),
                {k: 1 for k in ELEVATION_STYLES})]
    for label, val, options in choices:
        opts = [k for k in options if not k.startswith("$")]
        if val not in opts:
            errors.append(f"theme: {label} = '{val}' is not one of {opts}")
    for font in ("brand", "plain"):
        if not theme.get("typography", {}).get(font):
            errors.append(f"theme: typography.{font} (font family name) is required")
    for cname in theme.get("components", {}):
        if cname not in comp or cname.startswith("$"):
            errors.append(f"theme: components.{cname} is not a component in components.json")


def resolve(theme_ref: str, tokens_dir: Path = TOKENS, themes_dir: Path | None = None) -> dict:
    """Return the fully resolved token set for a theme. Problems are listed in result['errors']."""
    prim, sem, comp = load_sources(tokens_dir)
    theme = load_theme(theme_ref, themes_dir or tokens_dir / "themes")
    errors: list[str] = []
    validate_theme(theme, prim, comp, errors)
    if errors:
        return {"meta": theme.get("meta", {}), "errors": errors}

    sem, comp = copy.deepcopy(sem), copy.deepcopy(comp)
    for key, val in theme.get("overrides", {}).items():
        target, path = (comp, key[len("components."):]) if key.startswith("components.") else (sem, key)
        if not _set_path(target, path, val):
            errors.append(f"theme: overrides key '{key}' does not exist in semantic/components tokens")

    seeds = theme["color"]["seeds"]
    palette = generate_palettes(prim["palette"], seeds)
    t_scale = prim["typeScales"][theme.get("typography", {}).get("scale", "default")]
    density = prim["spacingScales"][theme.get("spacing", {}).get("density", "default")]
    radius = prim["radius"]["scales"][theme.get("shape", {}).get("scale", "default")]
    elev_style = theme.get("elevation", {}).get("style", "tonalShadow")
    fonts = {"brand": theme["typography"]["brand"], "plain": theme["typography"]["plain"]}

    base = {"palette": palette, "radius": radius}
    for k in ("space", "size", "fontWeight", "duration", "easing", "opacity", "shadow"):
        base[k] = prim[k]

    result = {"meta": theme.get("meta", {}), "extends": theme.get("extends"),
              "selection": {"seeds": seeds, "fonts": fonts,
                            "typeScale": theme.get("typography", {}).get("scale", "default"),
                            "shapeScale": theme.get("shape", {}).get("scale", "default"),
                            "density": theme.get("spacing", {}).get("density", "default"),
                            "elevationStyle": elev_style},
              "palette": palette, "modes": {}, "errors": errors}

    for mode in MODES:
        tree = dict(base)
        tree["color"] = sem["color"][mode]
        for k in ("typography", "spacing", "shape", "elevation", "motion", "state"):
            tree[k] = sem[k]
        r = Resolver(tree)
        color = r.value(tree["color"])
        typography = {}
        for role, t in r.value(tree["typography"]).items():
            size = int(math.floor(t["size"] * t_scale + 0.5))
            floor = 1.1 if role.startswith(("display", "headline")) else 1.2  # line-height floor on a 4sp grid
            lh = max(_round_to(t["lineHeight"] * t_scale, 4), int(math.ceil(size * floor / 4)) * 4)
            typography[role] = {"family": fonts[t["family"]], "familyRole": t["family"], "weight": t["weight"],
                                "size": size, "lineHeight": lh, "tracking": t["tracking"]}

        def scale_space(node):
            return {k: scale_space(v) for k, v in node.items()} if isinstance(node, dict) else \
                _round_to(node * density["multiplier"], 2)

        spacing = scale_space(r.value(tree["spacing"]))
        shape = r.value(tree["shape"])
        elevation = r.value(tree["elevation"])
        for lvl in elevation.values():
            if elev_style == "tonal":
                lvl["shadow"] = 0
            elif elev_style == "shadow":
                lvl["surface"] = "surface"
        motion, state = r.value(tree["motion"]), r.value(tree["state"])

        resolved_tree = dict(base, color=color, typography=typography, spacing=spacing, shape=shape,
                             elevation=elevation, motion=motion, state=state)
        r2 = Resolver(resolved_tree)
        components = {}
        for cname, cspec in comp.items():
            if cname.startswith("$"):
                continue
            spec = apply_treatments(cname, cspec, theme.get("components", {}).get(cname, {}), errors)
            spec = _apply_density(spec, density["densityStep"] * 4)
            components[cname] = r2.value(spec)
        for e in r.errors + r2.errors:
            if f"[{mode}] {e}" not in errors:
                errors.append(f"[{mode}] {e}")
        result["modes"][mode] = {"color": color, "components": components}
        if mode == "light":
            result.update(typography=typography, spacing=spacing, shape=shape, elevation=elevation,
                          motion=motion, state=state)
    # errors raised identically in both modes are reported once
    result["errors"] = list(dict.fromkeys(e.replace("[dark] ", "[light] ") if e.replace("[dark] ", "[light] ")
                                          in errors else e for e in errors))
    return result


# --------------------------------------------------------------------------------------------- checks
TEXT_MIN, NON_TEXT_MIN, TARGET_MIN, WCAG_TARGET_MIN = 4.5, 3.0, 48, 24


def contrast_pairs(color: dict) -> list[tuple[str, str, float]]:
    pairs = []
    for r in ["primary", "secondary", "tertiary", "error"] + EXTENDED_ROLES:
        cap = r[0].upper() + r[1:]
        pairs += [(f"on{cap}", r, TEXT_MIN), (f"on{cap}Container", f"{r}Container", TEXT_MIN)]
    pairs.append(("onBackground", "background", TEXT_MIN))
    for s in ["surface", "surfaceDim", "surfaceBright", "surfaceContainerLowest", "surfaceContainerLow",
              "surfaceContainer", "surfaceContainerHigh", "surfaceContainerHighest"]:
        pairs.append(("onSurface", s, TEXT_MIN))
    for s in ["surface", "surfaceVariant", "surfaceContainerHighest"]:
        pairs.append(("onSurfaceVariant", s, TEXT_MIN))
    pairs += [("inverseOnSurface", "inverseSurface", TEXT_MIN), ("inversePrimary", "inverseSurface", TEXT_MIN),
              ("primary", "surface", TEXT_MIN), ("primary", "surfaceContainerLow", TEXT_MIN),
              ("error", "surface", TEXT_MIN),
              ("outline", "surface", NON_TEXT_MIN), ("outline", "surfaceContainerHighest", NON_TEXT_MIN)]
    return [p for p in pairs if p[0] in color and p[1] in color]


def component_pairs(components: dict, color: dict) -> list[tuple[str, str, str, float]]:
    """(label, foreground, background, minimum) for component color pairs (variants + named pairs)."""
    out = []
    surface = color["surface"]
    for cname, spec in components.items():
        for vname, v in (spec.get("variants") or {}).items():
            if isinstance(v, dict) and v.get("content"):
                out.append((f"{cname}.{vname} content/container", v["content"], v.get("container") or surface,
                            TEXT_MIN))
            if isinstance(v, dict) and v.get("selectedContent") and v.get("selectedContainer"):
                out.append((f"{cname}.{vname} selected", v["selectedContent"], v["selectedContainer"], TEXT_MIN))
    nav = components.get("navigationBar", {}).get("colors", {})
    if nav:
        out += [("navigationBar active icon/indicator", nav["activeIcon"], nav["indicator"], NON_TEXT_MIN),
                ("navigationBar inactive label", nav["inactiveLabel"], nav["container"], TEXT_MIN),
                ("navigationBar active label", nav["activeLabel"], nav["container"], TEXT_MIN)]
    sb = components.get("snackbar", {}).get("colors", {})
    if sb:
        out += [("snackbar text", sb["text"], sb["container"], TEXT_MIN),
                ("snackbar action", sb["action"], sb["container"], TEXT_MIN)]
    dlg = components.get("dialog", {}).get("colors", {})
    if dlg:
        out += [("dialog body", dlg["body"], dlg["container"], TEXT_MIN)]
    return out


def check(res: dict) -> tuple[list[str], list[str]]:
    """Return (errors, notes). Errors fail the check."""
    errors = list(res.get("errors", []))
    notes: list[str] = []
    if errors and "modes" not in res:
        return errors, notes
    for mode, data in res["modes"].items():
        color = data["color"]
        for role, h in color.items():
            if not (isinstance(h, str) and HEX.match(h)):
                errors.append(f"[{mode}] color.{role} did not resolve to #RRGGBB ({h!r})")
        valid = {k: v for k, v in color.items() if isinstance(v, str) and HEX.match(v)}
        for fg, bg, minimum in contrast_pairs(valid):
            c = contrast(valid[fg], valid[bg])
            if c < minimum:
                errors.append(f"[{mode}] contrast {fg} on {bg} = {c:.2f} < {minimum}")
        for label, fg, bg, minimum in component_pairs(data["components"], valid):
            if not (HEX.match(str(fg)) and HEX.match(str(bg))):
                continue
            c = contrast(fg, bg)
            if c < minimum:
                errors.append(f"[{mode}] contrast {label} = {c:.2f} < {minimum}")
    comps = res["modes"]["light"]["components"]
    for cname, spec in comps.items():
        tt = spec.get("touchTarget")
        if tt is not None and tt < TARGET_MIN:
            errors.append(f"components.{cname}.touchTarget = {tt} < {TARGET_MIN}")
        for key in ("height", "size", "heightOneLine"):
            v = spec.get(key)
            if tt is not None:
                break  # visual glyph inside an explicit touch target (checkbox, radio, switch)
            if isinstance(v, (int, float)):
                if v < WCAG_TARGET_MIN:
                    errors.append(f"components.{cname}.{key} = {v} < {WCAG_TARGET_MIN} (WCAG 2.5.8)")
                elif v < TARGET_MIN:
                    notes.append(f"components.{cname}.{key} = {v}dp visual; touch target must be expanded to "
                                 f"{TARGET_MIN}dp (Compose: minimumInteractiveComponentSize)")
    for role, t in res["typography"].items():
        ratio = 1.1 if role.startswith(("display", "headline")) else 1.2
        if t["lineHeight"] < t["size"] * ratio:
            errors.append(f"typography.{role} line height {t['lineHeight']} < {ratio} x size {t['size']}")
        if t["size"] < 11:
            errors.append(f"typography.{role} size {t['size']}sp < 11sp minimum")
    return errors, notes


# --------------------------------------------------------------------------------------------- exporters
def _pascal(s: str) -> str:
    return "".join(p[:1].upper() + p[1:] for p in re.split(r"[^A-Za-z0-9]+", s) if p)


def _kc(h: str) -> str:
    return f"Color(0xFF{h[1:].upper()})"


def to_kotlin(res: dict, package: str) -> str:
    tid = res["meta"]["id"]
    p = _pascal(tid)
    L, D = res["modes"]["light"], res["modes"]["dark"]
    lines = [
        f"// GENERATED by tools/design-tokens/dstokens.py from theme '{tid}' v{res['meta']['version']}.",
        "// Do not edit by hand: change the theme JSON and regenerate.",
        f"package {package}", "",
        "import androidx.compose.animation.core.CubicBezierEasing",
        "import androidx.compose.foundation.isSystemInDarkTheme",
        "import androidx.compose.foundation.shape.RoundedCornerShape",
        "import androidx.compose.material3.MaterialTheme",
        "import androidx.compose.material3.Shapes",
        "import androidx.compose.material3.Typography",
        "import androidx.compose.material3.darkColorScheme",
        "import androidx.compose.material3.lightColorScheme",
        "import androidx.compose.runtime.Composable",
        "import androidx.compose.runtime.CompositionLocalProvider",
        "import androidx.compose.runtime.Immutable",
        "import androidx.compose.runtime.staticCompositionLocalOf",
        "import androidx.compose.ui.graphics.Color",
        "import androidx.compose.ui.text.TextStyle",
        "import androidx.compose.ui.text.font.FontFamily",
        "import androidx.compose.ui.text.font.FontWeight",
        "import androidx.compose.ui.unit.Dp",
        "import androidx.compose.ui.unit.dp",
        "import androidx.compose.ui.unit.sp", "",
    ]
    for name, mode, fn in (("Light", L, "lightColorScheme"), ("Dark", D, "darkColorScheme")):
        lines.append(f"internal val {p}{name}Colors = {fn}(")
        lines += [f"    {r} = {_kc(mode['color'][r])}," for r in M3_COLOR_ROLES]
        lines += [")", ""]
    ext_fields = [f"{pre}{r[0].upper() + r[1:]}{suf}" if pre else f"{r}{suf}"
                  for r in EXTENDED_ROLES for pre, suf in (("", ""), ("on", ""), ("", "Container"), ("on", "Container"))]
    lines.append("/** Factory extension roles (not part of Material 3 ColorScheme). */")
    lines.append("@Immutable")
    lines.append("data class ExtendedColors(" + ", ".join(f"val {f}: Color" for f in ext_fields) + ")")
    lines.append("")
    for name, mode in (("Light", L), ("Dark", D)):
        lines.append(f"internal val {p}{name}Extended = ExtendedColors(")
        lines += [f"    {f} = {_kc(mode['color'][f])}," for f in ext_fields]
        lines += [")", ""]
    lines.append("val LocalExtendedColors = staticCompositionLocalOf { " + f"{p}LightExtended" + " }")
    lines.append("")
    weights = {400: "Normal", 500: "Medium", 600: "SemiBold", 700: "Bold"}
    fonts = res["selection"]["fonts"]
    lines.append(f"/** Fonts must be bundled in res/font (offline-first). Theme fonts: brand = \"{fonts['brand']}\", "
                 f"plain = \"{fonts['plain']}\". */")
    lines.append(f"fun {p[0].lower() + p[1:]}Typography(brand: FontFamily, plain: FontFamily) = Typography(")
    for role, t in res["typography"].items():
        fam = "brand" if t["familyRole"] == "brand" else "plain"
        lines.append(f"    {role} = TextStyle(fontFamily = {fam}, fontWeight = FontWeight.{weights[t['weight']]}, "
                     f"fontSize = {t['size']}.sp, lineHeight = {t['lineHeight']}.sp, letterSpacing = {t['tracking']}.sp),")
    lines += [")", ""]
    c = res["shape"]["corner"]
    lines.append(f"internal val {p}Shapes = Shapes(")
    for m3, k in (("extraSmall", "xs"), ("small", "sm"), ("medium", "md"), ("large", "lg"), ("extraLarge", "xl")):
        lines.append(f"    {m3} = RoundedCornerShape({c[k]}.dp),")
    lines += [")", ""]
    sp = res["spacing"]
    flat = [("inset" + k.capitalize(), v) for k, v in sp["inset"].items()] + \
           [("gap" + k.capitalize(), v) for k, v in sp["gap"].items()] + \
           [("screenMargin" + k.capitalize(), v) for k, v in sp["screenMargin"].items()] + [("section", sp["section"])]
    lines.append("@Immutable")
    lines.append("data class Spacing(" + ", ".join(f"val {k}: Dp" for k, _ in flat) + ")")
    lines.append(f"internal val {p}Spacing = Spacing(" + ", ".join(f"{k} = {v}.dp" for k, v in flat) + ")")
    lines.append(f"val LocalSpacing = staticCompositionLocalOf {{ {p}Spacing }}")
    lines.append("")
    lines.append("object Motion {")
    for name, m in res["motion"].items():
        e = ", ".join(f"{x}f" for x in m["easing"])
        lines.append(f"    const val {name}Millis = {m['duration']}")
        lines.append(f"    val {name}Easing = CubicBezierEasing({e})")
    lines += ["}", ""]
    comps = L["components"]
    tr = {k: v.get("treatment", {}) for k, v in comps.items()}
    lines += [
        "/** Component treatments selected by the theme (see foundation/design-system/compose-mapping.md). */",
        "@Immutable",
        "data class ComponentStyle(",
        "    val buttonCorner: Dp, val iconButtonCorner: Dp, val chipCorner: Dp, val cardCorner: Dp,",
        "    val textFieldCorner: Dp, val textFieldStyle: String, val cardStyle: String,",
        "    val listDivider: String, val topAppBarAlignment: String, val navIndicator: String,",
        "    val buttonHeight: Dp, val chipHeight: Dp, val textFieldHeight: Dp, val listItemOneLineHeight: Dp,",
        ")",
        f"internal val {p}ComponentStyle = ComponentStyle(",
        f"    buttonCorner = {comps['button']['corner']}.dp, iconButtonCorner = {comps['iconButton']['corner']}.dp,",
        f"    chipCorner = {comps['chip']['corner']}.dp, cardCorner = {comps['card']['corner']}.dp,",
        f"    textFieldCorner = {comps['textField']['corner']}.dp, textFieldStyle = \"{tr['textField']['style']}\",",
        f"    cardStyle = \"{tr['card']['style']}\", listDivider = \"{tr['listItem']['divider']}\",",
        f"    topAppBarAlignment = \"{tr['topAppBar']['alignment']}\", navIndicator = \"{tr['navigationBar']['indicator']}\",",
        f"    buttonHeight = {comps['button']['height']}.dp, chipHeight = {comps['chip']['height']}.dp,",
        f"    textFieldHeight = {comps['textField']['height']}.dp, listItemOneLineHeight = {comps['listItem']['heightOneLine']}.dp,",
        ")",
        f"val LocalComponentStyle = staticCompositionLocalOf {{ {p}ComponentStyle }}", "",
        "@Composable",
        f"fun {p}Theme(",
        "    brand: FontFamily,",
        "    plain: FontFamily,",
        "    darkTheme: Boolean = isSystemInDarkTheme(),",
        "    content: @Composable () -> Unit,",
        ") {",
        "    CompositionLocalProvider(",
        f"        LocalExtendedColors provides if (darkTheme) {p}DarkExtended else {p}LightExtended,",
        f"        LocalSpacing provides {p}Spacing,",
        f"        LocalComponentStyle provides {p}ComponentStyle,",
        "    ) {",
        "        MaterialTheme(",
        f"            colorScheme = if (darkTheme) {p}DarkColors else {p}LightColors,",
        f"            typography = {p[0].lower() + p[1:]}Typography(brand, plain),",
        f"            shapes = {p}Shapes,",
        "            content = content,",
        "        )",
        "    }",
        "}", "",
    ]
    return "\n".join(lines)


def to_figma(res: dict, sem: dict) -> dict:
    """Variables payload: palette tones actually used, light/dark color collections aliasing them, layout floats."""
    used: dict[str, str] = {}
    color_cols = []
    for mode in MODES:
        variables = []
        for role, raw in sem["color"][mode].items():
            m = REF.match(raw) if isinstance(raw, str) else None
            alias = None
            if m and m.group(1).startswith("palette."):
                _, prole, tone = m.group(1).split(".")
                alias = f"{prole}/{tone}"
                used[alias] = res["palette"][prole][tone]
            variables.append({"name": role, "type": "COLOR", "value": res["modes"][mode]["color"][role],
                              "alias": alias})
        color_cols.append({"name": f"Color · {mode.capitalize()}", "mode": mode.capitalize(), "variables": variables})
    palette = {"name": "Palette", "mode": "Value",
               "variables": [{"name": k, "type": "COLOR", "value": used[k]}
                             for k in sorted(used, key=lambda s: (s.split("/")[0], int(s.split("/")[1])))]}
    layout = []
    for k, v in res["shape"]["corner"].items():
        layout.append({"name": f"corner/{k}", "type": "FLOAT", "value": v})

    def flat(prefix, node):
        for k, v in node.items():
            if isinstance(v, dict):
                yield from flat(f"{prefix}/{k}", v)
            else:
                yield f"{prefix}/{k}", v

    for name, v in flat("spacing", res["spacing"]):
        layout.append({"name": name, "type": "FLOAT", "value": v})
    layout.append({"name": "size/touchTarget", "type": "FLOAT", "value": 48})
    comps = res["modes"]["light"]["components"]
    for cname, keys in (("button", ["height", "corner"]), ("iconButton", ["size", "corner"]),
                        ("textField", ["height", "corner"]), ("chip", ["height", "corner"]), ("card", ["corner"]),
                        ("listItem", ["heightOneLine", "heightTwoLine"])):
        for k in keys:
            layout.append({"name": f"component/{cname}/{k}", "type": "FLOAT", "value": comps[cname][k]})
    styles = []
    for role, t in res["typography"].items():
        group = re.match(r"[a-z]+", role).group(0).capitalize()
        styles.append({"name": f"{group}/{role[len(group):]}", "role": role, "family": t["family"],
                       "weight": t["weight"], "size": t["size"], "lineHeight": t["lineHeight"],
                       "letterSpacing": t["tracking"]})
    return {"theme": res["meta"]["id"], "version": res["meta"]["version"],
            "collections": [palette] + color_cols + [{"name": "Layout", "mode": "Value", "variables": layout}],
            "textStyles": styles, "treatments": {k: v.get("treatment", {}) for k, v in comps.items()}}


# --------------------------------------------------------------------------------------------- CLI
def figma_script(payload: dict) -> str:
    """figma-apply.js with a compact payload (Palette first so color roles can alias it)."""
    mini = {"collections": [{"n": c["name"], "v": [[v["name"], v["type"][0], v["value"], v.get("alias")]
                                                    for v in c["variables"]]} for c in payload["collections"]],
            "t": [[t["name"], t["family"], t["weight"], t["size"], t["lineHeight"], t["letterSpacing"]]
                  for t in payload["textStyles"]]}
    js = (Path(__file__).resolve().parent / "figma-apply.js").read_text(encoding="utf-8")
    return js.replace("__PAYLOAD__", json.dumps(mini, separators=(",", ":"), ensure_ascii=False))


def _dump(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def _write_or_print(text: str, out: str | None) -> None:
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
        print(f"wrote {out}")
    else:
        sys.stdout.write(text)


def shipped_themes(themes_dir: Path = THEMES) -> list[str]:
    return sorted(p.stem for p in themes_dir.glob("*.json"))


def build_outputs(themes_dir: Path = THEMES, tokens_dir: Path = TOKENS) -> dict[str, str]:
    _, sem, _ = load_sources(tokens_dir)
    files = {}
    for tid in shipped_themes(themes_dir):
        res = resolve(tid, tokens_dir, themes_dir)
        errs, _ = check(res)
        if errs:
            raise TokenError(f"theme '{tid}' fails check:\n  " + "\n  ".join(errs))
        res.pop("errors", None)
        files[f"{tid}.resolved.json"] = _dump(res)
        files[f"{tid}.figma.json"] = _dump(to_figma(res, sem))
        files[f"kotlin/{_pascal(tid)}Theme.kt"] = to_kotlin(res, "dev.aifactory.designsystem.theme")
    return files


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="dstokens", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("resolve", "kotlin", "figma", "figma-script"):
        s = sub.add_parser(name)
        s.add_argument("--theme", required=True)
        s.add_argument("--out")
        if name == "kotlin":
            s.add_argument("--package", required=True)
    s = sub.add_parser("check")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--theme")
    g.add_argument("--all", action="store_true")
    s.add_argument("--verbose", action="store_true", help="also print notes")
    s = sub.add_parser("build")
    s.add_argument("--check", action="store_true", help="verify tokens/build is up to date instead of writing")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "resolve":
            _write_or_print(_dump(resolve(a.theme)), a.out)
        elif a.cmd == "kotlin":
            res = resolve(a.theme)
            errs, _ = check(res)
            if errs:
                print("\n".join(errs), file=sys.stderr)
                return 1
            _write_or_print(to_kotlin(res, a.package), a.out)
        elif a.cmd in ("figma", "figma-script"):
            res = resolve(a.theme)
            errs, _ = check(res)
            if errs:
                print("\n".join(errs), file=sys.stderr)
                return 1
            payload = to_figma(res, load_sources()[1])
            _write_or_print(_dump(payload) if a.cmd == "figma" else figma_script(payload), a.out)
        elif a.cmd == "check":
            failed = 0
            for tid in (shipped_themes() if a.all else [a.theme]):
                errs, notes = check(resolve(tid))
                print(f"{tid}: {'FAIL' if errs else 'ok'} ({len(errs)} errors, {len(notes)} notes)")
                for e in errs:
                    print(f"  ERROR {e}")
                for n in notes if a.verbose else []:
                    print(f"  note  {n}")
                failed += bool(errs)
            return 1 if failed else 0
        elif a.cmd == "build":
            files = build_outputs()
            if a.check:
                stale = [n for n, t in files.items()
                         if not (BUILD / n).exists() or (BUILD / n).read_text(encoding="utf-8") != t]
                for n in stale:
                    print(f"stale: tokens/build/{n}")
                print("build up to date" if not stale else "run: tools/design-tokens/dstokens.py build")
                return 1 if stale else 0
            for n, t in files.items():
                (BUILD / n).parent.mkdir(parents=True, exist_ok=True)
                (BUILD / n).write_text(t, encoding="utf-8")
                print(f"wrote tokens/build/{n}")
    except TokenError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
