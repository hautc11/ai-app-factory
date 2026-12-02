"""Low-level ADB runner: argument arrays only, bounded timeouts, typed errors."""
from __future__ import annotations

import shlex
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence

DEFAULT_TIMEOUT = 15.0


class DeviceKitError(Exception):
    """Base error. `code` is a stable machine-readable identifier."""

    code = "ERROR"

    def __init__(self, message: str, *, hint: str = ""):
        super().__init__(message)
        self.hint = hint

    def to_dict(self):
        return {"code": self.code, "message": str(self), "hint": self.hint}


class AdbNotFound(DeviceKitError):
    code = "ADB_NOT_FOUND"


class AdbTimeout(DeviceKitError):
    code = "TIMEOUT"


class AdbCommandFailed(DeviceKitError):
    code = "ADB_FAILED"


class DeviceUnavailable(DeviceKitError):
    code = "DEVICE_UNAVAILABLE"


class PackageNotFound(DeviceKitError):
    code = "PACKAGE_NOT_FOUND"


class TargetMismatch(DeviceKitError):
    code = "TARGET_MISMATCH"


class AuthorizationRequired(DeviceKitError):
    code = "AUTHORIZATION_REQUIRED"


class ElementNotFound(DeviceKitError):
    code = "ELEMENT_NOT_FOUND"


class InvalidArgument(DeviceKitError):
    code = "INVALID_ARGUMENT"


class NotStable(DeviceKitError):
    code = "NOT_STABLE"


@dataclass
class Result:
    args: List[str]
    returncode: int
    stdout: bytes
    stderr: bytes
    duration_ms: int

    @property
    def text(self) -> str:
        return self.stdout.decode("utf-8", errors="replace")

    @property
    def err(self) -> str:
        return self.stderr.decode("utf-8", errors="replace").strip()


Runner = Callable[[Sequence[str], float], Result]


def subprocess_runner(args: Sequence[str], timeout: float) -> Result:
    """Run a command from an argument array. Never uses a local shell."""
    start = time.monotonic()
    try:
        proc = subprocess.run(list(args), capture_output=True, timeout=timeout, check=False, shell=False)
    except FileNotFoundError as e:
        raise AdbNotFound(f"executable not found: {args[0]}",
                          hint="Install Android SDK platform-tools or pass --adb /path/to/adb") from e
    except subprocess.TimeoutExpired as e:
        raise AdbTimeout(f"command timed out after {timeout:.0f}s: {' '.join(args[:6])}…",
                         hint="Device may be unresponsive; increase --timeout or reconnect it") from e
    return Result(list(args), proc.returncode, proc.stdout, proc.stderr,
                  int((time.monotonic() - start) * 1000))


def remote_command(*argv: str) -> str:
    """Quote arguments for the device-side shell.

    `adb shell a b c` joins its arguments into ONE string that the device's /system/bin/sh parses.
    Quoting every argument prevents device-side shell injection from user-supplied values.
    """
    return " ".join(shlex.quote(str(a)) for a in argv)


@dataclass
class Adb:
    """Thin wrapper around the adb CLI. All device commands require an explicit serial."""

    adb_path: str = "adb"
    timeout: float = DEFAULT_TIMEOUT
    runner: Runner = field(default=subprocess_runner)

    def __post_init__(self):
        if self.runner is subprocess_runner and shutil.which(self.adb_path) is None:
            raise AdbNotFound(f"adb not found: {self.adb_path}",
                              hint="Install platform-tools, add it to PATH, or pass --adb")

    def run(self, args: Sequence[str], *, timeout: Optional[float] = None, check: bool = True) -> Result:
        res = self.runner([self.adb_path, *args], timeout or self.timeout)
        if check and res.returncode != 0:
            raise AdbCommandFailed(f"adb {' '.join(args[:4])} failed (exit {res.returncode}): {res.err or res.text.strip()}")
        return res

    def for_device(self, serial: str, args: Sequence[str], **kw) -> Result:
        if not serial:
            raise InvalidArgument("a device serial is required for every device operation", hint="pass --serial")
        return self.run(["-s", serial, *args], **kw)

    def shell(self, serial: str, *argv: str, **kw) -> Result:
        return self.for_device(serial, ["shell", remote_command(*argv)], **kw)

    def exec_out(self, serial: str, *argv: str, **kw) -> Result:
        return self.for_device(serial, ["exec-out", remote_command(*argv)], **kw)
