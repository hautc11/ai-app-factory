"""Safety guards: target lock (right device + right app) and explicit authorization for risky operations."""
from __future__ import annotations

import json
import os
import re
import subprocess
from dataclasses import dataclass
from typing import Optional

from .adb import AuthorizationRequired, InvalidArgument, TargetMismatch

# Operations that need an explicit, per-invocation confirmation string.
RISKY_OPERATIONS = {
    "clear-data": "deletes all app data on the device",
    "uninstall": "removes the app from the device",
    "pull-apk": "extracts the APK (static analysis material)",
}
# Row label in products/<slug>/00-intake/authorization.md that must be marked yes.
AUTHORIZATION_ROWS = {"pull-apk": "APK extraction from device"}


@dataclass
class Target:
    """Approved test target. Loaded from a JSON file such as
    {"serial": "emulator-5554", "package": "com.example.app", "product": "my-app"}."""

    serial: str
    package: Optional[str] = None
    product: Optional[str] = None

    @classmethod
    def load(cls, path: str) -> "Target":
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            raise InvalidArgument(f"cannot read target file {path}: {e}")
        if not data.get("serial"):
            raise InvalidArgument(f"target file {path} has no serial")
        return cls(data["serial"], data.get("package"), data.get("product"))


def enforce_target(target: Optional[Target], serial: str, package: Optional[str]):
    """Refuse to run if the requested serial/package differ from the locked target."""
    if target is None:
        return
    if serial != target.serial:
        raise TargetMismatch(f"serial {serial} does not match locked target {target.serial}",
                             hint="Use the approved device or update the target file deliberately")
    if package and target.package and package != target.package:
        raise TargetMismatch(f"package {package} does not match locked target {target.package}")


def confirmation_token(operation: str, serial: str, package: str) -> str:
    return f"{operation}:{serial}:{package}"


def require_confirmation(operation: str, serial: str, package: str, confirm: Optional[str]):
    expected = confirmation_token(operation, serial, package)
    if confirm != expected:
        raise AuthorizationRequired(
            f"{operation} {RISKY_OPERATIONS[operation]}; explicit authorization required",
            hint=f"Only after a human approved this exact action, re-run with --confirm {expected}")


def require_authorization_record(operation: str, authorization_file: Optional[str]):
    """For static-analysis material, the product authorization record must mark the activity 'yes'."""
    row = AUTHORIZATION_ROWS.get(operation)
    if row is None:
        return
    if not authorization_file:
        raise AuthorizationRequired(f"{operation} requires --authorization products/<slug>/00-intake/authorization.md")
    try:
        with open(authorization_file, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        raise AuthorizationRequired(f"cannot read authorization record: {e}")
    m = re.search(r"^\|\s*" + re.escape(row) + r"\s*\|\s*([^|]*)\|", text, re.M | re.I)
    if not m or m.group(1).strip().lower() not in ("yes", "y"):
        raise AuthorizationRequired(f"'{row}' is not authorized (must be 'yes') in {authorization_file}")


def ensure_git_ignored(path: str):
    """Refuse to write reference material to a location git would track."""
    probe = os.path.join(os.path.abspath(path), ".devicekit-probe")
    try:
        res = subprocess.run(["git", "check-ignore", "-q", probe], cwd=os.path.dirname(os.path.abspath(path)) or ".",
                             capture_output=True, timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise AuthorizationRequired("cannot verify that the destination is git-ignored")
    if res.returncode == 1:
        raise AuthorizationRequired(f"destination {path} is not git-ignored",
                                    hint="Use products/<slug>/reference-app/apk/")
    # returncode 128 = not a git repository: allowed (nothing can be committed accidentally there)
