"""devicekit — reusable Android device toolkit for the AI App Factory (ADB CLI wrapper).

Safety model: explicit serial for every operation, optional target lock, foreground-package check before
input, explicit confirmation for destructive operations, no root / run-as / security bypass.
"""
__version__ = "0.1.0"
