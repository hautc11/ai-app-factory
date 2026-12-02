"""Unit tests for devicekit. No device needed: ADB is replaced by a scripted fake runner.

Run: python3 -m unittest discover -s tools/adb/tests -v
"""
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from devicekit import adb as adbmod  # noqa: E402
from devicekit.adb import (Adb, AdbTimeout, AuthorizationRequired, DeviceUnavailable, InvalidArgument,  # noqa: E402
                           NotStable, PackageNotFound, Result, TargetMismatch, ElementNotFound, remote_command)
from devicekit.cli import run  # noqa: E402
from devicekit.device import (Device, encode_input_text, parse_devices, parse_foreground,  # noqa: E402
                              parse_package_dump)
from devicekit.guard import (Target, enforce_target, require_authorization_record,  # noqa: E402
                             require_confirmation)
from devicekit.session import Session  # noqa: E402
from devicekit.ui import find_elements, parse_hierarchy, resolve_point, wait_until_stable  # noqa: E402

SERIAL, PKG = "emulator-5554", "com.example.app"
PNG = b"\x89PNG\r\n\x1a\nfake"
UI_XML = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?><hierarchy rotation="0">
<node index="0" text="" resource-id="" class="android.widget.FrameLayout" package="com.example.app" content-desc="" clickable="false" enabled="true" bounds="[0,0][1080,2400]">
<node index="0" text="Add item" resource-id="com.example.app:id/add" class="android.widget.Button" package="com.example.app" content-desc="" clickable="true" enabled="true" bounds="[100,200][300,300]" />
<node index="1" text="Item" resource-id="com.example.app:id/row" class="android.widget.TextView" package="com.example.app" content-desc="" clickable="true" enabled="true" bounds="[0,400][1080,500]" />
<node index="2" text="Item" resource-id="com.example.app:id/row" class="android.widget.TextView" package="com.example.app" content-desc="" clickable="true" enabled="true" bounds="[0,500][1080,600]" />
<node index="3" text="" resource-id="com.example.app:id/fab" class="android.widget.ImageButton" package="com.example.app" content-desc="Create" clickable="true" enabled="true" bounds="[900,2100][1040,2240]" />
<node index="4" text="Hidden" resource-id="com.example.app:id/hidden" class="android.view.View" package="com.example.app" content-desc="" clickable="false" enabled="true" bounds="[0,0][0,0]" />
</node></hierarchy>"""
DEVICES = f"List of devices attached\n{SERIAL}          device product:sdk model:Pixel_9a device:emu64a transport_id:4\nR58N123 unauthorized usb:1-1 transport_id:5\n"
ACTIVITIES = f"  topResumedActivity=ActivityRecord{{abc u0 {PKG}/.MainActivity t12}}\n"


class FakeRunner:
    """Scripted adb: maps the device-side command (or adb subcommand) to a Result. Records every call."""

    def __init__(self, foreground=PKG, installed=(PKG,), ui=UI_XML):
        self.calls, self.foreground, self.installed, self.ui = [], foreground, set(installed), ui

    def __call__(self, args, timeout):
        assert isinstance(args, list) and all(isinstance(a, str) for a in args), "argument arrays only"
        self.calls.append((list(args), timeout))
        a = args[1:]
        if a[:2] == ["devices", "-l"]:
            return self.ok(DEVICES)
        assert a[0] == "-s", f"device command without -s: {a}"
        kind = a[2]
        if kind in ("shell", "exec-out"):
            remote = shlex.split(a[3])
            return self.remote(remote)
        if kind == "pull":
            return self.ok("1 file pulled")
        if kind == "uninstall":
            return self.ok("Success")
        raise AssertionError(f"unexpected {a}")

    def remote(self, r):
        if r[:2] == ["pm", "path"]:
            return self.ok(f"package:/data/app/{r[2]}/base.apk\n") if r[2] in self.installed else self.fail("")
        if r[:2] == ["wm", "size"]:
            return self.ok("Physical size: 1080x2400\n")
        if r[:2] == ["wm", "density"]:
            return self.ok("Physical density: 420\n")
        if r == ["getprop"]:
            return self.ok("[ro.product.model]: [Pixel 9a]\n[ro.build.version.sdk]: [35]\n[ro.kernel.qemu]: [1]\n")
        if r[:3] == ["dumpsys", "activity", "activities"]:
            fg = f"  topResumedActivity=ActivityRecord{{abc u0 {self.foreground}/.Main t1}}\n" if self.foreground else ""
            return self.ok(fg)
        if r[:2] == ["dumpsys", "window"]:
            return self.ok("")
        if r[:2] == ["dumpsys", "package"]:
            return self.ok("    versionCode=42 minSdk=24 targetSdk=35\n    versionName=1.2.3\n    requested permissions:\n      android.permission.CAMERA\n      android.permission.INTERNET: granted=true\n    firstInstallTime=2026-01-01 10:00:00\n")
        if r[:3] == ["cmd", "package", "resolve-activity"]:
            return self.ok(f"priority=0 preferredOrder=0\n{PKG}/.MainActivity\n")
        if r[:2] == ["am", "start"]:
            return self.ok("Status: ok\nLaunchState: COLD\n")
        if r[:2] == ["am", "force-stop"] or r[0] in ("input", "rm"):
            return self.ok("")
        if r[:2] == ["uiautomator", "dump"]:
            return self.ok("UI hierchary dumped to: /sdcard/devicekit_ui.xml\n")
        if r[0] == "cat":
            return self.ok(self.ui)
        if r[:2] == ["screencap", "-p"]:
            return Result([], 0, PNG, b"", 1)
        if r[:2] == ["pm", "clear"]:
            return self.ok("Success")
        raise AssertionError(f"unexpected remote command {r}")

    @staticmethod
    def ok(text):
        return Result([], 0, text.encode(), b"", 1)

    @staticmethod
    def fail(text):
        return Result([], 1, text.encode(), b"error", 1)

    def remote_calls(self):
        return [shlex.split(c[0][4]) for c in self.calls if len(c[0]) > 4 and c[0][3] in ("shell", "exec-out")]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def make(runner=None):
    runner = runner or FakeRunner()
    return Adb(runner=runner), runner


class ParsingTests(unittest.TestCase):
    def test_parse_devices(self):
        d = parse_devices(DEVICES)
        self.assertEqual([(x.serial, x.state) for x in d], [(SERIAL, "device"), ("R58N123", "unauthorized")])
        self.assertEqual(d[0].props["model"], "Pixel_9a")

    def test_parse_foreground_variants(self):
        self.assertEqual(parse_foreground(ACTIVITIES), (PKG, f"{PKG}.MainActivity"))
        self.assertEqual(parse_foreground("mCurrentFocus=Window{1f u0 com.a.b/com.a.b.X}"), ("com.a.b", "com.a.b.X"))
        self.assertIsNone(parse_foreground("nothing"))

    def test_parse_package_dump(self):
        info = parse_package_dump(FakeRunner().remote(["dumpsys", "package", PKG]).text, PKG)
        self.assertEqual((info["versionName"], info["versionCode"], info["targetSdk"]), ("1.2.3", "42", "35"))
        self.assertEqual(info["requestedPermissions"], ["android.permission.CAMERA", "android.permission.INTERNET"])

    def test_remote_command_quotes_injection(self):
        cmd = remote_command("input", "text", "a;rm -rf /sdcard")
        self.assertEqual(shlex.split(cmd), ["input", "text", "a;rm -rf /sdcard"])

    def test_encode_input_text(self):
        self.assertEqual(encode_input_text("hello world"), "hello%sworld")
        for bad in ("", "tiếng việt", "a\nb", "100%s"):
            with self.assertRaises(InvalidArgument):
                encode_input_text(bad)


class UiTests(unittest.TestCase):
    def setUp(self):
        self.els = parse_hierarchy(UI_XML)

    def test_find_by_id_text_desc(self):
        self.assertEqual(find_elements(self.els, resource_id="add")[0].center, (200, 250))
        self.assertEqual(find_elements(self.els, resource_id="com.example.app:id/add")[0].text, "Add item")
        self.assertEqual(find_elements(self.els, desc="Create")[0].center, (970, 2170))
        self.assertEqual(len(find_elements(self.els, text="item", contains=True)), 3)
        self.assertEqual(find_elements(self.els, text="Hidden"), [], "zero-size nodes are not visible")

    def test_resolve_ambiguous_requires_index(self):
        with self.assertRaises(InvalidArgument):
            resolve_point(self.els, text="Item")
        pt, how = resolve_point(self.els, text="Item", index=1)
        self.assertEqual((pt, how["resolved_by"], how["matches"]), ((540, 550), "element", 2))

    def test_coordinate_fallback(self):
        pt, how = resolve_point(self.els, resource_id="missing", fallback=(10, 20))
        self.assertEqual((pt, how["resolved_by"]), ((10, 20), "coordinate_fallback"))
        with self.assertRaises(ElementNotFound):
            resolve_point(self.els, resource_id="missing")

    def test_invalid_xml(self):
        with self.assertRaises(InvalidArgument):
            parse_hierarchy("<not-xml")


class StabilityTests(unittest.TestCase):
    def fake_clock(self):
        t = {"now": 0.0}
        return (lambda: t["now"]), (lambda s: t.__setitem__("now", t["now"] + s)), t

    def test_becomes_stable(self):
        clock, sleep, _ = self.fake_clock()
        seq = iter(["a", "b", "c", "c"])
        r = wait_until_stable(lambda: next(seq), interval=0.5, stable_samples=2, timeout=10, clock=clock, sleep=sleep)
        self.assertTrue(r["stable"])
        self.assertEqual(r["samples"], 4)

    def test_times_out_bounded(self):
        clock, sleep, t = self.fake_clock()
        counter = iter(range(10 ** 6))
        with self.assertRaises(NotStable):
            wait_until_stable(lambda: str(next(counter)), interval=0.5, timeout=3, clock=clock, sleep=sleep)
        self.assertLessEqual(t["now"], 3.5)

    def test_rejects_bad_limits(self):
        with self.assertRaises(InvalidArgument):
            wait_until_stable(lambda: "x", stable_samples=1)


class DeviceTests(unittest.TestCase):
    def test_serial_required(self):
        adb, _ = make()
        with self.assertRaises(InvalidArgument):
            Device(adb, "")

    def test_availability(self):
        adb, _ = make()
        Device(adb, SERIAL).ensure_available()
        with self.assertRaises(DeviceUnavailable) as c:
            Device(adb, "R58N123").ensure_available()
        self.assertIn("unauthorized", str(c.exception))
        with self.assertRaises(DeviceUnavailable):
            Device(adb, "nope").ensure_available()

    def test_package_validation(self):
        adb, _ = make()
        with self.assertRaises(PackageNotFound):
            Device(adb, SERIAL).ensure_package("com.other.app")
        with self.assertRaises(InvalidArgument):
            Device(adb, SERIAL).ensure_package("bad;pkg")

    def test_every_device_call_uses_explicit_serial(self):
        adb, r = make()
        d = Device(adb, SERIAL)
        d.metadata(); d.app_metadata(PKG); d.tap(10, 10); d.key("back"); d.screenshot(); d.ui_dump()
        for args, timeout in r.calls:
            if args[1] != "devices":
                self.assertEqual(args[1:3], ["-s", SERIAL])
            self.assertGreater(timeout, 0)

    def test_tap_bounds_and_launch_component(self):
        adb, r = make()
        d = Device(adb, SERIAL)
        with self.assertRaises(InvalidArgument):
            d.tap(5000, 10)
        out = d.launch(PKG)
        self.assertEqual(out["component"], f"{PKG}/.MainActivity")
        with self.assertRaises(TargetMismatch):
            d.launch(PKG, "com.evil/.X")

    def test_foreground_guard(self):
        adb, _ = make(FakeRunner(foreground="com.android.launcher"))
        with self.assertRaises(TargetMismatch):
            Device(adb, SERIAL).ensure_foreground(PKG)

    def test_screenshot_must_be_png(self):
        r = FakeRunner()
        orig = r.remote
        r.remote = lambda c: Result([], 0, b"", b"", 1) if c[:1] == ["screencap"] else orig(c)
        with self.assertRaises(adbmod.AdbCommandFailed):
            Device(Adb(runner=r), SERIAL).screenshot()


class RunnerTests(unittest.TestCase):
    def test_subprocess_runner_no_shell_and_timeout(self):
        with mock.patch("subprocess.run") as m:
            m.return_value = subprocess.CompletedProcess(["adb"], 0, b"ok", b"")
            adbmod.subprocess_runner(["adb", "devices"], 5)
            kwargs = m.call_args.kwargs
            self.assertFalse(kwargs["shell"])
            self.assertEqual(kwargs["timeout"], 5)
        with mock.patch("subprocess.run", side_effect=subprocess.TimeoutExpired("adb", 5)):
            with self.assertRaises(AdbTimeout):
                adbmod.subprocess_runner(["adb", "devices"], 5)


class GuardTests(unittest.TestCase):
    def test_target_lock(self):
        t = Target(SERIAL, PKG)
        enforce_target(t, SERIAL, PKG)
        with self.assertRaises(TargetMismatch):
            enforce_target(t, "other", PKG)
        with self.assertRaises(TargetMismatch):
            enforce_target(t, SERIAL, "com.other.app")

    def test_confirmation_token(self):
        with self.assertRaises(AuthorizationRequired):
            require_confirmation("clear-data", SERIAL, PKG, None)
        with self.assertRaises(AuthorizationRequired):
            require_confirmation("clear-data", SERIAL, PKG, f"clear-data:other:{PKG}")
        require_confirmation("clear-data", SERIAL, PKG, f"clear-data:{SERIAL}:{PKG}")

    def test_authorization_record(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "authorization.md")
            with open(p, "w") as f:
                f.write("| Activity | Authorized (yes/no) | Notes |\n|---|---|---|\n| APK extraction from device | no | |\n")
            with self.assertRaises(AuthorizationRequired):
                require_authorization_record("pull-apk", p)
            with open(p, "w") as f:
                f.write("| APK extraction from device | yes | basis X |\n")
            require_authorization_record("pull-apk", p)
            with self.assertRaises(AuthorizationRequired):
                require_authorization_record("pull-apk", None)


class SessionTests(unittest.TestCase):
    def test_observe_writes_evidence_and_previous_action(self):
        adb, _ = make()
        with tempfile.TemporaryDirectory() as d:
            s = Session(d, SERIAL, PKG)
            s.log("tap", {"x": 1, "y": 2}, status="ok")
            obs = s.observe(Device(adb, SERIAL), label="home", stable_timeout=2, interval=0)
            for f in ("screenshot.png", "ui.xml", "meta.json"):
                self.assertTrue(os.path.exists(os.path.join(obs["dir"], f)), f)
            meta = json.loads(read(os.path.join(obs["dir"], "meta.json")))
            self.assertEqual(meta["previous_action"]["action"], "tap")
            self.assertEqual(meta["foreground"]["package"], PKG)
            self.assertTrue(meta["stability"]["stable"])
            self.assertTrue(os.path.basename(obs["dir"]).startswith("0001_"))
            self.assertTrue(os.path.basename(s.next_observation_dir()).startswith("0002_"))

    def test_session_bound_to_target(self):
        with tempfile.TemporaryDirectory() as d:
            Session(d, SERIAL, PKG)
            with self.assertRaises(TargetMismatch):
                Session(d, "other", PKG)
            with self.assertRaises(TargetMismatch):
                Session(d, SERIAL, "com.other.app")


class CliTests(unittest.TestCase):
    def cli(self, argv, runner=None):
        runner = runner or FakeRunner()
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            code = run(argv + ["--session", d], adb_factory=lambda **kw: Adb(runner=runner, **kw), out=out, err=err)
            log = read(os.path.join(d, "actions.jsonl")) if os.path.exists(os.path.join(d, "actions.jsonl")) else ""
        return code, out.getvalue(), err.getvalue(), log, runner

    def test_help(self):
        with self.assertRaises(SystemExit) as c, mock.patch("sys.stdout", new_callable=io.StringIO) as o:
            run(["--help"])
        self.assertEqual(c.exception.code, 0)
        self.assertIn("observe", o.getvalue())

    def test_missing_serial(self):
        code, _, err, _, _ = self.cli(["device-info"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(err)["error"]["code"], "INVALID_ARGUMENT")

    def test_tap_by_text_is_logged(self):
        code, out, _, log, r = self.cli(["tap", "-s", SERIAL, "-p", PKG, "--text", "Add item"])
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["result"]["resolved_by"], "element")
        self.assertIn(["input", "tap", "200", "250"], r.remote_calls())
        rec = json.loads(log.strip().splitlines()[-1])
        self.assertEqual((rec["action"], rec["status"], rec["serial"]), ("tap", "ok", SERIAL))

    def test_input_refused_when_other_app_foreground(self):
        code, _, err, log, r = self.cli(["back", "-s", SERIAL, "-p", PKG], FakeRunner(foreground="com.android.launcher"))
        self.assertEqual(code, 4)
        self.assertNotIn(["input", "keyevent", "KEYCODE_BACK"], r.remote_calls())
        self.assertEqual(json.loads(log.strip())["status"], "error")

    def test_destructive_requires_confirmation(self):
        code, _, err, _, r = self.cli(["clear-data", "-s", SERIAL, "-p", PKG])
        self.assertEqual(code, 5)
        self.assertNotIn(["pm", "clear", PKG], r.remote_calls())
        code, *_ , r = self.cli(["clear-data", "-s", SERIAL, "-p", PKG, "--confirm", f"clear-data:{SERIAL}:{PKG}"])
        self.assertEqual(code, 0)
        self.assertIn(["pm", "clear", PKG], r.remote_calls())

    def test_pull_apk_needs_authorization_record(self):
        code, _, err, _, r = self.cli(["pull-apk", "-s", SERIAL, "-p", PKG, "--dest", "/tmp/x",
                                       "--confirm", f"pull-apk:{SERIAL}:{PKG}"])
        self.assertEqual(code, 5)
        self.assertFalse(any(c[0][3] == "pull" for c in r.calls if len(c[0]) > 3))

    def test_target_lock_refuses_other_device(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"serial": "emulator-9999", "package": PKG}, f)
        try:
            code, _, err, _, r = self.cli(["device-info", "-s", SERIAL, "--target", f.name])
            self.assertEqual(code, 4)
            self.assertEqual(len(r.calls), 0, "nothing may run before the target check")
        finally:
            os.unlink(f.name)

    def test_unknown_package_rejected(self):
        code, _, err, _, _ = self.cli(["launch", "-s", SERIAL, "-p", "com.not.installed"])
        self.assertEqual(code, 4)

    def test_text_is_injection_safe(self):
        code, *_ , r = self.cli(["text", "-s", SERIAL, "-p", PKG, "--value", "a;reboot"])
        self.assertEqual(code, 0)
        self.assertIn(["input", "text", "a;reboot"], r.remote_calls())


if __name__ == "__main__":
    unittest.main()
