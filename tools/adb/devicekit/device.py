"""Device and application operations for one explicitly selected device."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .adb import (Adb, AdbCommandFailed, DeviceUnavailable, InvalidArgument, PackageNotFound,
                  TargetMismatch)

PACKAGE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$")
KEYCODES = {"back": "KEYCODE_BACK", "home": "KEYCODE_HOME", "enter": "KEYCODE_ENTER",
            "app_switch": "KEYCODE_APP_SWITCH", "del": "KEYCODE_DEL"}
UI_DUMP_PATH = "/sdcard/devicekit_ui.xml"


@dataclass
class DeviceEntry:
    serial: str
    state: str
    props: Dict[str, str]

    def to_dict(self):
        return {"serial": self.serial, "state": self.state, **self.props}


def parse_devices(text: str) -> List[DeviceEntry]:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices") or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        props = dict(p.split(":", 1) for p in parts[2:] if ":" in p)
        out.append(DeviceEntry(parts[0], parts[1], props))
    return out


def list_devices(adb: Adb) -> List[DeviceEntry]:
    return parse_devices(adb.run(["devices", "-l"]).text)


def validate_package_name(package: str) -> str:
    if not package or not PACKAGE_RE.match(package):
        raise InvalidArgument(f"invalid package name: {package!r}")
    return package


def parse_getprop(text: str) -> Dict[str, str]:
    return dict(re.findall(r"^\[([^\]]+)\]: \[([^\]]*)\]", text, re.M))


def parse_package_dump(text: str, package: str) -> Dict:
    def first(pattern):
        m = re.search(pattern, text, re.M)
        return m.group(1).strip() if m else None
    perms_block = re.search(r"requested permissions:\n((?:\s{6,}.*\n)+)", text)
    perms = sorted({p.strip().split(":")[0] for p in perms_block.group(1).splitlines()}) if perms_block else []
    return {
        "package": package,
        "versionName": first(r"versionName=(\S+)"),
        "versionCode": first(r"versionCode=(\d+)"),
        "minSdk": first(r"minSdk=(\d+)"),
        "targetSdk": first(r"targetSdk=(\d+)"),
        "firstInstallTime": first(r"firstInstallTime=(.+)$"),
        "lastUpdateTime": first(r"lastUpdateTime=(.+)$"),
        "installerPackageName": first(r"installerPackageName=(\S+)"),
        "requestedPermissions": perms,
    }


_ACTIVITY_PATTERNS = [
    r"topResumedActivity=ActivityRecord\{\S+ \S+ ([\w.]+)/([\w.$]+)",
    r"mResumedActivity: ActivityRecord\{\S+ \S+ ([\w.]+)/([\w.$]+)",
    r"ResumedActivity: ActivityRecord\{\S+ \S+ ([\w.]+)/([\w.$]+)",
    r"mCurrentFocus=Window\{\S+ \S+ ([\w.]+)/([\w.$]+)\}",
    r"mFocusedApp=.*?ActivityRecord\{\S+ \S+ ([\w.]+)/([\w.$]+)",
]


def parse_foreground(text: str) -> Optional[Tuple[str, str]]:
    for pat in _ACTIVITY_PATTERNS:
        m = re.search(pat, text)
        if m:
            pkg, act = m.group(1), m.group(2)
            if act.startswith("."):
                act = pkg + act
            return pkg, act
    return None


class Device:
    """Operations on one device, always addressed with `-s <serial>`."""

    def __init__(self, adb: Adb, serial: str):
        if not serial:
            raise InvalidArgument("--serial is required; implicit device selection is disabled")
        self.adb, self.serial = adb, serial
        self._size: Optional[Tuple[int, int]] = None

    # validation ---------------------------------------------------------------
    def ensure_available(self) -> DeviceEntry:
        entries = list_devices(self.adb)
        for e in entries:
            if e.serial == self.serial:
                if e.state != "device":
                    hints = {"unauthorized": "Accept the USB debugging prompt on the device",
                             "offline": "Reconnect the device or restart adb (adb kill-server)"}
                    raise DeviceUnavailable(f"device {self.serial} is {e.state}", hint=hints.get(e.state, ""))
                return e
        known = ", ".join(f"{e.serial} ({e.state})" for e in entries) or "none"
        raise DeviceUnavailable(f"device {self.serial} not connected; connected: {known}",
                                hint="Check the serial with `devicectl devices`")

    def ensure_package(self, package: str) -> str:
        validate_package_name(package)
        res = self.adb.shell(self.serial, "pm", "path", package, check=False)
        if res.returncode != 0 or "package:" not in res.text:
            raise PackageNotFound(f"package {package} is not installed on {self.serial}")
        return package

    # metadata -----------------------------------------------------------------
    def metadata(self) -> Dict:
        props = parse_getprop(self.adb.shell(self.serial, "getprop").text)
        size = self.adb.shell(self.serial, "wm", "size").text
        density = self.adb.shell(self.serial, "wm", "density").text
        keys = {"manufacturer": "ro.product.manufacturer", "model": "ro.product.model",
                "device": "ro.product.device", "android_release": "ro.build.version.release",
                "sdk": "ro.build.version.sdk", "abi": "ro.product.cpu.abi",
                "build_fingerprint": "ro.build.fingerprint", "locale": "persist.sys.locale"}
        meta = {k: props.get(v) for k, v in keys.items()}
        meta.update(serial=self.serial,
                    emulator=self.serial.startswith("emulator-") or props.get("ro.kernel.qemu") == "1"
                    or props.get("ro.boot.qemu") == "1",
                    screen_size=_last_match(r"(\d+x\d+)", size), density=_last_match(r"(\d+)", density))
        return meta

    def app_metadata(self, package: str) -> Dict:
        self.ensure_package(package)
        info = parse_package_dump(self.adb.shell(self.serial, "dumpsys", "package", package).text, package)
        info["apkPaths"] = [l.split(":", 1)[1] for l in self.adb.shell(self.serial, "pm", "path", package).text.split()
                            if l.startswith("package:")]
        info["launcherActivity"] = self.launcher_activity(package)
        return info

    def launcher_activity(self, package: str) -> Optional[str]:
        res = self.adb.shell(self.serial, "cmd", "package", "resolve-activity", "--brief",
                             "-c", "android.intent.category.LAUNCHER", package, check=False)
        lines = [l.strip() for l in res.text.splitlines() if "/" in l]
        return lines[-1] if lines else None

    def screen_size(self) -> Tuple[int, int]:
        if self._size is None:
            txt = self.adb.shell(self.serial, "wm", "size").text
            m = re.findall(r"(\d+)x(\d+)", txt)
            if not m:
                raise AdbCommandFailed(f"cannot read screen size: {txt.strip()}")
            self._size = (int(m[-1][0]), int(m[-1][1]))
        return self._size

    def foreground(self) -> Optional[Tuple[str, str]]:
        fg = parse_foreground(self.adb.shell(self.serial, "dumpsys", "activity", "activities").text)
        if fg is None:
            fg = parse_foreground(self.adb.shell(self.serial, "dumpsys", "window").text)
        return fg

    def ensure_foreground(self, package: str):
        fg = self.foreground()
        if fg is None or fg[0] != package:
            raise TargetMismatch(f"foreground app is {fg[0] if fg else 'unknown'}, expected {package}; action refused",
                                 hint="Launch the target app first or pass --allow-any-foreground")
        return fg

    # app control --------------------------------------------------------------
    def launch(self, package: str, activity: Optional[str] = None, wait: bool = True) -> Dict:
        self.ensure_package(package)
        component = activity or self.launcher_activity(package)
        if component:
            if "/" not in component:
                component = f"{package}/{component}"
            if not component.startswith(package + "/"):
                raise TargetMismatch(f"activity {component} does not belong to {package}")
            args = ["am", "start", *(["-W"] if wait else []), "-n", component]
            res = self.adb.shell(self.serial, *args, timeout=30)
            if "Error" in res.text:
                raise AdbCommandFailed(f"am start failed: {res.text.strip()}")
            return {"component": component, "output": res.text.strip()}
        res = self.adb.shell(self.serial, "monkey", "-p", package, "-c", "android.intent.category.LAUNCHER", "1")
        return {"component": None, "output": res.text.strip()}

    def force_stop(self, package: str):
        self.ensure_package(package)
        self.adb.shell(self.serial, "am", "force-stop", package)

    def restart(self, package: str, activity: Optional[str] = None) -> Dict:
        self.force_stop(package)
        time.sleep(0.5)
        return self.launch(package, activity)

    # capture ------------------------------------------------------------------
    def screenshot(self) -> bytes:
        res = self.adb.exec_out(self.serial, "screencap", "-p", timeout=30)
        if not res.stdout.startswith(b"\x89PNG"):
            raise AdbCommandFailed("screencap did not return a PNG (screen may be secure/FLAG_SECURE or locked)")
        return res.stdout

    def ui_dump(self, retries: int = 2) -> str:
        last = ""
        for attempt in range(retries + 1):
            res = self.adb.shell(self.serial, "uiautomator", "dump", UI_DUMP_PATH, check=False, timeout=30)
            last = (res.text + res.err).strip()
            if res.returncode == 0 and "dumped to" in res.text.lower():
                xml = self.adb.exec_out(self.serial, "cat", UI_DUMP_PATH).text
                self.adb.shell(self.serial, "rm", "-f", UI_DUMP_PATH, check=False)
                if xml.lstrip().startswith("<?xml"):
                    return xml
                last = "unexpected content"
            time.sleep(0.7 * (attempt + 1))
        raise AdbCommandFailed(f"uiautomator dump failed: {last}",
                               hint="Common during animations; retry or wait for the screen to settle")

    # input --------------------------------------------------------------------
    def _check_point(self, x: int, y: int):
        w, h = self.screen_size()
        if not (0 <= x < w and 0 <= y < h):
            raise InvalidArgument(f"point ({x},{y}) outside screen {w}x{h}")

    def tap(self, x: int, y: int):
        self._check_point(x, y)
        self.adb.shell(self.serial, "input", "tap", str(x), str(y))

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration_ms: int = 300):
        for x, y in ((x1, y1), (x2, y2)):
            self._check_point(x, y)
        if not 1 <= duration_ms <= 10000:
            raise InvalidArgument("swipe duration must be 1..10000 ms")
        self.adb.shell(self.serial, "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(duration_ms))

    def text(self, value: str):
        self.adb.shell(self.serial, "input", "text", encode_input_text(value))

    def key(self, name: str):
        code = KEYCODES.get(name)
        if not code:
            raise InvalidArgument(f"unsupported key {name!r}; use one of {', '.join(KEYCODES)}")
        self.adb.shell(self.serial, "input", "keyevent", code)

    # destructive (callers must pass authorization checks first) ----------------
    def clear_data(self, package: str) -> str:
        self.ensure_package(package)
        return self.adb.shell(self.serial, "pm", "clear", package).text.strip()

    def uninstall(self, package: str) -> str:
        self.ensure_package(package)
        return self.adb.for_device(self.serial, ["uninstall", package], timeout=60).text.strip()

    def pull_apks(self, package: str, dest_dir: str) -> List[str]:
        import os
        self.ensure_package(package)
        paths = [l.split(":", 1)[1] for l in self.adb.shell(self.serial, "pm", "path", package).text.split()
                 if l.startswith("package:")]
        os.makedirs(dest_dir, exist_ok=True)
        out = []
        for p in paths:
            target = os.path.join(dest_dir, os.path.basename(p))
            self.adb.for_device(self.serial, ["pull", p, target], timeout=180)
            out.append(target)
        return out


def encode_input_text(value: str) -> str:
    """Encode text for `input text` (spaces become %s). Only printable ASCII is supported by `input text`."""
    if not value:
        raise InvalidArgument("text must not be empty")
    if any(ord(c) < 32 or ord(c) > 126 for c in value):
        raise InvalidArgument("`input text` supports printable ASCII only; use the app's own input for other text")
    if "%s" in value:
        raise InvalidArgument("literal '%s' cannot be typed via `input text`")
    return value.replace(" ", "%s")


def _last_match(pattern, text):
    m = re.findall(pattern, text)
    return m[-1] if m else None
