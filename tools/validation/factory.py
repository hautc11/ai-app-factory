#!/usr/bin/env python3
"""AI App Factory validator.

Commands
  check-foundation                    Validate workflow.yaml, ids.yaml, gates.yaml, schemas and the workspace template.
  check <product-dir> [--json]        Validate a product: required artifacts, schemas, IDs, references,
                                      traceability, lifecycle, approvals and downstream invalidation.
  fingerprint <product-dir> --gate G  Print the fingerprints block for a gate record.
  hash <product-dir>                  Print sha256 of evidence files (for evidence.yaml `sha256`).
  trace <product-dir>                 Write <product-dir>/_views/traceability.md.
  selftest                            Run built-in tests against a temporary copy of the workspace template.

Normative inputs: foundation/workflows/workflow.yaml, foundation/standards/ids.yaml,
foundation/quality-gates/gates.yaml, foundation/schemas/*.schema.json.
Requires: pip install -r tools/validation/requirements.txt
"""
from __future__ import annotations

import argparse
import datetime as _dt
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

try:
    import yaml
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
except ImportError:  # pragma: no cover
    sys.exit("Missing dependencies. Run: python3 -m venv .venv && .venv/bin/pip install -r tools/validation/requirements.txt")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FOUNDATION = os.path.join(ROOT, "foundation")
TEMPLATE = os.path.join(FOUNDATION, "templates", "product-workspace")

ID_RE = re.compile(r"^(EV|S|ST|F|FL|BR|E|NFR|T|TC|DEC|Q|CR)-\d{3,}$")
ID_IN_TEXT = re.compile(r"(?<![\w-])(EV|S|ST|F|FL|BR|E|NFR|T|TC|DEC|Q|CR)-\d{3,}(?![\w-])")
SPEC_KINDS = {"features": "F", "flows": "FL", "rules": "BR", "entities": "E", "nfrs": "NFR"}
DONE_STATES = {"complete", "in_review", "approved", "stale", "rejected"}
APPROVED = {"approved", "approved_with_conditions"}
CHECK_CODES = {"STRUCTURE", "SCHEMA", "IDS", "BASIS", "TRACE_SPEC", "NO_UNKNOWN", "OFFLINE", "TRACE_DESIGN",
               "TRACE_TASKS", "TRACE_TESTS", "DEPENDENCIES", "TASKS_DONE", "TRACE_RESULTS", "APPROVAL",
               "VERSION", "STALE", "LIFECYCLE", "PLACEHOLDER", "FOUNDATION"}


# ── loading ──────────────────────────────────────────────────────────────────
class _Loader(yaml.SafeLoader):
    """SafeLoader that keeps dates/timestamps as strings (schemas expect strings)."""


_Loader.yaml_implicit_resolvers = {
    k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:timestamp"]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def load_yaml_text(text):
    return yaml.load(text, Loader=_Loader)


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return load_yaml_text(f.read())


def load_data(path):
    if path.endswith(".json"):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return load_yaml(path)


def split_frontmatter(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 4)
    if end < 0:
        return None, text
    return load_yaml_text(text[4:end]) or {}, text[end + 4:]


class Foundation:
    def __init__(self, root=FOUNDATION):
        self.workflow = load_yaml(os.path.join(root, "workflows", "workflow.yaml"))
        self.ids = load_yaml(os.path.join(root, "standards", "ids.yaml"))
        self.gates = load_yaml(os.path.join(root, "quality-gates", "gates.yaml"))
        self.schemas = {}
        for p in glob.glob(os.path.join(root, "schemas", "*.schema.json")):
            with open(p, encoding="utf-8") as f:
                self.schemas[os.path.basename(p)[: -len(".schema.json")]] = json.load(f)
        self.registry = Registry().with_resources(
            [(s["$id"], Resource.from_contents(s)) for s in self.schemas.values()])
        self.phases = {p["id"]: p for p in self.workflow["phases"]}
        self.order = [p["id"] for p in self.workflow["phases"]]

    def validator(self, name):
        return Draft202012Validator(self.schemas[name], registry=self.registry)

    def gate_of(self, phase):
        for g, spec in self.workflow["gates"].items():
            if phase in spec["covers"]:
                return g
        return None

    def downstream(self, phase):
        """Phases that depend on `phase` transitively."""
        out, frontier = set(), {phase}
        while frontier:
            nxt = {p for p, spec in self.phases.items() if set(spec["depends_on"]) & frontier} - out
            out |= nxt
            frontier = nxt
        return out

    def upstream(self, phase):
        out, frontier = set(), set(self.phases[phase]["depends_on"])
        while frontier:
            out |= frontier
            frontier = {d for p in frontier for d in self.phases[p]["depends_on"]} - out
        return out

    def all_artifacts(self):
        for a in self.workflow["living_artifacts"]:
            yield None, a
        for p in self.workflow["phases"]:
            for a in p["outputs"]:
                yield p["id"], a


# ── reporting ────────────────────────────────────────────────────────────────
class Report:
    def __init__(self):
        self.items = []

    def add(self, level, code, where, msg):
        self.items.append({"level": level, "code": code, "file": where, "message": msg})

    def error(self, code, where, msg):
        self.add("error", code, where, msg)

    def warn(self, code, where, msg):
        self.add("warning", code, where, msg)

    def info(self, code, where, msg):
        self.add("info", code, where, msg)

    @property
    def errors(self):
        return [i for i in self.items if i["level"] == "error"]

    def codes(self, level=None):
        return {i["code"] for i in self.items if level is None or i["level"] == level}

    def print(self, as_json=False):
        if as_json:
            print(json.dumps(self.items, indent=2))
            return
        for i in sorted(self.items, key=lambda i: ("error", "warning", "info").index(i["level"])):
            print(f"{i['level'].upper():7} [{i['code']}] {i['file']}: {i['message']}")
        n = lambda lv: sum(1 for i in self.items if i["level"] == lv)
        print(f"\n{n('error')} error(s), {n('warning')} warning(s), {n('info')} info")


# ── hashing ──────────────────────────────────────────────────────────────────
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_path(path):
    if os.path.isfile(path):
        return sha256_file(path)
    h = hashlib.sha256()
    for dirpath, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d not in {"build", ".gradle", ".idea"})
        for fn in sorted(files):
            if fn == ".DS_Store":
                continue
            fp = os.path.join(dirpath, fn)
            h.update(os.path.relpath(fp, path).encode() + b"\0" + sha256_file(fp).encode() + b"\n")
    return h.hexdigest()


def artifact_version(path):
    try:
        if path.endswith(".md"):
            fm, _ = split_frontmatter(path)
            return (fm or {}).get("version")
        if path.endswith((".yaml", ".json")):
            return ((load_data(path) or {}).get("meta") or {}).get("version")
    except Exception:
        return None
    return None


# ── product model ────────────────────────────────────────────────────────────
class Product:
    def __init__(self, path, fnd: Foundation, report: Report):
        self.path = os.path.abspath(path)
        self.slug = os.path.basename(self.path.rstrip("/"))
        self.f, self.r = fnd, report
        self.data, self.md = {}, {}
        self.defs = {}           # id -> (file, kind)
        self.state_parent = {}   # ST -> S
        self.gates, self.crs = {}, {}
        self.states = {p: "not_started" for p in fnd.order}

    def p(self, rel):
        return os.path.join(self.path, rel)

    def exists(self, rel):
        return os.path.exists(self.p(rel))

    def sev(self, phase):
        return "error" if self.states.get(phase) in DONE_STATES else "warning"

    def emit(self, phase, code, where, msg):
        self.r.add(self.sev(phase), code, where, msg)

    # load + schema
    def load(self):
        try:  # phase states first: artifacts of not_started phases are untouched templates and are skipped
            st0 = load_data(self.p("status.yaml")) or {}
            for pid, v in (st0.get("phases") or {}).items():
                if isinstance(v, dict) and v.get("state"):
                    self.states[pid] = v["state"]
        except Exception:
            pass
        for phase, a in self.f.all_artifacts():
            rel, fmt = a["path"], a["format"]
            if not self.exists(rel) or fmt == "dir":
                continue
            if phase and self.states.get(phase) == "not_started":
                continue
            try:
                if fmt in ("yaml", "json"):
                    doc = load_data(self.p(rel))
                    self.data[rel] = doc
                    if a.get("schema"):
                        self.schema_check(rel, a["schema"], doc)
                    if rel == "03-design/theme.json":
                        self.theme_check(rel)
                    meta = (doc or {}).get("meta") if isinstance(doc, dict) else None
                    if meta and meta.get("product") not in (self.slug,):
                        self.r.error("PLACEHOLDER", rel, f"meta.product is {meta.get('product')!r}, expected {self.slug!r}")
                elif fmt == "markdown":
                    fm, body = split_frontmatter(self.p(rel))
                    self.md[rel] = (fm, body)
                    if fm is None:
                        self.r.error("SCHEMA", rel, "missing YAML frontmatter")
                    else:
                        self.schema_check(rel, "markdown-frontmatter", fm)
                        if fm.get("product") != self.slug:
                            self.r.error("PLACEHOLDER", rel, f"frontmatter product is {fm.get('product')!r}, expected {self.slug!r}")
                        if fm.get("phase") != phase:
                            self.r.error("SCHEMA", rel, f"frontmatter phase {fm.get('phase')!r} != {phase}")
                    if "## Self-review" not in body and rel != "00-intake/authorization.md":
                        self.r.warn("STRUCTURE", rel, "no '## Self-review' section")
            except Exception as e:  # parse error
                self.r.error("SCHEMA", rel, f"cannot parse: {e}")
        st = self.data.get("status.yaml") or {}
        for pid, v in ((st.get("phases") or {}).items()):
            if isinstance(v, dict) and v.get("state"):
                self.states[pid] = v["state"]
        for gp in sorted(glob.glob(self.p("gates/G*.md"))):
            rel = os.path.relpath(gp, self.path)
            fm, _ = split_frontmatter(gp)
            if fm is None:
                self.r.error("SCHEMA", rel, "missing frontmatter")
                continue
            self.schema_check(rel, "gate-record", fm)
            if fm.get("gate") != os.path.basename(gp)[:-3]:
                self.r.error("SCHEMA", rel, f"gate field {fm.get('gate')!r} does not match file name")
            self.gates[fm.get("gate")] = (rel, fm)
        for cp in sorted(glob.glob(self.p("changes/CR-*.md"))):
            rel = os.path.relpath(cp, self.path)
            fm, _ = split_frontmatter(cp)
            if fm is None:
                self.r.error("SCHEMA", rel, "missing frontmatter")
                continue
            self.schema_check(rel, "change-request", fm)
            if fm.get("id") != os.path.basename(cp)[:-3]:
                self.r.error("IDS", rel, f"id {fm.get('id')!r} does not match file name")
            self.crs[fm.get("id")] = (rel, fm)

    def theme_check(self, rel):
        """Design-system semantics (references, treatments, WCAG contrast, targets) via tools/design-tokens."""
        sys.path.insert(0, os.path.join(ROOT, "tools", "design-tokens"))
        try:
            import dstokens
            errors, _ = dstokens.check(dstokens.resolve(self.p(rel)))
        except Exception as e:  # missing parent theme, bad JSON, ...
            errors = [str(e)]
        for e in errors:
            self.r.error("DESIGN", rel, e)

    def schema_check(self, rel, schema, doc):
        for e in sorted(self.f.validator(schema).iter_errors(doc), key=lambda e: list(e.path)):
            loc = "/".join(str(x) for x in e.path) or "(root)"
            self.r.error("SCHEMA", rel, f"{loc}: {e.message}")

    # required artifacts
    def check_structure(self):
        for a in self.f.workflow["living_artifacts"]:
            if not self.exists(a["path"]):
                self.r.error("STRUCTURE", a["path"], "required living artifact missing")
        for pid in self.f.order:
            ph, state = self.f.phases[pid], self.states[pid]
            if state == "not_started":
                continue
            for rel in ph["inputs"]:
                if not self.exists(rel):
                    self.r.error("STRUCTURE", rel, f"mandatory input of {pid} missing")
            for a in ph["outputs"]:
                if not self.exists(a["path"]):
                    if state in DONE_STATES:
                        self.r.error("STRUCTURE", a["path"], f"required output of {pid} missing (phase is {state})")
                    else:
                        self.r.info("STRUCTURE", a["path"], f"output of {pid} not yet created")

    # IDs + references
    def items(self, rel, key):
        doc = self.data.get(rel) or {}
        v = doc.get(key) if isinstance(doc, dict) else None
        return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []

    def collect_defs(self):
        def define(i, rel, kind):
            if not isinstance(i, str):
                return
            if i in self.defs:
                self.r.error("IDS", rel, f"duplicate ID {i} (also in {self.defs[i][0]})")
            else:
                self.defs[i] = (rel, kind)
            if not ID_RE.match(i):
                self.r.error("IDS", rel, f"invalid ID {i!r}")
        reg = self.f.ids["ids"]
        for prefix, spec in reg.items():
            d = spec["defined_in"]
            if prefix == "ST":
                for s in self.items(d["file"], "screens"):
                    for st in s.get("states") or []:
                        if isinstance(st, dict):
                            define(st.get("id"), d["file"], "ST")
                            self.state_parent[st.get("id")] = s.get("id")
            elif prefix == "CR":
                for cid, (rel, _) in self.crs.items():
                    define(cid, rel, "CR")
            else:
                for it in self.items(d["file"], d["key"]):
                    i = it.get("id")
                    if isinstance(i, str) and not re.match(spec["pattern"], i):
                        self.r.error("IDS", d["file"], f"{i!r} does not match {prefix} pattern")
                    define(i, d["file"], prefix)

    def check_refs(self):
        def walk(node, rel, path):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k == "meta":
                        continue
                    walk(v, rel, path + (k,))
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, rel, path + (i,))
            elif isinstance(node, str) and ID_RE.match(node):
                if self.is_definition(rel, path):
                    return
                if node not in self.defs:
                    self.r.error("IDS", rel, f"{'/'.join(map(str, path))}: reference {node} is not defined")
        for rel, doc in self.data.items():
            walk(doc, rel, ())
        for rel, (fm, body) in self.md.items():
            for m in sorted(set(x.group(0) for x in ID_IN_TEXT.finditer(body))):
                if m not in self.defs and not m.endswith("-000"):
                    self.r.warn("IDS", rel, f"mentions undefined ID {m}")
        for rel, fm in list(self.crs.values()):
            for x in fm.get("affects_ids") or []:
                if x not in self.defs:
                    self.r.warn("IDS", rel, f"affects undefined ID {x}")
            for a in fm.get("affects_artifacts") or []:
                if not self.exists(a):
                    self.r.warn("IDS", rel, f"affects missing artifact {a}")
        # state ↔ screen consistency
        def same_parent(rel, s, st, where):
            if st and s and st in self.state_parent and self.state_parent[st] != s:
                self.r.error("IDS", rel, f"{where}: state {st} belongs to {self.state_parent[st]}, not {s}")
        for fl in self.items("02-spec/spec.yaml", "flows"):
            for i, stp in enumerate(fl.get("steps") or []):
                if isinstance(stp, dict):
                    same_parent("02-spec/spec.yaml", stp.get("screen"), stp.get("state"), f"{fl.get('id')} step {i + 1}")
        for e in self.items("03-design/design-map.yaml", "entries"):
            same_parent("03-design/design-map.yaml", e.get("screen"), e.get("state"), "entry")
        # evidence files
        for ev in self.items("01-discovery/evidence.yaml", "evidence"):
            f = ev.get("file")
            if f:
                if not self.exists(f):
                    self.r.error("IDS", "01-discovery/evidence.yaml", f"{ev.get('id')}: file {f} missing")
                elif ev.get("sha256") and sha256_file(self.p(f)) != ev["sha256"]:
                    self.r.error("IDS", "01-discovery/evidence.yaml", f"{ev.get('id')}: sha256 mismatch for {f}")

    def is_definition(self, rel, path):
        if not path or path[-1] != "id":
            return False
        sites = {"01-discovery/evidence.yaml": "evidence", "01-discovery/screens.yaml": "screens",
                 "02-spec/spec.yaml": None, "04-architecture/backlog.yaml": "tasks",
                 "04-architecture/test-plan.yaml": "test_cases", "decisions.yaml": "decisions",
                 "questions.yaml": "questions"}
        if rel not in sites:
            return False
        return sites[rel] is None or path[0] == sites[rel]

    # content checks
    def supported_items(self):
        for s in self.items("01-discovery/screens.yaml", "screens"):
            yield "01-discovery/screens.yaml", s, "P1"
            for st in s.get("states") or []:
                if isinstance(st, dict):
                    yield "01-discovery/screens.yaml", st, "P1"
        for key in SPEC_KINDS:
            for it in self.items("02-spec/spec.yaml", key):
                yield "02-spec/spec.yaml", it, "P2"

    def check_basis(self):
        for rel, it, phase in self.supported_items():
            if it.get("basis") == "unknown" and it.get("confidence") != "low":
                self.emit(phase, "BASIS", rel, f"{it.get('id')}: unknown basis must have confidence low")
            for ev in it.get("evidence") or []:
                if ev in self.defs and self.defs[ev][1] != "EV":
                    self.emit(phase, "BASIS", rel, f"{it.get('id')}: {ev} is not evidence")
            if it.get("confidence") == "low" and it.get("scope", "in_scope") == "in_scope" and it.get("basis") != "unknown":
                self.r.warn("BASIS", rel, f"{it.get('id')}: low confidence — list in G1 self-review")

    def in_scope(self, key):
        return [x for x in self.items("02-spec/spec.yaml", key) if x.get("scope") == "in_scope"]

    def check_spec(self):
        if "02-spec/spec.yaml" not in self.data:
            return
        rel = "02-spec/spec.yaml"
        used = set()
        for f in self.in_scope("features"):
            used |= set(f.get("screens") or [])
            if not f.get("offline"):
                self.emit("P2", "OFFLINE", rel, f"{f.get('id')}: no offline strategy")
            elif f["offline"].get("strategy") == "optional_service":
                d = f["offline"].get("decision")
                if d in self.defs and self.dec_category(d) not in ("dependency", "architecture", "scope"):
                    self.emit("P2", "OFFLINE", rel, f"{f.get('id')}: {d} must be a dependency/architecture/scope decision")
        for fl in self.in_scope("flows"):
            used |= {s.get("screen") for s in fl.get("steps") or [] if isinstance(s, dict)}
        for s in self.items("01-discovery/screens.yaml", "screens"):
            if s.get("scope") == "in_scope" and s.get("id") not in used:
                self.emit("P2", "TRACE_SPEC", rel, f"in-scope screen {s.get('id')} not used by any in-scope feature or flow")
        for key in SPEC_KINDS:
            for it in self.in_scope(key):
                if it.get("basis") == "unknown":
                    lvl = "error" if self.states["P2"] in DONE_STATES else "warning"
                    self.r.add(lvl, "NO_UNKNOWN", rel, f"{it.get('id')}: in-scope item with unknown basis")

    def dec_category(self, dec_id):
        for d in self.items("decisions.yaml", "decisions"):
            if d.get("id") == dec_id:
                return d.get("category")
        return None

    def check_design(self):
        rel = "03-design/design-map.yaml"
        if rel not in self.data:
            return
        have = {(e.get("screen"), e.get("state")) for e in self.items(rel, "entries")}
        screens_with = {s for s, _ in have}
        need = set()
        for fl in self.in_scope("flows"):
            for s in fl.get("steps") or []:
                if isinstance(s, dict) and s.get("state"):
                    need.add((s.get("screen"), s.get("state")))
        for k in sorted(need - have):
            self.emit("P3", "TRACE_DESIGN", rel, f"state {k[1]} of {k[0]} used by a flow has no design entry")
        for f in self.in_scope("features"):
            for s in f.get("screens") or []:
                if s not in screens_with:
                    self.emit("P3", "TRACE_DESIGN", rel, f"screen {s} of {f.get('id')} has no design entry")

    def check_plan(self):
        bl, tp = "04-architecture/backlog.yaml", "04-architecture/test-plan.yaml"
        if bl in self.data:
            implemented = {x for t in self.items(bl, "tasks") for x in t.get("implements") or []}
            for key in SPEC_KINDS:
                for it in self.in_scope(key):
                    if it.get("id") not in implemented:
                        self.emit("P4", "TRACE_TASKS", bl, f"{it.get('id')} not implemented by any task")
            for t in self.items(bl, "tasks"):
                if t.get("external_dependency") and self.dec_category(t.get("decision")) not in ("dependency", "architecture"):
                    self.emit("P4", "DEPENDENCIES", bl, f"{t.get('id')}: external dependency needs a dependency/architecture decision")
                for tc in t.get("tests") or []:
                    if tc in self.defs and self.defs[tc][1] != "TC":
                        self.emit("P4", "IDS", bl, f"{t.get('id')}: {tc} is not a test case")
        if tp in self.data:
            verified = {x for t in self.items(tp, "test_cases") for x in t.get("verifies") or []}
            for key in ("features", "flows", "rules", "nfrs"):
                for it in self.in_scope(key):
                    if it.get("id") not in verified:
                        self.emit("P4", "TRACE_TESTS", tp, f"{it.get('id')} not verified by any test case")
        for t in self.items(bl, "tasks") + self.items(tp, "test_cases"):
            for ref in (t.get("implements") or []) + (t.get("verifies") or []):
                if ref in self.defs and self.find_spec(ref) and self.find_spec(ref).get("scope") == "out_of_scope":
                    self.r.warn("TRACE_TASKS", bl, f"{t.get('id')} links out-of-scope {ref}")

    def find_spec(self, i):
        for key in SPEC_KINDS:
            for it in self.items("02-spec/spec.yaml", key):
                if it.get("id") == i:
                    return it
        return None

    def check_execution(self):
        ts, tr = "05-implementation/task-status.yaml", "06-verification/test-results.yaml"
        tasks = [t.get("id") for t in self.items("04-architecture/backlog.yaml", "tasks")]
        if ts in self.data:
            status = {t.get("id"): t.get("status") for t in self.items(ts, "tasks")}
            for t in tasks:
                if t not in status:
                    self.emit("P5", "TASKS_DONE", ts, f"{t} has no status entry")
                elif status[t] != "done":
                    self.emit("P5", "TASKS_DONE", ts, f"{t} is {status[t]}")
        if tr in self.data:
            runs = self.items(tr, "runs")
            tcs = [t.get("id") for t in self.items("04-architecture/test-plan.yaml", "test_cases")]
            if not runs:
                self.emit("P6", "TRACE_RESULTS", tr, "no test runs recorded")
                return
            res = {r.get("tc"): r.get("result") for r in runs[-1].get("results") or [] if isinstance(r, dict)}
            for tc in tcs:
                if tc not in res or res[tc] == "not_run":
                    self.emit("P6", "TRACE_RESULTS", tr, f"{tc} has no result in {runs[-1].get('id')}")
                elif res[tc] != "pass":
                    self.r.warn("TRACE_RESULTS", tr, f"{tc} is {res[tc]} in {runs[-1].get('id')} — list in verification report")

    # approvals, versioning, invalidation, lifecycle
    def gate_scope(self, gate):
        paths = []
        for pid in self.f.workflow["gates"][gate]["covers"]:
            ph = self.f.phases[pid]
            for rel in list(ph["inputs"]) + [a["path"] for a in ph["outputs"]]:
                if rel not in paths:
                    paths.append(rel)
        return paths

    def check_approvals(self):
        approved_crs = {}
        for cid, (rel, fm) in self.crs.items():
            if fm.get("status") in ("approved", "applied"):
                for a in fm.get("affects_artifacts") or []:
                    approved_crs.setdefault(a.rstrip("/"), []).append(cid)
        stale_phases = set()
        for gate, (rel, fm) in sorted(self.gates.items()):
            if gate not in self.f.workflow["gates"]:
                self.r.error("SCHEMA", rel, f"unknown gate {gate}")
                continue
            covers = self.f.workflow["gates"][gate]["covers"]
            status = fm.get("status")
            if status in APPROVED:
                fps = fm.get("fingerprints") or {}
                missing = [p for p in self.gate_scope(gate) if p not in fps]
                for m in missing:
                    self.r.error("APPROVAL", rel, f"approved without fingerprint for {m}")
                stale = False
                for path, fp in fps.items():
                    if not self.exists(path):
                        self.r.error("APPROVAL", rel, f"approved artifact {path} no longer exists")
                        continue
                    if sha256_path(self.p(path)) == (fp or {}).get("sha256"):
                        continue
                    crs = approved_crs.get(path.rstrip("/"))
                    if not crs:
                        self.r.error("APPROVAL", rel, f"{path} changed after approval without an approved CR")
                    else:
                        stale = True
                        self.r.warn("STALE", rel, f"{path} changed via {', '.join(crs)} — {gate} needs re-review")
                    v_now, v_then = artifact_version(self.p(path)), (fp or {}).get("version")
                    if v_then is not None and v_now == v_then:
                        self.r.error("VERSION", path, f"content changed since {gate} approval but version is still {v_now}")
                if stale:
                    stale_phases |= set(covers)
        for p in sorted(set(stale_phases)):
            for d in self.f.downstream(p):
                if d not in stale_phases and self.states.get(d) not in ("not_started",):
                    stale_phases.add(d)
                    self.r.warn("STALE", "status.yaml", f"{d} is downstream of stale {p} — needs impact review")
        self.check_lifecycle(stale_phases)

    def check_lifecycle(self, stale_phases):
        for pid in self.f.order:
            state, gate = self.states[pid], self.f.gate_of(pid)
            g = self.gates.get(gate, (None, {}))[1]
            gstat = g.get("status")
            if pid in stale_phases and state not in ("stale", "in_progress", "in_review"):
                self.r.error("LIFECYCLE", "status.yaml", f"{pid} must be stale (approved input changed), is {state}")
            if state == "approved" and gstat not in APPROVED:
                self.r.error("LIFECYCLE", "status.yaml", f"{pid} is approved but {gate} is {gstat or 'missing'}")
            if state in ("in_review",) and gstat != "pending":
                self.r.error("LIFECYCLE", "status.yaml", f"{pid} is in_review but {gate} record is {gstat or 'missing'}")
            if state == "rejected" and gstat != "rejected":
                self.r.error("LIFECYCLE", "status.yaml", f"{pid} is rejected but {gate} is {gstat or 'missing'}")
            if gstat in APPROVED and pid not in stale_phases and state not in ("approved",):
                self.r.warn("LIFECYCLE", "status.yaml", f"{gate} approved but {pid} is {state}")
            if state == "complete" and self.f.phases[pid].get("gate"):
                self.r.error("LIFECYCLE", "status.yaml", f"{pid} is gated; use in_review instead of complete")
            if state != "not_started":
                for dep in self.f.phases[pid]["depends_on"]:
                    ok = {"approved"} | ({"complete", "in_review", "approved"} if not self.f.phases[dep].get("gate") else set())
                    if self.states.get(dep) not in ok:
                        self.r.error("LIFECYCLE", "status.yaml", f"{pid} is {state} but dependency {dep} is {self.states.get(dep)} (phase isolation)")
        cur = (self.data.get("status.yaml") or {}).get("current_phase")
        if cur and self.states.get(cur) in ("not_started",):
            self.r.warn("LIFECYCLE", "status.yaml", f"current_phase {cur} is not_started")

    def run(self):
        self.load()
        self.check_structure()
        self.collect_defs()
        self.check_refs()
        self.check_basis()
        self.check_spec()
        self.check_design()
        self.check_plan()
        self.check_execution()
        self.check_approvals()


# ── commands ─────────────────────────────────────────────────────────────────
def fill_placeholders(text, slug="template"):
    return text.replace("<slug>", slug).replace("YYYY-MM-DD", _dt.date.today().isoformat())


def check_foundation(fnd: Foundation, rep: Report):
    wf, ph = fnd.workflow, fnd.phases
    seen = {}
    for pid, a in fnd.all_artifacts():
        if a["path"] in seen:
            rep.error("FOUNDATION", "workflow.yaml", f"{a['path']} declared by {seen[a['path']]} and {pid} (duplicate artifact)")
        seen[a["path"]] = pid or "living"
        if a.get("schema") and a["schema"] not in fnd.schemas:
            rep.error("FOUNDATION", "workflow.yaml", f"{a['path']}: unknown schema {a['schema']}")
        if a.get("template"):
            t = os.path.join(TEMPLATE, a["template"])
            if not os.path.exists(t):
                rep.error("FOUNDATION", "templates", f"template missing for {a['path']}")
            elif a.get("schema"):
                with open(t, encoding="utf-8") as f:
                    txt = fill_placeholders(f.read())
                doc = json.loads(txt) if t.endswith(".json") else load_yaml_text(txt)
                for e in fnd.validator(a["schema"]).iter_errors(doc):
                    rep.error("FOUNDATION", a["template"], f"template invalid: {e.message}")
            elif a["format"] == "markdown":
                fm, _ = split_frontmatter(t)
                if fm is None or fm.get("phase") != pid:
                    rep.error("FOUNDATION", a["template"], f"template frontmatter missing or phase != {pid}")
        elif a["format"] != "dir" or a["path"] != "app/":
            rep.warn("FOUNDATION", "workflow.yaml", f"{a['path']} has no template")
    producers = {a["path"]: pid for pid, a in fnd.all_artifacts()}
    for pid in fnd.order:
        p = ph[pid]
        for d in p["depends_on"]:
            if d not in ph:
                rep.error("FOUNDATION", "workflow.yaml", f"{pid} depends on unknown {d}")
            elif fnd.order.index(d) >= fnd.order.index(pid):
                rep.error("FOUNDATION", "workflow.yaml", f"{pid} depends on later/same phase {d} (cycle risk)")
        up = fnd.upstream(pid)
        for rel in p["inputs"]:
            src = producers.get(rel)
            if src is None:
                rep.error("FOUNDATION", "workflow.yaml", f"{pid} input {rel} is produced by no phase")
            elif src != "living" and src not in up:
                rep.error("FOUNDATION", "workflow.yaml", f"{pid} input {rel} comes from {src}, which is not upstream")
        g = p.get("gate")
        if g and pid not in wf["gates"].get(g, {}).get("covers", []):
            rep.error("FOUNDATION", "workflow.yaml", f"{pid}.gate={g} but {g} does not cover it")
        if fnd.gate_of(pid) is None:
            rep.error("FOUNDATION", "workflow.yaml", f"{pid} is covered by no gate")
        if not p["outputs"]:
            rep.error("FOUNDATION", "workflow.yaml", f"{pid} has no outputs")
    consumed = {i for p in ph.values() for i in p["inputs"]}
    for pid, a in fnd.all_artifacts():
        if pid and pid != fnd.order[-1] and a["path"] not in consumed and a["format"] != "dir":
            rep.info("FOUNDATION", "workflow.yaml", f"{a['path']} ({pid}) is not a mandatory input of any later phase")
    for g, spec in wf["gates"].items():
        if g not in fnd.gates["gates"]:
            rep.error("FOUNDATION", "gates.yaml", f"no checklist for {g}")
        last = spec["covers"][-1]
        if ph[last].get("gate") != g:
            rep.error("FOUNDATION", "workflow.yaml", f"{g} must be the gate of its last covered phase {last}")
    for item in fnd.gates["common"] + [i for v in fnd.gates["gates"].values() for i in v]:
        if not re.match(fnd.ids["other"]["checklist_item"], item["id"]):
            rep.error("FOUNDATION", "gates.yaml", f"bad checklist id {item['id']}")
        if item["type"] == "auto" and item.get("code") not in CHECK_CODES:
            rep.error("FOUNDATION", "gates.yaml", f"{item['id']}: unknown check code {item.get('code')}")
    for prefix, spec in fnd.ids["ids"].items():
        f = spec["defined_in"]["file"]
        if "*" not in f and f not in producers:
            rep.error("FOUNDATION", "ids.yaml", f"{prefix} defined in {f}, which no phase produces")
    for name, s in fnd.schemas.items():
        try:
            Draft202012Validator.check_schema(s)
        except Exception as e:
            rep.error("FOUNDATION", f"schemas/{name}", str(e))


def cmd_fingerprint(fnd, product, gate):
    prod = Product(product, fnd, Report())
    if gate not in fnd.workflow["gates"]:
        sys.exit(f"unknown gate {gate}")
    print("fingerprints:")
    rc = 0
    for rel in prod.gate_scope(gate):
        if not prod.exists(rel):
            print(f"  # MISSING: {rel}")
            rc = 1
            continue
        v = artifact_version(prod.p(rel))
        print(f"  {rel}: {{sha256: {sha256_path(prod.p(rel))}, version: {json.dumps(v)}}}")
    return rc


def cmd_hash(fnd, product):
    prod = Product(product, fnd, Report())
    doc = load_data(prod.p("01-discovery/evidence.yaml")) or {}
    for ev in doc.get("evidence") or []:
        f = ev.get("file")
        if f and prod.exists(f):
            print(f"{ev.get('id')}: {sha256_file(prod.p(f))}  {f}")
    return 0


def cmd_trace(fnd, product):
    rep = Report()
    prod = Product(product, fnd, rep)
    prod.load()
    prod.collect_defs()
    tasks = prod.items("04-architecture/backlog.yaml", "tasks")
    tcs = prod.items("04-architecture/test-plan.yaml", "test_cases")
    runs = prod.items("06-verification/test-results.yaml", "runs")
    latest = {r.get("tc"): r.get("result") for r in (runs[-1].get("results") or [])} if runs else {}
    j = lambda xs: ", ".join(xs) if xs else "—"
    lines = ["<!-- GENERATED by tools/validation/factory.py trace — do not edit -->",
             f"# Traceability — {prod.slug}", "",
             f"Generated {_dt.date.today().isoformat()}. Latest run: {runs[-1].get('id') if runs else '—'}.", "",
             "| Item | Scope | Basis / confidence | Evidence | Screens | Tasks | Test cases | Latest results |",
             "|---|---|---|---|---|---|---|---|"]
    for key in SPEC_KINDS:
        for it in prod.items("02-spec/spec.yaml", key):
            i = it.get("id")
            scr = list(it.get("screens") or []) + [s.get("screen") for s in it.get("steps") or [] if isinstance(s, dict)]
            ts = [t.get("id") for t in tasks if i in (t.get("implements") or [])]
            cs = [t.get("id") for t in tcs if i in (t.get("verifies") or [])]
            rs = [f"{c}:{latest.get(c, 'not_run')}" for c in cs]
            lines.append(f"| {i} {it.get('title') or it.get('name') or it.get('statement', '')[:40]} | {it.get('scope')} | "
                         f"{it.get('basis')} / {it.get('confidence')} | {j(it.get('evidence') or [])} | {j(sorted(set(filter(None, scr))))} | "
                         f"{j(ts)} | {j(cs)} | {j(rs)} |")
    lines += ["", "## Screens", "", "| Screen | Scope | States | Used by |", "|---|---|---|---|"]
    for s in prod.items("01-discovery/screens.yaml", "screens"):
        users = [f.get("id") for k in ("features", "flows") for f in prod.items("02-spec/spec.yaml", k)
                 if s.get("id") in (f.get("screens") or []) or s.get("id") in [x.get("screen") for x in f.get("steps") or [] if isinstance(x, dict)]]
        lines.append(f"| {s.get('id')} {s.get('name')} | {s.get('scope')} | {j([st.get('id') for st in s.get('states') or []])} | {j(users)} |")
    os.makedirs(prod.p("_views"), exist_ok=True)
    with open(prod.p("_views/traceability.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {os.path.relpath(prod.p('_views/traceability.md'))}")
    return 0


# ── self-test ────────────────────────────────────────────────────────────────
def _selftest(fnd):
    tmp = tempfile.mkdtemp(prefix="factory-selftest-")
    ws = os.path.join(tmp, "demo-app")
    shutil.copytree(TEMPLATE, ws)
    for dp, _, fs in os.walk(ws):
        for fn in fs:
            p = os.path.join(dp, fn)
            if fn.endswith((".md", ".yaml", ".json")):
                with open(p, encoding="utf-8") as f:
                    t = fill_placeholders(f.read(), "demo-app")
                with open(p, "w", encoding="utf-8") as f:
                    f.write(t)
    os.remove(os.path.join(ws, "README.md"))
    today = _dt.date.today().isoformat()

    def dump(rel, extra):
        p = os.path.join(ws, rel)
        doc = load_data(p)
        doc.update(extra)
        with open(p, "w", encoding="utf-8") as f:
            if rel.endswith(".json"):
                json.dump(doc, f, indent=2)
            else:
                yaml.safe_dump(doc, f, sort_keys=False)

    def states(**kw):
        p = os.path.join(ws, "status.yaml")
        doc = load_data(p)
        for k, v in kw.items():
            doc["phases"][k] = {"state": v}
        with open(p, "w", encoding="utf-8") as f:
            yaml.safe_dump(doc, f, sort_keys=False)

    def check():
        rep = Report()
        Product(ws, fnd, rep).run()
        return rep

    results = []

    def expect(name, cond, rep=None):
        results.append((name, cond))
        if not cond and rep:
            rep.print()

    # 1. fresh workspace at P0: no errors
    r = check()
    expect("fresh workspace has no errors", not r.errors, r)

    # 2. populate a minimal valid product through P4
    ev = {"type": "adb_screenshot", "description": "x", "file": None, "captured_at": today, "captured_by": "t",
          "device": "emu", "app_version": "1.0", "redacted": True}
    dump("01-discovery/evidence.yaml", {"evidence": [dict(ev, id="EV-001")]})
    sup = {"basis": "observed", "confidence": "high", "evidence": ["EV-001"]}
    dump("01-discovery/screens.yaml", {"screens": [dict(sup, id="S-001", name="Home", purpose="p", scope="in_scope",
                                                        states=[dict(sup, id="ST-001", name="empty")])], "navigation": []})
    dump("02-spec/spec.yaml", {
        "features": [dict(sup, id="F-001", title="t", goal="g", priority="must", scope="in_scope", screens=["S-001"], offline={"strategy": "local"})],
        "flows": [dict(sup, id="FL-001", title="t", scope="in_scope", features=["F-001"], steps=[{"screen": "S-001", "state": "ST-001", "action": "a"}])],
        "rules": [dict(sup, id="BR-001", statement="s", scope="in_scope", features=["F-001"])],
        "entities": [], "nfrs": []})
    dump("03-design/design-map.yaml", {"figma_file": None, "entries": [{"screen": "S-001", "state": "ST-001"}]})
    dump("04-architecture/backlog.yaml", {"tasks": [{"id": "T-001", "title": "t", "implements": ["F-001", "FL-001", "BR-001"], "tests": ["TC-001"]}]})
    dump("04-architecture/test-plan.yaml", {"test_cases": [{"id": "TC-001", "title": "t", "verifies": ["F-001", "FL-001", "BR-001"], "level": "unit", "steps": ["s"], "expected": "e", "automated": True}]})
    states(P0="approved", P1="complete", P2="approved", P3="approved", P4="in_progress")
    # gate records for G0..G2 with real fingerprints
    for g in ("G0", "G1", "G2"):
        out = []
        for rel in Product(ws, fnd, Report()).gate_scope(g):
            out.append(f"  {rel}: {{sha256: {sha256_path(os.path.join(ws, rel))}, version: {json.dumps(artifact_version(os.path.join(ws, rel)))}}}")
        with open(os.path.join(ws, "gates", f"{g}.md"), "w") as f:
            f.write(f"---\ngate: {g}\nstatus: approved\nprepared_by: claude-code\nprepared_at: {today}\ncommit: abc\n"
                    f"approver: Tester\ndecided_at: {today}\nfingerprints:\n" + "\n".join(out) + "\n---\n# {g}\n")
    r = check()
    expect("valid populated product has no errors", not r.errors, r)

    # 3. duplicate + broken reference
    spec_p = os.path.join(ws, "02-spec/spec.yaml")
    with open(spec_p) as f:
        good_spec = f.read()
    dump("04-architecture/backlog.yaml", {"tasks": [{"id": "T-001", "title": "t", "implements": ["F-001", "FL-001", "BR-001", "BR-999"]},
                                                    {"id": "T-001", "title": "dup", "implements": ["F-001"]}]})
    r = check()
    expect("broken reference detected", any("BR-999" in i["message"] for i in r.errors))
    expect("duplicate ID detected", any("duplicate ID T-001" in i["message"] for i in r.errors))
    dump("04-architecture/backlog.yaml", {"tasks": [{"id": "T-001", "title": "t", "implements": ["F-001", "FL-001", "BR-001"], "tests": ["TC-001"]}]})

    # 4. invalid ID pattern
    dump("decisions.yaml", {"decisions": [{"id": "DEC-1", "date": today, "category": "product", "title": "t", "decision": "d", "decided_by": "x", "source": "chat"}]})
    r = check()
    expect("invalid ID pattern detected", "SCHEMA" in r.codes("error") or "IDS" in r.codes("error"))
    dump("decisions.yaml", {"decisions": []})

    # 5. missing required artifact for a completed phase
    os.rename(os.path.join(ws, "01-discovery/discovery-report.md"), os.path.join(tmp, "dr.md"))
    r = check()
    expect("missing required artifact detected", any(i["code"] == "STRUCTURE" and "discovery-report" in i["file"] for i in r.errors))
    os.rename(os.path.join(tmp, "dr.md"), os.path.join(ws, "01-discovery/discovery-report.md"))

    # 6. unauthorized change to approved spec
    with open(spec_p, "a") as f:
        f.write("# edit\n")
    r = check()
    expect("unauthorized change to approved artifact detected", "APPROVAL" in r.codes("error"))

    # 7. same change with approved CR -> stale G1, G2 and downstream P3/P4; version not bumped -> VERSION
    with open(os.path.join(ws, "changes", "CR-001.md"), "w") as f:
        f.write(f"---\nid: CR-001\ntitle: t\nstatus: approved\nraised_by: claude-code\nraised_at: {today}\n"
                f"affects_ids: [F-001]\naffects_artifacts: [02-spec/spec.yaml]\napprover: Tester\ndecided_at: {today}\n---\n# CR\n")
    r = check()
    expect("approved CR turns change into STALE", "STALE" in r.codes() and "APPROVAL" not in r.codes("error"), r if "APPROVAL" in r.codes("error") else None)
    expect("version bump required", "VERSION" in r.codes("error"))
    expect("downstream phase must be stale", any(i["code"] == "LIFECYCLE" and "P3 must be stale" in i["message"] for i in r.errors))
    with open(spec_p, "w") as f:
        f.write(good_spec)
    os.remove(os.path.join(ws, "changes", "CR-001.md"))

    # 8. phase isolation
    states(P5="in_progress")
    r = check()
    expect("phase isolation violation detected", any(i["code"] == "LIFECYCLE" and "P5" in i["message"] for i in r.errors))
    states(P5="not_started")

    # 9. traceability gaps when P4 is in review
    dump("04-architecture/test-plan.yaml", {"test_cases": []})
    states(P4="in_review")
    r = check()
    expect("missing test coverage detected", "TRACE_TESTS" in r.codes("error"))

    # 10. product theme fails design-system check (low contrast override)
    theme_p = os.path.join(ws, "03-design/theme.json")
    with open(theme_p) as f:
        good_theme = f.read()
    bad = json.loads(good_theme)
    bad["overrides"] = {"color.light.onSurface": "{palette.neutral.90}"}
    with open(theme_p, "w") as f:
        json.dump(bad, f)
    r = check()
    expect("theme contrast failure detected", any(i["code"] == "DESIGN" and "contrast" in i["message"] for i in r.errors))
    with open(theme_p, "w") as f:
        f.write(good_theme)

    shutil.rmtree(tmp)
    ok = all(c for _, c in results)
    for name, c in results:
        print(f"{'PASS' if c else 'FAIL'}  {name}")
    print(f"\n{sum(c for _, c in results)}/{len(results)} passed")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check-foundation")
    c = sub.add_parser("check"); c.add_argument("product"); c.add_argument("--json", action="store_true")
    fp = sub.add_parser("fingerprint"); fp.add_argument("product"); fp.add_argument("--gate", required=True)
    h = sub.add_parser("hash"); h.add_argument("product")
    t = sub.add_parser("trace"); t.add_argument("product")
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    fnd = Foundation()
    if a.cmd == "check-foundation":
        rep = Report()
        check_foundation(fnd, rep)
        rep.print()
        return 1 if rep.errors else 0
    if a.cmd == "check":
        if not os.path.isdir(a.product):
            sys.exit(f"not a directory: {a.product}")
        rep = Report()
        Product(a.product, fnd, rep).run()
        rep.print(a.json)
        return 1 if rep.errors else 0
    if a.cmd == "fingerprint":
        return cmd_fingerprint(fnd, a.product, a.gate)
    if a.cmd == "hash":
        return cmd_hash(fnd, a.product)
    if a.cmd == "trace":
        return cmd_trace(fnd, a.product)
    if a.cmd == "selftest":
        return _selftest(fnd)
    return 2


if __name__ == "__main__":
    sys.exit(main())
