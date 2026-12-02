"""UI hierarchy parsing, element lookup and screen stabilization."""
from __future__ import annotations

import hashlib
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from .adb import ElementNotFound, InvalidArgument, NotStable

BOUNDS_RE = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")


@dataclass
class Element:
    resource_id: str
    text: str
    content_desc: str
    class_name: str
    package: str
    bounds: Tuple[int, int, int, int]
    clickable: bool
    enabled: bool

    @property
    def center(self) -> Tuple[int, int]:
        x1, y1, x2, y2 = self.bounds
        return (x1 + x2) // 2, (y1 + y2) // 2

    @property
    def visible(self) -> bool:
        x1, y1, x2, y2 = self.bounds
        return x2 > x1 and y2 > y1

    def to_dict(self):
        return {"resource_id": self.resource_id, "text": self.text, "content_desc": self.content_desc,
                "class": self.class_name, "package": self.package, "bounds": list(self.bounds),
                "center": list(self.center), "clickable": self.clickable, "enabled": self.enabled}


def parse_hierarchy(xml: str) -> List[Element]:
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as e:
        raise InvalidArgument(f"invalid UI hierarchy XML: {e}")
    out = []
    for n in root.iter("node"):
        m = BOUNDS_RE.match(n.get("bounds", ""))
        if not m:
            continue
        out.append(Element(n.get("resource-id", ""), n.get("text", ""), n.get("content-desc", ""),
                           n.get("class", ""), n.get("package", ""), tuple(int(v) for v in m.groups()),
                           n.get("clickable") == "true", n.get("enabled", "true") == "true"))
    return out


def find_elements(elements: List[Element], *, resource_id: Optional[str] = None, text: Optional[str] = None,
                  desc: Optional[str] = None, contains: bool = False, package: Optional[str] = None) -> List[Element]:
    if not any((resource_id, text, desc)):
        raise InvalidArgument("give at least one of --id, --text, --desc")

    def match(value: str, wanted: Optional[str]) -> bool:
        if wanted is None:
            return True
        return wanted.lower() in value.lower() if contains else value == wanted

    def id_match(value: str) -> bool:
        if resource_id is None:
            return True
        # accept full "pkg:id/name" or bare "name"
        return value == resource_id or value.endswith(":id/" + resource_id) or (contains and resource_id in value)

    return [e for e in elements if e.visible and id_match(e.resource_id) and match(e.text, text)
            and match(e.content_desc, desc) and (package is None or e.package == package)]


def resolve_point(elements: List[Element], *, resource_id=None, text=None, desc=None, contains=False,
                  index: Optional[int] = None, package=None,
                  fallback: Optional[Tuple[int, int]] = None) -> Tuple[Tuple[int, int], dict]:
    """Return the point to act on plus metadata describing how it was resolved."""
    query = {"id": resource_id, "text": text, "desc": desc, "contains": contains, "index": index}
    if any((resource_id, text, desc)):
        found = find_elements(elements, resource_id=resource_id, text=text, desc=desc, contains=contains, package=package)
        if found:
            if len(found) > 1 and index is None:
                raise InvalidArgument(f"{len(found)} elements match {query}; pass --index (0-based) to choose",
                                      hint="; ".join(f"[{i}] {e.text or e.content_desc or e.resource_id} @{e.center}"
                                                     for i, e in enumerate(found[:10])))
            i = index or 0
            if i >= len(found):
                raise InvalidArgument(f"--index {i} out of range ({len(found)} matches)")
            el = found[i]
            return el.center, {"resolved_by": "element", "query": query, "element": el.to_dict(), "matches": len(found)}
        if fallback is None:
            raise ElementNotFound(f"no visible element matches {query}", hint="Pass --x/--y as a coordinate fallback")
        return fallback, {"resolved_by": "coordinate_fallback", "query": query, "matches": 0}
    if fallback is None:
        raise InvalidArgument("give an element selector (--id/--text/--desc) or coordinates (--x/--y)")
    return fallback, {"resolved_by": "coordinates", "query": None}


def normalize_for_stability(xml: str) -> str:
    """Remove volatile attributes (e.g. clock text in the status bar is kept out by package filter upstream)."""
    return re.sub(r' (focused|selected|checked)="[^"]*"', "", xml)


def digest(data) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def wait_until_stable(sample: Callable[[], str], *, interval: float = 0.5, stable_samples: int = 2,
                      timeout: float = 10.0, clock=time.monotonic, sleep=time.sleep) -> dict:
    """Poll `sample()` until it returns the same digest `stable_samples` times in a row, or time out.

    Raises NotStable on timeout. Bounded: never exceeds `timeout` seconds (plus one sample duration).
    """
    if stable_samples < 2 or timeout <= 0 or interval < 0:
        raise InvalidArgument("stable_samples must be >= 2, timeout > 0, interval >= 0")
    start, last, streak, n = clock(), None, 0, 0
    while True:
        d = digest(normalize_for_stability(sample()))
        n += 1
        streak = streak + 1 if d == last else 1
        last = d
        elapsed = clock() - start
        if streak >= stable_samples:
            return {"stable": True, "samples": n, "elapsed_s": round(elapsed, 2), "digest": d}
        if elapsed >= timeout:
            raise NotStable(f"screen not stable after {elapsed:.1f}s ({n} samples)",
                            hint="Increase --stable-timeout or check for animations/videos")
        sleep(interval)
