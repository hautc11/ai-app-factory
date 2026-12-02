"""Unit tests for dstokens (stdlib unittest). Run: python3 -m unittest discover -s tools/design-tokens/tests -v"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dstokens as ds  # noqa: E402


class ColorMath(unittest.TestCase):
    def test_contrast_extremes(self):
        self.assertAlmostEqual(ds.contrast("#000000", "#FFFFFF"), 21.0, places=2)
        self.assertAlmostEqual(ds.contrast("#777777", "#777777"), 1.0)

    def test_tone_is_lightness(self):
        for seed in ("#2E5AAC", "#B26A00", "#0F7A6C"):
            _, c, h = ds.rgb_to_lch(ds.hex_to_rgb(seed))
            for tone in (10, 40, 90):
                L, _, _ = ds.rgb_to_lch(ds.hex_to_rgb(ds.tone_color(h, c, tone)))
                self.assertAlmostEqual(L, tone, delta=0.7, msg=f"{seed} tone {tone}")

    def test_tone_endpoints_and_gamut(self):
        self.assertEqual(ds.tone_color(120, 80, 0), "#000000")
        self.assertEqual(ds.tone_color(120, 80, 100), "#FFFFFF")
        self.assertRegex(ds.tone_color(300, 200, 50), r"^#[0-9A-F]{6}$")

    def test_invalid_hex(self):
        with self.assertRaises(ds.TokenError):
            ds.hex_to_rgb("blue")


class ResolverTests(unittest.TestCase):
    def test_reference_and_value_unwrap(self):
        r = ds.Resolver({"a": {"$value": 4}, "b": "{a}", "c": {"d": "{b}", "$description": "x"}})
        self.assertEqual(r.value("{c}"), {"d": 4})
        self.assertEqual(r.errors, [])

    def test_unresolved(self):
        r = ds.Resolver({"a": "{missing.path}"})
        self.assertIsNone(r.value("{a}"))
        self.assertTrue(any("unresolved reference {missing.path}" in e for e in r.errors))

    def test_cycle(self):
        r = ds.Resolver({"a": "{b}", "b": "{a}"})
        r.value("{a}")
        self.assertTrue(any("reference cycle" in e for e in r.errors))


class ThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.default = ds.resolve("factory-default")
        cls.alt = ds.resolve("sample-alt")

    def test_shipped_themes_pass_check(self):
        for res in (self.default, self.alt):
            errors, _ = ds.check(res)
            self.assertEqual(errors, [], res["meta"]["id"])

    def test_extends_inherits_unset_values(self):
        self.assertEqual(self.alt["selection"]["seeds"]["error"], "#BA2B2B")
        self.assertEqual(self.alt["selection"]["seeds"]["primary"], "#0F7A6C")
        self.assertEqual(self.alt["meta"]["id"], "sample-alt")

    def test_retheme_without_forking_components(self):
        d, a = self.default["modes"]["light"]["components"], self.alt["modes"]["light"]["components"]
        self.assertEqual((d["button"]["corner"], a["button"]["corner"]), (12, 999))      # rounded -> pill
        self.assertEqual((d["card"]["variant"], a["card"]["variant"]), ("filled", "outlined"))
        self.assertEqual(a["card"]["corner"], 2)                                         # sharp scale xs
        self.assertEqual((d["button"]["height"], a["button"]["height"]), (40, 36))       # compact density
        self.assertEqual(a["topAppBar"]["treatment"]["alignment"], "center")
        self.assertNotEqual(d["button"]["variants"]["filled"]["container"],
                            a["button"]["variants"]["filled"]["container"])

    def test_typography_scale_and_fonts(self):
        self.assertEqual(self.default["typography"]["bodyLarge"]["size"], 16)
        self.assertEqual(self.alt["typography"]["bodyLarge"]["size"], 17)
        self.assertEqual(self.alt["typography"]["displayLarge"]["family"], "DM Serif Display")
        self.assertEqual(self.alt["typography"]["bodyLarge"]["family"], "DM Sans")

    def test_spacing_density(self):
        self.assertEqual(self.default["spacing"]["inset"]["md"], 16)
        self.assertEqual(self.alt["spacing"]["inset"]["md"], 14)

    def test_override_applied(self):
        self.assertEqual(self.alt["modes"]["light"]["color"]["surface"], self.alt["palette"]["neutral"]["99"])

    def test_elevation_style(self):
        self.assertEqual(self.alt["elevation"]["level1"]["shadow"], 0)          # tonal
        self.assertEqual(self.default["elevation"]["level1"]["shadow"], 1)      # tonalShadow

    def test_every_m3_role_resolved_in_both_modes(self):
        for mode in ds.MODES:
            color = self.default["modes"][mode]["color"]
            for role in ds.M3_COLOR_ROLES + ds.EXTENDED_ROLES:
                self.assertRegex(color[role], r"^#[0-9A-F]{6}$", f"{mode}.{role}")


class InvalidThemes(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copy(ds.THEMES / "factory-default.json", self.tmp / "factory-default.json")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _theme(self, body: dict) -> str:
        data = {"meta": {"id": "t", "name": "T", "version": 1}, "extends": "factory-default"}
        data.update(body)
        p = self.tmp / "t.json"
        p.write_text(json.dumps(data))
        return str(p)

    def _errors(self, body):
        return ds.check(ds.resolve(self._theme(body), themes_dir=self.tmp))[0]

    def test_low_contrast_override_fails(self):
        errs = self._errors({"overrides": {"color.light.onSurface": "{palette.neutral.80}"}})
        self.assertTrue(any("contrast onSurface on surface" in e for e in errs), errs)

    def test_unknown_treatment_option(self):
        errs = self._errors({"components": {"button": {"shape": "blob"}}})
        self.assertTrue(any("components.button.shape = 'blob'" in e for e in errs), errs)

    def test_unknown_component_and_scale(self):
        errs = self._errors({"components": {"carousel": {}}, "shape": {"scale": "wobbly"}})
        self.assertTrue(any("components.carousel" in e for e in errs), errs)
        self.assertTrue(any("shape.scale = 'wobbly'" in e for e in errs), errs)

    def test_bad_seed_and_override_key(self):
        errs = self._errors({"color": {"seeds": {"primary": "red"}}})
        self.assertTrue(any("color.seeds.primary" in e for e in errs), errs)
        errs = self._errors({"overrides": {"color.light.nope": "#000000"}})
        self.assertTrue(any("overrides key 'color.light.nope'" in e for e in errs), errs)

    def test_extends_cycle(self):
        (self.tmp / "a.json").write_text(json.dumps({"meta": {"id": "a"}, "extends": "b"}))
        (self.tmp / "b.json").write_text(json.dumps({"meta": {"id": "b"}, "extends": "a"}))
        with self.assertRaises(ds.TokenError):
            ds.load_theme("a", self.tmp)


class Exporters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = ds.resolve("factory-default")
        cls.sem = ds.load_sources()[1]

    def test_kotlin(self):
        kt = ds.to_kotlin(self.res, "com.example.theme")
        self.assertIn("package com.example.theme", kt)
        self.assertIn("lightColorScheme(", kt)
        self.assertIn(f"primary = Color(0xFF{self.res['modes']['light']['color']['primary'][1:]})", kt)
        self.assertIn("fun FactoryDefaultTheme(", kt)
        for role in ds.M3_COLOR_ROLES:
            self.assertIn(f"    {role} = Color(0xFF", kt)

    def test_figma_payload(self):
        payload = ds.to_figma(self.res, self.sem)
        names = [c["name"] for c in payload["collections"]]
        self.assertEqual(names, ["Palette", "Color · Light", "Color · Dark", "Layout"])
        light = {v["name"]: v for v in payload["collections"][1]["variables"]}
        self.assertEqual(light["primary"]["alias"], "primary/40")
        palette = {v["name"] for v in payload["collections"][0]["variables"]}
        for col in payload["collections"][1:3]:
            for v in col["variables"]:
                self.assertIn(v["alias"], palette)
        self.assertEqual(len(payload["textStyles"]), 15)

    def test_build_snapshots_up_to_date(self):
        for name, text in ds.build_outputs().items():
            path = ds.BUILD / name
            self.assertTrue(path.exists(), f"missing {path}; run dstokens.py build")
            self.assertEqual(path.read_text(encoding="utf-8"), text, f"stale {path}; run dstokens.py build")


if __name__ == "__main__":
    unittest.main()
