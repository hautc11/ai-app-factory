"""devicectl — command-line interface for devicekit.

Every device operation requires --serial. Results are JSON on stdout; errors are JSON on stderr.
Exit codes: 0 ok, 1 error, 2 invalid argument, 3 device unavailable, 4 target/package mismatch,
5 authorization required, 6 timeout, 7 element not found / screen not stable.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from typing import Optional

from . import __version__
from .adb import (Adb, AdbTimeout, AuthorizationRequired, DeviceKitError, DeviceUnavailable, ElementNotFound,
                  InvalidArgument, NotStable, PackageNotFound, TargetMismatch, DEFAULT_TIMEOUT)
from .device import Device, list_devices, validate_package_name
from .guard import (RISKY_OPERATIONS, Target, enforce_target, ensure_git_ignored, require_authorization_record,
                    require_confirmation)
from .session import Session
from .ui import parse_hierarchy, find_elements, resolve_point, wait_until_stable

DEFAULT_SESSIONS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "sessions")
EXIT = {InvalidArgument: 2, DeviceUnavailable: 3, TargetMismatch: 4, PackageNotFound: 4,
        AuthorizationRequired: 5, AdbTimeout: 6, ElementNotFound: 7, NotStable: 7}
INPUT_ACTIONS = {"tap", "swipe", "text", "back"}
NEEDS_PACKAGE = {"app-info", "launch", "stop", "restart", "observe", "clear-data", "uninstall", "pull-apk"} | INPUT_ACTIONS


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    g = common.add_argument_group("target and safety")
    g.add_argument("--serial", "-s", help="device serial (required for every device operation)")
    g.add_argument("--package", "-p", help="target application package")
    g.add_argument("--target", default=os.environ.get("DEVICEKIT_TARGET"),
                   help="JSON target lock {serial, package}; operations on anything else are refused "
                        "(env DEVICEKIT_TARGET)")
    g.add_argument("--allow-any-foreground", action="store_true",
                   help="skip the check that --package is in the foreground before input actions")
    o = common.add_argument_group("execution")
    o.add_argument("--adb", default=os.environ.get("ADB", "adb"), help="adb executable (env ADB)")
    o.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="per-command timeout in seconds (default 15)")
    o.add_argument("--session", help="session dir for actions.jsonl and observations "
                                     "(default tools/adb/out/sessions/<serial>_<YYYYMMDD>)")
    st = common.add_argument_group("stabilization")
    st.add_argument("--wait-stable", action="store_true", help="after an action, wait until the UI is stable")
    st.add_argument("--interval", type=float, default=0.5, help="seconds between stability samples (default 0.5)")
    st.add_argument("--samples", type=int, default=2, help="identical consecutive samples required (default 2)")
    st.add_argument("--stable-timeout", type=float, default=10.0, help="max seconds to wait for stability (default 10)")

    p = argparse.ArgumentParser(prog="devicectl", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"devicekit {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def add(name, help_):
        return sub.add_parser(name, parents=[common], help=help_, description=help_)

    add("devices", "list connected devices and their state")
    add("device-info", "device metadata (model, Android version, screen, emulator)")
    add("app-info", "application metadata (version, SDKs, permissions, launcher activity)")
    s = add("launch", "launch the app (launcher activity or --activity)"); s.add_argument("--activity")
    add("stop", "force-stop the app (keeps its data)")
    s = add("restart", "force-stop then launch the app (keeps its data)"); s.add_argument("--activity")
    s = add("screenshot", "save a PNG screenshot"); s.add_argument("--out", required=True)
    s = add("ui-dump", "save the UI hierarchy XML (uiautomator)"); s.add_argument("--out", required=True)
    s = add("find", "find UI elements by resource ID, text or content description")
    _selector(s, coords=False)
    s = add("tap", "tap an element (by selector) or coordinates; coordinates act as fallback with a selector")
    _selector(s, coords=True)
    s = add("swipe", "swipe between two points or in a direction")
    for a in ("--x1", "--y1", "--x2", "--y2"):
        s.add_argument(a, type=int)
    s.add_argument("--direction", choices=["up", "down", "left", "right"], help="swipe across the screen center")
    s.add_argument("--duration", type=int, default=300, help="milliseconds (default 300)")
    s = add("text", "type ASCII text into the focused field"); s.add_argument("--value", required=True)
    add("back", "press Android Back")
    add("home", "press Home")
    add("wait-stable", "wait until the UI hierarchy stops changing")
    s = add("observe", "capture screenshot, UI hierarchy, timestamp, foreground activity and previous action")
    s.add_argument("--label", default="", help="free-text label stored in meta.json")
    s.add_argument("--no-stabilize", action="store_true", help="capture immediately without waiting")
    s.add_argument("--require-stable", action="store_true", help="fail instead of capturing when not stable")
    for op, why in RISKY_OPERATIONS.items():
        s = add(op, f"[AUTHORIZATION REQUIRED] {why}")
        s.add_argument("--confirm", help=f"exact token {op}:<serial>:<package>, given only after human approval")
        if op == "pull-apk":
            s.add_argument("--dest", required=True, help="git-ignored folder, e.g. products/<slug>/reference-app/apk")
            s.add_argument("--authorization", help="products/<slug>/00-intake/authorization.md")
    return p


def _selector(s, coords: bool):
    s.add_argument("--id", dest="rid", help="resource-id (full 'pkg:id/name' or bare 'name')")
    s.add_argument("--text")
    s.add_argument("--desc", help="content description")
    s.add_argument("--contains", action="store_true", help="substring, case-insensitive match")
    s.add_argument("--index", type=int, help="pick the n-th match (0-based) when several match")
    if coords:
        s.add_argument("--x", type=int)
        s.add_argument("--y", type=int)


def _params(args) -> dict:
    skip = {"cmd", "adb", "timeout", "session", "target", "confirm", "serial", "package"}
    return {k: v for k, v in vars(args).items() if k not in skip and v not in (None, False)}


def run(argv=None, adb_factory=Adb, out=sys.stdout, err=sys.stderr) -> int:
    args = build_parser().parse_args(argv)
    session: Optional[Session] = None
    started = time.monotonic()
    try:
        adb = adb_factory(adb_path=args.adb, timeout=args.timeout)
        if args.cmd == "devices":
            _emit(out, {"devices": [d.to_dict() for d in list_devices(adb)]})
            return 0
        if not args.serial:
            raise InvalidArgument("--serial is required (implicit device selection is disabled)",
                                  hint="List devices with: devicectl devices")
        if args.cmd in NEEDS_PACKAGE and not args.package and not (args.cmd in INPUT_ACTIONS and args.allow_any_foreground):
            raise InvalidArgument(f"{args.cmd} requires --package")
        if args.package:
            validate_package_name(args.package)
        enforce_target(Target.load(args.target) if args.target else None, args.serial, args.package)
        dev = Device(adb, args.serial)
        dev.ensure_available()
        session = Session(args.session or os.path.join(
            DEFAULT_SESSIONS, f"{args.serial.replace(':', '_')}_{dt.date.today():%Y%m%d}"), args.serial, args.package)
        if args.package and args.cmd not in ("uninstall",):
            dev.ensure_package(args.package)
        result = dispatch(args, dev, session)
        if args.wait_stable and args.cmd in INPUT_ACTIONS | {"launch", "restart", "home"}:
            result = dict(result or {}, stability=_wait(args, dev))
        dur = int((time.monotonic() - started) * 1000)
        if args.cmd != "observe":
            session.log(args.cmd, _params(args), status="ok", result=result, duration_ms=dur)
        else:
            session.log("observe", _params(args), status="ok", result={"dir": result["dir"]}, duration_ms=dur)
        _emit(out, {"ok": True, "command": args.cmd, "serial": args.serial, "package": args.package, "result": result})
        return 0
    except DeviceKitError as e:
        if session is not None:
            session.log(args.cmd, _params(args), status="error", error=e,
                        duration_ms=int((time.monotonic() - started) * 1000))
        _emit(err, {"ok": False, "command": args.cmd, "error": e.to_dict()})
        return next((c for t, c in EXIT.items() if isinstance(e, t)), 1)


def _wait(args, dev):
    return wait_until_stable(dev.ui_dump, interval=args.interval, stable_samples=args.samples,
                             timeout=args.stable_timeout)


def dispatch(args, dev: Device, session: Session):
    pkg, cmd = args.package, args.cmd
    if cmd in INPUT_ACTIONS and not args.allow_any_foreground:
        dev.ensure_foreground(pkg)
    if cmd == "device-info":
        return dev.metadata()
    if cmd == "app-info":
        return dev.app_metadata(pkg)
    if cmd == "launch":
        return dev.launch(pkg, args.activity)
    if cmd == "stop":
        dev.force_stop(pkg)
        return {"stopped": pkg}
    if cmd == "restart":
        return dev.restart(pkg, args.activity)
    if cmd == "screenshot":
        data = dev.screenshot()
        _write(args.out, data)
        return {"file": args.out, "bytes": len(data)}
    if cmd == "ui-dump":
        xml = dev.ui_dump()
        _write(args.out, xml.encode("utf-8"))
        return {"file": args.out, "nodes": len(parse_hierarchy(xml))}
    if cmd == "find":
        els = find_elements(parse_hierarchy(dev.ui_dump()), resource_id=args.rid, text=args.text, desc=args.desc,
                            contains=args.contains, package=pkg)
        return {"matches": [e.to_dict() for e in els]}
    if cmd == "tap":
        fallback = (args.x, args.y) if args.x is not None and args.y is not None else None
        if (args.x is None) != (args.y is None):
            raise InvalidArgument("--x and --y must be given together")
        elements = parse_hierarchy(dev.ui_dump()) if any((args.rid, args.text, args.desc)) else []
        (x, y), how = resolve_point(elements, resource_id=args.rid, text=args.text, desc=args.desc,
                                    contains=args.contains, index=args.index, package=pkg, fallback=fallback)
        dev.tap(x, y)
        return {"x": x, "y": y, **how}
    if cmd == "swipe":
        if args.direction:
            w, h = dev.screen_size()
            cx, cy, dx, dy = w // 2, h // 2, int(w * 0.3), int(h * 0.3)
            x1, y1, x2, y2 = {"up": (cx, cy + dy, cx, cy - dy), "down": (cx, cy - dy, cx, cy + dy),
                              "left": (cx + dx, cy, cx - dx, cy), "right": (cx - dx, cy, cx + dx, cy)}[args.direction]
        elif None not in (args.x1, args.y1, args.x2, args.y2):
            x1, y1, x2, y2 = args.x1, args.y1, args.x2, args.y2
        else:
            raise InvalidArgument("give --direction or all of --x1 --y1 --x2 --y2")
        dev.swipe(x1, y1, x2, y2, args.duration)
        return {"from": [x1, y1], "to": [x2, y2], "duration_ms": args.duration}
    if cmd == "text":
        dev.text(args.value)
        return {"typed_chars": len(args.value)}
    if cmd in ("back", "home"):
        dev.key(cmd)
        return {"key": cmd}
    if cmd == "wait-stable":
        return _wait(args, dev)
    if cmd == "observe":
        return session.observe(dev, label=args.label, stabilize=not args.no_stabilize, interval=args.interval,
                               stable_samples=args.samples, stable_timeout=args.stable_timeout,
                               allow_unstable=not args.require_stable)
    if cmd in RISKY_OPERATIONS:
        require_confirmation(cmd, args.serial, pkg, args.confirm)
        if cmd == "clear-data":
            return {"output": dev.clear_data(pkg)}
        if cmd == "uninstall":
            return {"output": dev.uninstall(pkg)}
        if cmd == "pull-apk":
            require_authorization_record(cmd, args.authorization)
            ensure_git_ignored(args.dest)
            return {"files": dev.pull_apks(pkg, args.dest)}
    raise InvalidArgument(f"unknown command {cmd}")


def _write(path, data: bytes):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def _emit(stream, obj):
    stream.write(json.dumps(obj, indent=2, ensure_ascii=False, default=str) + "\n")


def main():
    sys.exit(run())


if __name__ == "__main__":
    main()
