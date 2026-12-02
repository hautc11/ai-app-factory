"""Session directory: structured JSON action log and observation evidence capture."""
from __future__ import annotations

import datetime as dt
import json
import os
from typing import Dict, Optional

from . import __version__
from .adb import DeviceKitError, NotStable, TargetMismatch
from .ui import digest, wait_until_stable


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class Session:
    """A directory holding one device/app session:

    session.json                 target binding (serial, package) — later runs must match it
    actions.jsonl                one JSON object per action (append-only)
    observations/NNNN_<UTC>/     screenshot.png, ui.xml, meta.json
    """

    def __init__(self, path: str, serial: str, package: Optional[str]):
        self.path, self.serial, self.package = path, serial, package
        os.makedirs(os.path.join(path, "observations"), exist_ok=True)
        meta_path = os.path.join(path, "session.json")
        if os.path.exists(meta_path):
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
            if meta.get("serial") != serial:
                raise TargetMismatch(f"session {path} is bound to device {meta.get('serial')}, not {serial}")
            if package and meta.get("package") and meta["package"] != package:
                raise TargetMismatch(f"session {path} is bound to package {meta['package']}, not {package}")
            if package and not meta.get("package"):
                meta["package"] = package
                self._write_json(meta_path, meta)
        else:
            self._write_json(meta_path, {"serial": serial, "package": package, "created_at": utc_now(),
                                         "tool": f"devicekit {__version__}"})

    @staticmethod
    def _write_json(path, data):
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, path)

    @property
    def log_path(self) -> str:
        return os.path.join(self.path, "actions.jsonl")

    def log(self, action: str, params: Dict, *, status: str, result=None, error: Optional[DeviceKitError] = None,
            duration_ms: int = 0) -> Dict:
        rec = {"ts": utc_now(), "serial": self.serial, "package": self.package, "action": action,
               "params": params, "status": status, "duration_ms": duration_ms}
        if result is not None:
            rec["result"] = result
        if error is not None:
            rec["error"] = error.to_dict()
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        return rec

    def last_action(self, exclude=("observe",)) -> Optional[Dict]:
        if not os.path.exists(self.log_path):
            return None
        with open(self.log_path, encoding="utf-8") as f:
            lines = [l for l in f.read().splitlines() if l.strip()]
        for line in reversed(lines):
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("action") not in exclude:
                return rec
        return None

    def next_observation_dir(self) -> str:
        base = os.path.join(self.path, "observations")
        nums = [int(n.split("_", 1)[0]) for n in os.listdir(base) if n.split("_", 1)[0].isdigit()]
        seq = max(nums, default=0) + 1
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        d = os.path.join(base, f"{seq:04d}_{stamp}")
        os.makedirs(d)
        return d

    def observe(self, device, *, label: str = "", stabilize: bool = True, interval: float = 0.5,
                stable_samples: int = 2, stable_timeout: float = 10.0, allow_unstable: bool = True) -> Dict:
        """Capture screenshot + UI hierarchy + foreground activity + previous action into a new evidence dir."""
        stability = None
        xml = None
        if stabilize:
            samples = []

            def sample():
                samples.append(device.ui_dump())
                return samples[-1]
            try:
                stability = wait_until_stable(sample, interval=interval, stable_samples=stable_samples,
                                              timeout=stable_timeout)
            except NotStable as e:
                if not allow_unstable:
                    raise
                stability = {"stable": False, "reason": str(e)}
            xml = samples[-1] if samples else None
        if xml is None:
            xml = device.ui_dump()
        png = device.screenshot()
        captured_at = utc_now()
        fg = device.foreground()
        d = self.next_observation_dir()
        with open(os.path.join(d, "screenshot.png"), "wb") as f:
            f.write(png)
        with open(os.path.join(d, "ui.xml"), "w", encoding="utf-8") as f:
            f.write(xml)
        meta = {
            "observation": os.path.basename(d),
            "label": label,
            "captured_at": captured_at,
            "serial": self.serial,
            "package": self.package,
            "foreground": {"package": fg[0], "activity": fg[1]} if fg else None,
            "foreground_matches_package": bool(fg and self.package and fg[0] == self.package),
            "previous_action": self.last_action(),
            "stability": stability,
            "files": {"screenshot": {"path": "screenshot.png", "sha256": digest(png), "bytes": len(png)},
                      "ui_hierarchy": {"path": "ui.xml", "sha256": digest(xml)}},
            "capture": {"tool": f"devicekit {__version__}",
                        "commands": ["adb -s <serial> shell uiautomator dump", "adb -s <serial> exec-out screencap -p",
                                     "adb -s <serial> shell dumpsys activity activities"]},
            "redacted": False,
        }
        self._write_json(os.path.join(d, "meta.json"), meta)
        return {"dir": d, **meta}
