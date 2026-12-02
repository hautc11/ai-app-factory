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
  init <slug> --name N [--dest D]     Create products/<slug> from the workspace template (P0 start; never overwrites).
  preflight <product> --skill S       Entry check of a phase skill (.claude/skills/phase-skills.yaml): lifecycle,
                                      dependencies, phase isolation, mandatory inputs, upstream integrity.
  postflight <product> --skill S      Exit check: outputs filled (no placeholders, self-review complete); for a
                                      phase's final skill the phase validates as complete / in review.
  gatecheck <product> --gate G        Prepared gate record: pending, fresh fingerprints, full checklist, sections.
  status <product> [--json]           Phase states, gates, reviews, open questions/CRs, next action.
  next <product> [--json]             Next action for /app-next: run_skill | apply_cr | invalidate |
                                      human_decision | blocked | done (with skill, phase, task, checkpoint, reason,
                                      blockers); resumes discovery/design/verification checkpoints batch by batch.
  approve <product> [--gate G|--cr CR|--checkpoint DCn] --decision D [--approver NAME] --statement TEXT [--conditions C ...]
                                      Record a human decision (re-validates the gate first; used by /app-approve).
                                      No target: the single pending item. No --approver: product.yaml product.approver.
                                      Gate records store factory_version/factory_commit.
  pending <product> [--json]          Items awaiting a human decision (gates with gatecheck, CRs, design checkpoints).
  cr-impact <product> --ids ID... [--artifacts P...]   Traced impact of a change (read-only).
  cr-new <product> --title T --change C --reason R --ids ID... [--artifacts P...]
                                      Create changes/CR-###.md (pending) with the traced impact (/app-change).
  cr-applied <product> --cr CR-###    After editing an approved CR's artifacts: verify versions, set the CR
                                      applied and the affected phases stale (apply_cr in /app-next).
  doctor <product>                    Product repository health: layout, factory manifest integrity, registry, agents.

Layouts: in the factory repository this file is tools/validation/factory.py (products are separate
repositories); in a product repository it is installed as .factory/tools/validation/factory.py and the
product root is the repository root (`.`).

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

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))   # factory root, or <product>/.factory
IN_PRODUCT = os.path.basename(ROOT) == ".factory"
REPO = os.path.dirname(ROOT) if IN_PRODUCT else ROOT
FOUNDATION = os.path.join(ROOT, "foundation")
TEMPLATE = os.path.join(FOUNDATION, "templates", "product-workspace")
SKILLS = os.environ.get("AIF_SKILLS_DIR") or (
    os.path.join(REPO, ".claude", "skills") if IN_PRODUCT else os.path.join(ROOT, "product-template", ".claude", "skills"))
PRODUCTS = REPO if IN_PRODUCT else os.path.join(ROOT, "products")   # legacy in-factory workspaces (init --dest)
NOT_APPROVERS = {"claude", "claude-code", "agent", "assistant", "ai"}
PLACEHOLDERS = ("<slug>", "YYYY-MM-DD", "<New Product Name>", "<Product name>")
RESULT_COL = "Result (pass/fail/n.a.)"

ID_RE = re.compile(r"^(EV|S|ST|F|FL|BR|E|NFR|T|TC|DEC|Q|CR|BUG)-\d{3,}$")
ID_IN_TEXT = re.compile(r"(?<![\w-])(EV|S|ST|F|FL|BR|E|NFR|T|TC|DEC|Q|CR|BUG)-\d{3,}(?![\w-])")
SPEC_KINDS = {"features": "F", "flows": "FL", "rules": "BR", "entities": "E", "nfrs": "NFR"}
DONE_STATES = {"complete", "in_review", "approved", "stale", "rejected"}
APPROVED = {"approved", "approved_with_conditions"}
CHECK_CODES = {"STRUCTURE", "SCHEMA", "IDS", "BASIS", "TRACE_SPEC", "NO_UNKNOWN", "OFFLINE", "TRACE_DESIGN",
               "TRACE_TASKS", "TRACE_TESTS", "DEPENDENCIES", "TASKS_DONE", "TRACE_RESULTS", "APPROVAL",
               "VERSION", "STALE", "LIFECYCLE", "PLACEHOLDER", "FOUNDATION", "REVIEW",
               "EXPLORATION", "DESIGN_PROGRESS", "DEFECTS", "REGRESSION", "EQUIVALENCE"}
OPEN_DEFECT = {"open", "fixing", "fixed", "blocked"}
FIX_CAP = 3                      # fix iterations per defect before it is reported as a blocker
EQUIV_STATUS = ("equivalent", "intentionally_different", "missing")
RESUME_KINDS = {"exploration", "design", "verification"}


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
    def __init__(self, root=FOUNDATION, skills=SKILLS):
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
        # requirements added by a later factory version (`since`): relaxed for gates approved under an older one
        self.code_since = {i["code"]: str(i["since"]) for i in self.gates["common"] + [x for v in self.gates["gates"].values() for x in v]
                           if i.get("code") and i.get("since")}
        self.output_since = {a["path"]: str(a["since"]) for p in self.workflow["phases"] for a in p["outputs"] if a.get("since")}
        self.order = [p["id"] for p in self.workflow["phases"]]
        self.skills_dir = skills
        reg = os.path.join(skills, "phase-skills.yaml")
        self.skills = load_yaml(reg) if os.path.exists(reg) else None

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


def parse_version(v):
    """'0.3.0' -> (0, 3, 0); None/'' -> (0,) (gate records written before 0.3.0 carry no factory_version)."""
    try:
        return tuple(int(x) for x in str(v).split(".")) if v else (0,)
    except ValueError:
        return (0,)


def current_factory(product=None):
    """(version, commit) of the factory in use: the product lock (.factory/manifest.yaml) when present,
    else this installation's manifest / the factory repository's factory.yaml."""
    cands = ([os.path.join(product, ".factory", "manifest.yaml")] if product else []) + \
            [os.path.join(ROOT, "manifest.yaml"), os.path.join(ROOT, "factory.yaml")]
    for c in cands:
        if os.path.isfile(c):
            try:
                f = (load_yaml(c) or {}).get("factory") or {}
            except Exception:
                continue
            if f.get("version"):
                return str(f["version"]), f.get("commit")
    return None, None


# ── product model ────────────────────────────────────────────────────────────
def product_slug(path):
    """Slug from .factory/product.yaml (product repositories), else the directory name."""
    cfg = os.path.join(path, ".factory", "product.yaml")
    try:
        slug = ((load_yaml(cfg) or {}).get("product") or {}).get("slug")
        if slug:
            return slug
    except Exception:
        pass
    return os.path.basename(os.path.abspath(path).rstrip("/"))


class Product:
    def __init__(self, path, fnd: Foundation, report: Report, assume=None):
        self.path = os.path.abspath(path)
        self.assumed = dict(assume or {})   # phase -> state to evaluate as (postflight / gatecheck)
        self.actual = {}                   # phase states as recorded in status.yaml
        self.slug = product_slug(self.path)
        self.reviews = {}        # skill -> [(n, rel, fm)] sorted by n
        self.stale_phases = set()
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
            self.set_states(load_data(self.p("status.yaml")) or {})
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
        self.set_states(self.data.get("status.yaml") or {})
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
        for vp in sorted(glob.glob(self.p("reviews/app-*-[0-9]*.md"))):
            rel = os.path.relpath(vp, self.path)
            m = re.fullmatch(r"(app-[a-z-]+)-(\d+)\.md", os.path.basename(vp))
            fm, _ = split_frontmatter(vp)
            if not m or fm is None:
                self.r.error("REVIEW", rel, "review record needs frontmatter and a name reviews/<skill>-NN.md")
                continue
            self.schema_check(rel, "review-record", fm)
            if fm.get("skill") != m.group(1):
                self.r.error("REVIEW", rel, f"skill {fm.get('skill')!r} does not match file name")
            if fm.get("product") != self.slug:
                self.r.error("PLACEHOLDER", rel, f"product is {fm.get('product')!r}, expected {self.slug!r}")
            self.reviews.setdefault(m.group(1), []).append((int(m.group(2)), rel, fm))
        for v in self.reviews.values():
            v.sort(key=lambda x: x[0])
    def set_states(self, st):
        for pid, v in ((st.get("phases") or {}).items() if isinstance(st, dict) else []):
            if isinstance(v, dict) and v.get("state"):
                self.states[pid] = self.actual[pid] = v["state"]
        self.states.update(self.assumed)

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
                    if a.get("since") and self.relaxed(pid, str(a["since"])):
                        self.r.warn("STRUCTURE", a["path"], f"output of {pid} added in factory {a['since']}; "
                                    f"{self.f.gate_of(pid)} was approved under {self.approved_under(pid) or 'an older factory'} "
                                    "(re-review recommended; add it only through a CR)")
                    elif state in DONE_STATES:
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
                 "questions.yaml": "questions", "06-verification/defects.yaml": "defects"}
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
                elif status[t] == "rework" and self.states.get("P6") in WORKING:
                    self.r.warn("TASKS_DONE", ts, f"{t} is in rework for a P6 defect (allowed while P6 is {self.states['P6']})")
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
                cur = parse_version(current_factory(self.path)[0])
                older = parse_version(fm.get("factory_version")) < cur
                for m in missing:
                    if older:   # scope grew in a later factory version; the approval stays valid
                        self.r.warn("APPROVAL", rel, f"{m} entered the scope of {gate} after its approval "
                                    f"(factory {fm.get('factory_version') or '< 0.3.0'}); re-review recommended")
                    else:
                        self.r.error("APPROVAL", rel, f"approved without fingerprint for {m}")
                stale, changed = False, set()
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
                        changed.add(path)
                        self.r.warn("STALE", rel, f"{path} changed via {', '.join(crs)} — {gate} needs re-review")
                    v_now, v_then = artifact_version(self.p(path)), (fp or {}).get("version")
                    if v_then is not None and v_now == v_then:
                        self.r.error("VERSION", path, f"content changed since {gate} approval but version is still {v_now}")
                if stale:
                    for pid in covers:   # gated phase always; a non-gated covered phase only if its own files changed
                        ph = self.f.phases[pid]
                        own = set(ph["inputs"]) | {a["path"] for a in ph["outputs"]}
                        if ph.get("gate") == gate or own & changed:
                            stale_phases.add(pid)
        for p in sorted(set(stale_phases)):
            for d in self.f.downstream(p):
                if d not in stale_phases and self.states.get(d) not in ("not_started",):
                    stale_phases.add(d)
                    self.r.warn("STALE", "status.yaml", f"{d} is downstream of stale {p} — needs impact review")
        self.stale_phases = set(stale_phases)
        self.check_lifecycle(stale_phases)

    # change impact (CR) -----------------------------------------------------
    def impact(self, ids=(), artifacts=()):
        """Transitive impact of changing `ids` / `artifacts`: items that reference an affected item
        (reverse trace links), the artifacts that define or mention them, approved gates that become
        stale, downstream phases, and affected test cases."""
        items = []   # (rel, id or None, refs)
        for rel, doc in self.data.items():
            if not isinstance(doc, dict) or rel in ("status.yaml", "decisions.yaml", "questions.yaml"):
                continue
            for k, v in doc.items():
                if k == "meta" or not isinstance(v, list):
                    continue
                for it in v:
                    if isinstance(it, dict):
                        refs = {m.group(0) for m in ID_IN_TEXT.finditer(json.dumps(it))}
                        own = it.get("id") if isinstance(it.get("id"), str) else None
                        items.append((rel, own, refs - {own}))
                        if rel == "01-discovery/screens.yaml":   # states live inside screens
                            for st in it.get("states") or []:
                                if isinstance(st, dict) and st.get("id"):
                                    items.append((rel, st["id"], {it.get("id")}))
        affected = set(ids)
        while True:
            new = {own for rel, own, refs in items if own and own not in affected and refs & affected}
            if not new:
                break
            affected |= new
        arts = set(a.rstrip("/") + ("/" if a.endswith("/") else "") for a in artifacts)
        for rel, own, refs in items:
            if (own and own in affected) or (not own and refs & affected):
                arts.add(rel)
        for rel, (_, body) in self.md.items():
            if {m.group(0) for m in ID_IN_TEXT.finditer(body or "")} & affected:
                arts.add(rel)
        if any(i.startswith("T-") for i in affected) and self.exists("app/"):
            arts.add("app/")
        approved_scope = {}
        for gate, (_, fm) in self.gates.items():
            if fm.get("status") in APPROVED and gate in self.f.workflow["gates"]:
                for path in self.gate_scope(gate):
                    approved_scope.setdefault(path, set()).add(gate)
        direct = sorted({g for a in arts for g in approved_scope.get(a, ())})
        phases = set()
        for g in direct:
            for pid in self.f.workflow["gates"][g]["covers"]:
                ph = self.f.phases[pid]
                own = set(ph["inputs"]) | {a["path"] for a in ph["outputs"]}
                if ph.get("gate") == g or own & arts:
                    phases.add(pid)
        for pid in list(phases):
            phases |= {d for d in self.f.downstream(pid) if self.states.get(d) != "not_started"}
        stale_gates = sorted({self.f.gate_of(p) for p in phases if self.f.gate_of(p) in self.gates
                              and self.gates[self.f.gate_of(p)][1].get("status") in APPROVED})
        kind = lambda pre: sorted(i for i in affected if i.split("-")[0] == pre)
        return {"ids": sorted(affected), "artifacts": sorted(arts),
                "approved_artifacts": sorted(a for a in arts if a in approved_scope),
                "stale_gates": stale_gates, "stale_phases": sorted(phases),
                "test_cases": kind("TC"), "tasks": kind("T")}

    def check_lifecycle(self, stale_phases):
        for pid in self.f.order:
            state, gate = self.states[pid], self.f.gate_of(pid)
            g = self.gates.get(gate, (None, {}))[1]
            gstat = g.get("status")
            if self.assumed.get(pid) == "in_review":
                gstat = "pending"  # evaluated as if the gate were being (re-)prepared (postflight)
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
                    ok = {"approved"} | ({"complete"} if not self.f.phases[dep].get("gate") else set())
                    if self.states.get(dep) not in ok:
                        self.r.error("LIFECYCLE", "status.yaml", f"{pid} is {state} but dependency {dep} is {self.states.get(dep)} (phase isolation)")
        cur = (self.data.get("status.yaml") or {}).get("current_phase")
        if cur and self.states.get(cur) in ("not_started",):
            self.r.warn("LIFECYCLE", "status.yaml", f"current_phase {cur} is not_started")

    def review_problems(self, phases):
        """Reviewed skills of `phases` whose latest review record is missing or `fail`."""
        out = []
        for name, sk in skill_registry(self.f, required=False).items():
            if sk.get("phase") in phases and sk.get("reviewer"):
                recs = self.reviews.get(name) or []
                if not recs:
                    out.append((name, f"no independent review of {name} (reviews/{name}-NN.md by {sk['reviewer']})"))
                elif recs[-1][2].get("verdict") == "fail":
                    out.append((name, f"latest review {recs[-1][1]} is fail: fix blocking findings and re-review"))
        return out

    def check_reviews(self):
        """REVIEW: phases recorded as in_review/approved need passing reviews (gates require them)."""
        phases = {p for p in self.f.order if self.actual.get(p) in ("in_review", "approved")}
        for gate, spec in self.f.workflow["gates"].items():
            if any(self.actual.get(p) in ("in_review", "approved") for p in spec["covers"] if self.f.phases[p].get("gate")):
                phases |= set(spec["covers"])
        for _, msg in self.review_problems(phases):
            self.r.error("REVIEW", "reviews/", msg)

    # factory-version validity of approvals -----------------------------------
    def approved_under(self, phase):
        """factory_version stored in the approved gate record covering `phase` (None if not approved;
        '' when the record predates the field)."""
        rec = self.gates.get(self.f.gate_of(phase))
        if not rec or rec[1].get("status") not in APPROVED:
            return None
        return rec[1].get("factory_version") or ""

    def relaxed(self, phase, since):
        """A requirement introduced in factory `since` does not apply to a phase approved under an older
        factory version (it stays valid; new requirements reach it only through a human-raised CR)."""
        v = self.approved_under(phase)
        return v is not None and parse_version(v) < parse_version(since)

    def req(self, phase, code, where, msg):
        since = self.f.code_since.get(code)
        if since and self.relaxed(phase, since):
            self.r.warn(code, where, f"{msg} [requirement of factory {since}; {self.f.gate_of(phase)} approved under "
                                     f"{self.approved_under(phase) or '< ' + since} stays valid — re-review recommended]")
        else:
            self.emit(phase, code, where, msg)

    # P1 discovery checkpoint --------------------------------------------------
    EXPLORATION = "01-discovery/exploration-state.yaml"

    def exploration_open(self):
        """(untried frontier actions, pending screens, accepted DEC) of the discovery checkpoint."""
        doc = self.data.get(self.EXPLORATION)
        if not isinstance(doc, dict):
            return None
        untried = [f"{f.get('screen')}: {f.get('action')}" for f in doc.get("frontier") or []
                   if isinstance(f, dict) and f.get("status") == "untried"]
        pending = [s.get("key") for s in doc.get("screens") or [] if isinstance(s, dict) and s.get("status") == "pending"]
        return {"untried": untried, "pending": pending, "accepted": doc.get("coverage_accepted"),
                "visited": sum(1 for s in doc.get("screens") or [] if isinstance(s, dict) and s.get("status") == "visited")}

    def exploration_problems(self):
        """Why discovery may not finish yet ([] = frontier empty, or coverage accepted by a human DEC)."""
        x = self.exploration_open()
        if x is None:
            return [f"{self.EXPLORATION} missing or unreadable"]
        if x["accepted"]:
            return [] if x["accepted"] in self.defs else [f"coverage_accepted {x['accepted']} is not a recorded decision"]
        out = []
        if not x["visited"]:
            out.append("no screen explored yet")
        if x["untried"]:
            out.append(f"{len(x['untried'])} untried frontier action(s), e.g. {x['untried'][0]}")
        if x["pending"]:
            out.append(f"{len(x['pending'])} pending screen(s): {', '.join(x['pending'][:5])}")
        return out

    def check_exploration(self):
        rel = self.EXPLORATION
        doc = self.data.get(rel)
        if not isinstance(doc, dict):
            return
        keys = {s.get("key") for s in doc.get("screens") or [] if isinstance(s, dict)}
        areas = {a.get("key") for a in doc.get("areas") or [] if isinstance(a, dict)}
        for s in doc.get("screens") or []:
            if isinstance(s, dict):
                if s.get("area") and s["area"] not in areas:
                    self.r.error("EXPLORATION", rel, f"screen {s.get('key')}: unknown area {s['area']}")
                if s.get("status") == "visited" and not s.get("evidence"):
                    self.r.warn("EXPLORATION", rel, f"screen {s.get('key')} visited without evidence")
        for f in doc.get("frontier") or []:
            if isinstance(f, dict):
                if f.get("screen") not in keys:
                    self.r.error("EXPLORATION", rel, f"frontier action on unknown screen {f.get('screen')}")
                if f.get("status") == "skipped" and not f.get("note"):
                    self.r.error("EXPLORATION", rel, f"skipped action '{f.get('action')}' on {f.get('screen')} needs a note")
        for e in doc.get("edges") or []:
            if isinstance(e, dict):
                for end in ("from", "to"):
                    if e.get(end) not in keys:
                        self.r.error("EXPLORATION", rel, f"edge {e.get('from')} -> {e.get('to')}: unknown screen {e.get(end)}")
        lp = doc.get("last_position")
        if isinstance(lp, dict) and lp.get("screen") not in keys:
            self.r.error("EXPLORATION", rel, f"last_position {lp.get('screen')} is not a known screen")
        acc = doc.get("coverage_accepted")
        if acc and acc in self.defs and self.dec_category(acc) != "scope":
            self.r.error("EXPLORATION", rel, f"coverage_accepted {acc} must be a scope decision")
        if self.states.get("P1") in DONE_STATES:
            for msg in self.exploration_problems():
                self.req("P1", "EXPLORATION", rel, f"discovery incomplete: {msg} — continue /app-discover, or the "
                         "human accepts the coverage (DEC, coverage_accepted)")

    # P3 design checkpoints ----------------------------------------------------
    DESIGN_PROGRESS = "03-design/design-progress.yaml"

    def checkpoints(self):
        doc = self.data.get(self.DESIGN_PROGRESS)
        return [c for c in (doc or {}).get("checkpoints") or [] if isinstance(c, dict)] if isinstance(doc, dict) else []

    def design_problems(self):
        """Why G2 cannot be prepared yet (checkpoint order, acceptance, flow coverage)."""
        cps = self.checkpoints()
        by = {c.get("id"): c for c in cps}
        out = []
        if "DC1" not in by:
            return ["DC1 (visual direction) is not planned yet"]
        for c in cps:
            if c.get("status") != "accepted":
                out.append(f"{c.get('id')} is {c.get('status')}")
        covered = {f for c in cps if c.get("status") == "accepted" for f in c.get("flows") or []}
        for fl in self.in_scope("flows"):
            if fl.get("id") not in covered:
                out.append(f"in-scope flow {fl.get('id')} is in no accepted checkpoint")
        return out

    def check_design_progress(self):
        rel = self.DESIGN_PROGRESS
        if rel not in self.data:
            return
        cps = self.checkpoints()
        ids = [c.get("id") for c in cps]
        for d in sorted({i for i in ids if ids.count(i) > 1}):
            self.r.error("DESIGN_PROGRESS", rel, f"duplicate checkpoint {d}")
        dc1 = next((c for c in cps if c.get("id") == "DC1"), None)
        flows = {f.get("id") for f in self.in_scope("flows")}
        for c in cps:
            cid, kind, st = c.get("id"), c.get("kind"), c.get("status")
            if (cid == "DC1") != (kind == "visual_direction"):
                self.r.error("DESIGN_PROGRESS", rel, f"{cid}: DC1 and only DC1 is the visual_direction checkpoint")
            if kind == "flow":
                if not c.get("flows"):
                    self.r.error("DESIGN_PROGRESS", rel, f"{cid}: a flow checkpoint names its FL")
                for f in c.get("flows") or []:
                    if f not in flows:
                        self.r.warn("DESIGN_PROGRESS", rel, f"{cid}: {f} is not an in-scope flow")
                if st != "planned" and (dc1 or {}).get("status") != "accepted":
                    self.r.error("DESIGN_PROGRESS", rel, f"{cid} is {st} before DC1 (visual direction) was accepted")
            dec = c.get("decision")
            if st in ("accepted", "changes_requested"):
                if not isinstance(dec, dict) or dec.get("decision") != st:
                    self.r.error("DESIGN_PROGRESS", rel, f"{cid} is {st} without a matching human decision "
                                 "(record it with `factory approve . --checkpoint`)")
                elif str(dec.get("by", "")).strip().lower() in NOT_APPROVERS:
                    self.r.error("DESIGN_PROGRESS", rel, f"{cid}: decided by {dec.get('by')!r} — only a human decides")
            if st in ("awaiting_review", "accepted") and not c.get("screenshots"):
                self.r.warn("DESIGN_PROGRESS", rel, f"{cid}: no screenshots listed for the review")
        if self.states.get("P3") in DONE_STATES:
            for msg in self.design_problems():
                self.req("P3", "DESIGN_PROGRESS", rel, msg)

    # P6 defects, regression, equivalence --------------------------------------
    DEFECTS = "06-verification/defects.yaml"
    EQUIVALENCE = "06-verification/equivalence-report.md"

    def defects(self):
        return self.items(self.DEFECTS, "defects")

    def task_states(self):
        return {t.get("id"): t for t in self.items("05-implementation/task-status.yaml", "tasks")}

    def check_defects(self):
        rel = self.DEFECTS
        if rel not in self.data:
            return
        runs = [r.get("id") for r in self.items("06-verification/test-results.yaml", "runs")]
        tasks = self.task_states()
        rework_needed = {}
        for d in self.defects():
            i, st, rca = d.get("id"), d.get("status"), d.get("rca") or {}
            cls = rca.get("class") if isinstance(rca, dict) else None
            if st != "open" and not cls:
                self.r.error("DEFECTS", rel, f"{i} is {st} without a root-cause analysis (rca)")
            if cls == "implementation" and st in ("open", "fixing"):
                if not d.get("task"):
                    self.r.error("DEFECTS", rel, f"{i}: implementation defect names no task (task: [T-###])")
                for t in d.get("task") or []:
                    rework_needed.setdefault(t, []).append(i)
            if st in ("fixed", "verified") and cls != "implementation":
                self.r.error("DEFECTS", rel, f"{i} is {st} but rca class is {cls} (only implementation defects are fixed in code)")
            if st in ("fixed", "verified") and not d.get("fix_commits"):
                self.r.error("DEFECTS", rel, f"{i} is {st} without fix_commits")
            if st == "verified":
                v = d.get("verified_in_run")
                if v not in runs:
                    self.r.error("DEFECTS", rel, f"{i} verified_in_run {v!r} is not a recorded run")
            if st == "cr":
                if cls not in ("test", "spec"):
                    self.r.error("DEFECTS", rel, f"{i}: status cr needs rca class test or spec")
                if not d.get("cr"):
                    self.r.error("DEFECTS", rel, f"{i}: status cr names no CR")
            if st == "blocked" and not d.get("blocker"):
                self.r.error("DEFECTS", rel, f"{i}: blocked without a blocker description")
            if (d.get("fix_iterations") or 0) >= FIX_CAP and st in ("open", "fixing"):
                self.r.error("DEFECTS", rel, f"{i}: {FIX_CAP} fix iterations used — set blocked and report to the human")
            if d.get("found_in_run") and d["found_in_run"] not in runs:
                self.r.warn("DEFECTS", rel, f"{i}: found_in_run {d['found_in_run']} is not a recorded run")
        ts = "05-implementation/task-status.yaml"
        for t, bugs in sorted(rework_needed.items()):
            if t in tasks and tasks[t].get("status") not in ("rework", "in_progress"):
                self.emit("P6", "DEFECTS", ts, f"{t} must be in rework for {', '.join(bugs)} (is {tasks[t].get('status')})")
        for t, row in tasks.items():
            if row.get("status") == "rework" and t not in rework_needed:
                self.r.error("DEFECTS", ts, f"{t} is in rework but no open implementation defect names it")
        if self.states.get("P6") in DONE_STATES:
            for msg in self.defect_problems():
                self.req("P6", "DEFECTS", rel, msg)

    def defect_problems(self):
        """Defects that block G4: anything not verified, or not resolved by an approved/applied CR."""
        out = []
        for d in self.defects():
            st = d.get("status")
            if st in OPEN_DEFECT:
                out.append(f"{d.get('id')} is {st}")
            elif st == "cr":
                c = self.crs.get(d.get("cr"))
                if not c or c[1].get("status") not in ("approved", "applied"):
                    out.append(f"{d.get('id')} waits for {d.get('cr')} ({c[1].get('status') if c else 'missing'})")
        return out

    def regression_problems(self):
        """G4 needs a final full regression run: latest run kind regression, every TC pass, after every fix."""
        runs = self.items("06-verification/test-results.yaml", "runs")
        if not runs:
            return ["no test runs recorded"]
        last = runs[-1]
        out = []
        if last.get("kind") != "regression":
            out.append(f"latest run {last.get('id')} is {last.get('kind') or 'unspecified'}, not a full regression run")
        res = {r.get("tc"): r.get("result") for r in last.get("results") or [] if isinstance(r, dict)}
        tcs = [t.get("id") for t in self.items("04-architecture/test-plan.yaml", "test_cases")]
        bad = [f"{tc}:{res.get(tc, 'missing')}" for tc in tcs if res.get(tc) != "pass"]
        if bad:
            out.append(f"{last.get('id')} does not pass every TC ({', '.join(bad[:6])})")
        for d in self.defects():   # a fix after the last run: the regression run must come after it
            if d.get("status") == "fixed":
                out.append(f"{d.get('id')} fixed but not retested (run the regression after the last fix)")
        return out

    def check_regression(self):
        if self.states.get("P6") in DONE_STATES and "06-verification/test-results.yaml" in self.data:
            for msg in self.regression_problems():
                self.req("P6", "REGRESSION", "06-verification/test-results.yaml", msg)

    def equivalence_rows(self):
        fm_body = self.md.get(self.EQUIVALENCE)
        if not fm_body:
            return None
        sec = md_section(fm_body[1] or "", "Equivalence") or ""
        rows = []
        for header, rs in md_tables(sec):
            if "ID" in header and "Status" in header:
                k, s = header.index("ID"), header.index("Status")
                for r in rs:
                    rows.append({"id": r[k] if k < len(r) else "", "status": (r[s] if s < len(r) else "").strip().lower(),
                                 "row": r, "header": header})
        return rows, sec

    def equivalence_problems(self):
        got = self.equivalence_rows()
        if got is None:
            return [f"{self.EQUIVALENCE} missing"], []
        rows, sec = got
        errs, warns = [], []
        need = [it.get("id") for key in ("features", "flows", "rules") for it in self.in_scope(key)]
        seen = {}
        for r in rows:
            seen.setdefault(r["id"], []).append(r)
        for i in need:
            if i not in seen:
                errs.append(f"no row for in-scope {i}")
        for i, rs in seen.items():
            if len(rs) > 1:
                errs.append(f"{i} has {len(rs)} rows")
            if i not in need:
                warns.append(f"row {i} is not an in-scope F/FL/BR")
            for r in rs:
                if r["status"] not in EQUIV_STATUS:
                    errs.append(f"{i}: status {r['status']!r} is not one of {'/'.join(EQUIV_STATUS)}")
                elif r["status"] == "missing":
                    errs.append(f"{i}: behavior missing in the new app")
                elif r["status"] == "intentionally_different":
                    cites = [m.group(0) for m in ID_IN_TEXT.finditer(" ".join(r["row"])) if m.group(0).split("-")[0] in ("DEC", "CR")]
                    ok = [c for c in cites if c in self.defs and (not c.startswith("CR-")
                          or self.crs.get(c, (None, {}))[1].get("status") in ("approved", "applied"))]
                    if not ok:
                        errs.append(f"{i}: intentionally_different must cite a recorded DEC or an approved CR")
                ev = [m.group(0) for m in ID_IN_TEXT.finditer(" ".join(r["row"])) if m.group(0).startswith("EV-")]
                if not ev:
                    warns.append(f"{i}: no reference evidence (EV-###) cited")
        good = sum(1 for i in need if i in seen and seen[i][0]["status"] in ("equivalent", "intentionally_different"))
        pct = round(100.0 * good / len(need)) if need else 100
        m = re.search(r"Coverage:\s*(\d+(?:\.\d+)?)\s*%", sec)
        if not m:
            errs.append(f"coverage line missing (expected 'Coverage: {pct}%')")
        elif abs(float(m.group(1)) - pct) > 0.5:
            errs.append(f"coverage states {m.group(1)}% but rows give {pct}% ({good}/{len(need)})")
        return errs, warns

    def check_equivalence(self):
        if self.EQUIVALENCE not in self.md:
            return
        errs, warns = self.equivalence_problems()
        for w in warns:
            self.r.warn("EQUIVALENCE", self.EQUIVALENCE, w)
        for e in errs:
            self.req("P6", "EQUIVALENCE", self.EQUIVALENCE, e)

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
        self.check_exploration()
        self.check_design_progress()
        self.check_defects()
        self.check_regression()
        self.check_equivalence()
        self.check_approvals()
        self.check_reviews()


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
    check_skills(fnd, rep)
    check_design_system(rep)


def check_design_system(rep, root=ROOT):
    """Fingerprinted Master Design System files vs the latest approved review record
    (foundation/design-system/review/ds-review-v*.md). A change covered by a pending review is a warning
    (not distributable until a human approves it); an uncovered change is an error."""
    d = os.path.join(root, "foundation", "design-system", "review")
    recs = []
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        m = re.fullmatch(r"ds-review-v(\d+(?:\.\d+)+)\.md", fn)
        if m:
            fm, _ = split_frontmatter(os.path.join(d, fn))
            recs.append((parse_version(m.group(1)), fn, fm or {}))
    recs.sort(key=lambda r: r[0])
    approved = [r for r in recs if r[2].get("status") in APPROVED]
    if not approved:
        return
    _, fn, fm = approved[-1]
    fps = {k: v for k, v in (fm.get("fingerprints") or {}).items()}
    if IN_PRODUCT:
        return   # products receive only approved, unchanged files (factory manifest integrity: doctor)
    changed = [k for k, h in fps.items() if not os.path.isfile(os.path.join(root, k)) or sha256_file(os.path.join(root, k)) != h]
    if not changed:
        return
    pend = [r for r in recs if r[0] > approved[-1][0] and r[2].get("status") == "pending"
            and all(os.path.isfile(os.path.join(root, k)) and sha256_file(os.path.join(root, k)) == h
                    for k, h in (r[2].get("fingerprints") or {}).items())]
    if pend:
        rep.warn("FOUNDATION", f"design-system/review/{pend[-1][1]}", f"pending human approval; {', '.join(changed)} "
                 f"differ from approved {fn}: products cannot receive this factory version until it is approved")
    else:
        rep.error("FOUNDATION", "design-system", f"{', '.join(changed)} changed since approved {fn} without a "
                  "review record (/factory-design-system creates one)")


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


# ── phase workflows (skills) ─────────────────────────────────────────────────
# The phase skills in .claude/skills/ are registered in .claude/skills/phase-skills.yaml (skill -> phase,
# step, outputs it produces, outputs it requires). The commands below make their entry and exit checks
# deterministic: init, preflight, postflight, gatecheck, status. check-foundation validates the registry.
STARTABLE = {"not_started", "in_progress", "rejected", "stale"}
WORKING = {"in_progress", "rejected", "stale"}


def md_cells(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") else s
    return [c.strip() for c in s.split("|")]


def md_tables(body):
    """Yield (header, rows) for every pipe table in a Markdown body."""
    lines, i = body.splitlines(), 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            header, rows, i = md_cells(lines[i]), [], i + 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(md_cells(lines[i]))
                i += 1
            yield header, rows
        else:
            i += 1


def md_section(body, title):
    """Text of a '## title' section up to the next '## ' heading (None if absent)."""
    m = re.search(rf"^## {re.escape(title)}[ \t]*$(.*?)(?=^## |\Z)", body, re.M | re.S)
    return m.group(1).strip() if m else None


def check_columns(rel, body, rules, rep, code, allow_fail=False):
    """Every row of every table that has column `col` must match rules[col] (case-insensitive)."""
    for header, rows in md_tables(body):
        for col, rx in rules.items():
            if col not in header:
                continue
            k = header.index(col)
            for row in rows:
                v = row[k] if k < len(row) else ""
                label = row[0] if row else "?"
                if not re.fullmatch(rx, v, re.I):
                    rep.error(code, rel, f"row '{label}': '{col}' is {v!r}, expected /{rx}/")
                elif col == RESULT_COL and v.lower() == "fail" and not allow_fail:
                    rep.error(code, rel, f"row '{label}': self-review reports fail — fix it or stop and report")


def skill_registry(fnd, required=True):
    if not fnd.skills and not required:
        return {}
    if not fnd.skills:
        sys.exit(f"skill registry missing: {os.path.join(fnd.skills_dir, 'phase-skills.yaml')}")
    return fnd.skills["skills"]


def phase_skill(fnd, name):
    reg = skill_registry(fnd)
    if name not in reg:
        sys.exit(f"unknown skill {name!r}; known: {', '.join(reg)}")
    sk = reg[name]
    if not sk.get("phase"):
        sys.exit(f"{name} is not a phase skill")
    return sk


def present(prod, spec, rep, code="PHASE", strict=True):
    """Check one registry artifact entry {path, key?, columns?}. Returns True when no error was added."""
    before = len(rep.errors)
    rel = spec["path"]
    if not prod.exists(rel):
        rep.error(code, rel, "missing")
        return False
    if rel.endswith("/"):
        files = [f for _, _, fs in os.walk(prod.p(rel)) for f in fs if f not in (".gitkeep", ".DS_Store")]
        if not files and not spec.get("may_be_empty"):
            rep.error(code, rel, "directory has no files")
        return len(rep.errors) == before
    with open(prod.p(rel), encoding="utf-8") as f:
        text = f.read()
    if spec.get("key"):
        try:
            doc = json.loads(text) if rel.endswith(".json") else load_yaml_text(text)
            items = (doc or {}).get(spec["key"]) if isinstance(doc, dict) else None
        except Exception as e:
            items = None
            rep.error(code, rel, f"cannot parse: {e}")
        if not items and not (spec.get("may_be_empty") and isinstance(items, list)):
            rep.error(code, rel, f"'{spec['key']}' is empty")
    if strict:
        for ph in PLACEHOLDERS:
            if ph in text:
                rep.error(code, rel, f"template placeholder {ph!r} still present")
        if rel.endswith(".md"):
            _, body = split_frontmatter(prod.p(rel))
            rules = {RESULT_COL: r"pass|fail|n\.?a\.?"}
            rules.update(spec.get("columns") or {})
            check_columns(rel, body, rules, rep, code)
            if "## Self-review" in body and not md_section(body, "Self-review"):
                rep.error(code, rel, "'## Self-review' section is empty")
    return len(rep.errors) == before


def deps_ok(fnd, states, pid):
    bad = []
    for dep in fnd.phases[pid]["depends_on"]:
        ok = {"approved"} | ({"complete"} if not fnd.phases[dep].get("gate") else set())
        if states.get(dep) not in ok:
            bad.append((dep, states.get(dep)))
    return bad


def cmd_init(fnd, slug, name, dest_root=PRODUCTS):
    """Create products/<slug> from the workspace template (P0 start). Never overwrites."""
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
        sys.exit(f"invalid slug {slug!r}: lowercase kebab-case of the NEW product name")
    if not name.strip() or name.strip() in PLACEHOLDERS:
        sys.exit("product name is required")
    dest = os.path.join(dest_root, slug)
    if os.path.exists(dest):
        sys.exit(f"refusing to overwrite existing {dest}")
    shutil.copytree(TEMPLATE, dest)
    os.remove(os.path.join(dest, "README.md"))
    for dp, _, fs in os.walk(dest):
        for fn in fs:
            if fn.endswith((".md", ".yaml", ".json")) and fn != "_template.md":
                p = os.path.join(dp, fn)
                with open(p, encoding="utf-8") as f:
                    t = fill_placeholders(f.read(), slug).replace("<New Product Name>", name.strip()).replace("<Product name>", name.strip())
                with open(p, "w", encoding="utf-8") as f:
                    f.write(t)
    print(f"created {os.path.relpath(dest)} (P0 in_progress)")
    return 0


def cmd_preflight(fnd, product, skill, rep):
    """Entry check for a phase skill: lifecycle, dependencies, phase isolation, inputs, upstream integrity."""
    sk = phase_skill(fnd, skill)
    pid, step = sk["phase"], sk.get("step", 1)
    if not os.path.isdir(product):
        if pid == fnd.order[0] and step == 1:
            rep.info("PHASE", product, "workspace does not exist yet: create it with `factory.py init <slug> --name …`")
        else:
            rep.error("PHASE", product, "product workspace does not exist")
        return
    full = Report()
    prod = Product(product, fnd, full)
    prod.run()
    if "status.yaml" not in prod.data:
        rep.error("PHASE", "status.yaml", "missing or unreadable")
        return
    st = prod.states
    state = st[pid]
    allowed = STARTABLE if step == 1 else WORKING
    rework = rework_mode(fnd, prod, sk)
    if rework:
        allowed = allowed | {"complete"}
        rep.info("PHASE", "05-implementation/task-status.yaml", f"defect rework during {rework}: tasks "
                 f"{', '.join(task_progress(prod)['rework'])} (lifecycle.md §Defect rework)")
    if state not in allowed:
        why = {"in_review": f"awaiting the human decision on {fnd.gate_of(pid)}; nothing to do until it is recorded",
               "approved": "approved; changes need an approved CR first (the phase then becomes stale)",
               "complete": "complete; lifecycle.md defines no reopening of a complete phase — ask the human",
               "not_started": "not started; run the phase's step-1 skill first"}.get(state, "")
        rep.error("PHASE", "status.yaml", f"{pid} is {state}: {skill} needs {sorted(allowed)}. {why}".strip())
    for dep, dstate in deps_ok(fnd, st, pid):
        rep.error("PHASE", "status.yaml", f"dependency {dep} is {dstate} (needs approved"
                  f"{'' if fnd.phases[dep].get('gate') else ' or complete'})")
    for up in sorted(fnd.upstream(pid)):
        if st[up] in WORKING:
            rep.error("PHASE", "status.yaml", f"upstream {up} is {st[up]}; finish it first")
    for other in fnd.order:
        if rework and other == rework:
            continue
        if other != pid and other not in fnd.upstream(pid) and st[other] in ("in_progress", "rejected"):
            rep.error("PHASE", "status.yaml", f"{other} is {st[other]}: only one phase at a time (workflow.md)")
    for rel in fnd.phases[pid]["inputs"]:
        if not prod.exists(rel):
            rep.error("PHASE", rel, f"mandatory input of {pid} missing")
    for r in sk.get("requires") or []:
        present(prod, r, rep, strict=False)
    if sk.get("after") == "exploration":
        for msg in prod.exploration_problems():
            rep.error("EXPLORATION", Product.EXPLORATION, f"{msg}: discovery continues with /app-discover until the "
                      "frontier is empty or the human accepts the coverage (DEC in coverage_accepted)")
    cur = prod.data["status.yaml"].get("current_phase")
    if cur != pid and not rework:
        rep.info("PHASE", "status.yaml", f"current_phase is {cur}; set it to {pid} when starting")
    own = {a["path"] for a in fnd.phases[pid]["outputs"]}
    for i in full.items:
        if i["level"] == "error":
            (rep.warn if i["file"] in own else rep.error)(i["code"], i["file"], i["message"])


def cmd_postflight(fnd, product, skill, rep):
    """Exit check: the skill's outputs are filled and, for a phase's final skill, the whole phase validates
    as if it were complete (non-gated) or in review (gated)."""
    sk = phase_skill(fnd, skill)
    pid = sk["phase"]
    if not os.path.isdir(product):
        rep.error("PHASE", product, "product workspace does not exist")
        return
    gated = fnd.phases[pid].get("gate")
    assume = {pid: "in_review" if gated else "complete"} if sk.get("final") else None
    full = Report()
    prod = Product(product, fnd, full, assume=assume)
    prod.run()
    actual = prod.actual.get(pid)
    if actual not in WORKING and not (actual == "complete" and rework_mode(fnd, prod, sk, after=True)):
        rep.error("PHASE", "status.yaml", f"{pid} is {actual}; the skill sets it to in_progress when it starts")
    for spec in sk.get("produces") or []:
        present(prod, spec, rep)
    for i in full.items:
        if i["level"] != "info":
            rep.add(i["level"], i["code"], i["file"], i["message"])
    if sk.get("final"):
        rep.info("PHASE", "status.yaml", f"on success set {pid} to {assume[pid]}"
                 + (f" after preparing gates/{gated}.md" if gated else ""))


def cmd_gatecheck(fnd, product, gate, rep):
    """Check a prepared gate record: pending, fresh fingerprints, full checklist, validator output, self-review."""
    if gate not in fnd.workflow["gates"]:
        sys.exit(f"unknown gate {gate}")
    covers = fnd.workflow["gates"][gate]["covers"]
    assume = {p: ("in_review" if fnd.phases[p].get("gate") else "complete") for p in covers}
    full = Report()
    prod = Product(product, fnd, full, assume=assume)
    prod.run()
    rel = f"gates/{gate}.md"
    if gate not in prod.gates:
        rep.error("GATE", rel, "gate record missing")
        return
    _, fm = prod.gates[gate]
    if fm.get("status") != "pending":
        rep.error("GATE", rel, f"status is {fm.get('status')!r}; a prepared gate is 'pending' (only a human decides)")
    for k in ("approver", "decided_at", "conditions"):
        if fm.get(k):
            rep.error("GATE", rel, f"{k} must be empty while pending")
    if not fm.get("commit"):
        rep.error("GATE", rel, "commit under review is not set")
    fps = fm.get("fingerprints") or {}
    scope = prod.gate_scope(gate)
    for path in scope:
        if path not in fps:
            rep.error("GATE", rel, f"no fingerprint for {path}")
        elif not prod.exists(path):
            rep.error("GATE", rel, f"{path} does not exist")
        elif sha256_path(prod.p(path)) != (fps[path] or {}).get("sha256"):
            rep.error("GATE", rel, f"fingerprint of {path} is outdated (re-run factory.py fingerprint)")
    for path in fps:
        if path not in scope:
            rep.error("GATE", rel, f"fingerprint for {path}, which {gate} does not cover")
    _, body = split_frontmatter(prod.p(rel))
    rows = {r[0]: (h, r) for h, rs in md_tables(body) for r in rs if r}
    errors_by_code = {i["code"] for i in full.errors} | ({"REVIEW"} if prod.review_problems(set(covers)) else set())
    for item in fnd.gates["common"] + fnd.gates["gates"][gate]:
        if item["id"] not in rows:
            rep.error("GATE", rel, f"checklist item {item['id']} missing")
            continue
        h, r = rows[item["id"]]
        k = h.index(RESULT_COL) if RESULT_COL in h else -1
        v = (r[k] if 0 <= k < len(r) else "").lower()
        if v not in ("pass", "fail", "n.a.", "n.a", "na"):
            rep.error("GATE", rel, f"{item['id']}: result {v!r} is not pass/fail/n.a.")
        elif item["type"] == "auto" and v == "pass" and item["code"] in errors_by_code:
            rep.error("GATE", rel, f"{item['id']} claims pass but factory.py check reports {item['code']} errors")
    for sec in ("Validator output", "Self-review"):
        if not md_section(body, sec):
            rep.error("GATE", rel, f"'## {sec}' section missing or empty")
    for _, msg in prod.review_problems(set(covers)):
        rep.error("REVIEW", rel, msg)
    for i in full.errors:
        rep.warn(i["code"], i["file"], f"(check with covered phases in review) {i['message']}")


def next_action(fnd, prod, rep=None):
    """Decide the next step from persisted state only. Returns
    {action, skill, phase, gate, reason, blockers}; action is one of run_skill | prepare_gate | invalidate |
    human_decision | blocked | done. Never proposes approving anything."""
    reg = skill_registry(fnd)
    by_phase = {}
    for name, sk in reg.items():
        if sk.get("phase"):
            by_phase.setdefault(sk["phase"], []).append((sk.get("step", 1), name, sk))
    for v in by_phase.values():
        v.sort(key=lambda x: x[0])
    out = lambda action, reason, **kw: dict({"action": action, "skill": None, "phase": None, "gate": None,
                                              "task": None, "cr": None, "checkpoint": None, "reason": reason,
                                              "blockers": []}, **kw)
    pending = sorted(g for g, (_, fm) in prod.gates.items() if fm.get("status") == "pending")
    pend_cr = sorted(c for c, (_, fm) in prod.crs.items() if fm.get("status") == "pending")
    if pending or pend_cr:
        items = pending + pend_cr
        return out("human_decision", f"awaiting the human decision on {', '.join(items)}",
                   gate=(pending or [None])[0], blockers=[f"/app-approve {i} <approved|approved_with_conditions|rejected> <your name>" for i in items])
    to_apply = sorted(c for c, (_, fm) in prod.crs.items() if fm.get("status") == "approved")
    if to_apply:
        return out("apply_cr", f"{to_apply[0]} is approved and not yet applied: apply it "
                   "(.claude/skills/_shared/change-procedure.md §Apply)", cr=to_apply[0])
    errs = rep.errors if rep else []
    if any(i["code"] == "LIFECYCLE" and "must be stale" in i["message"] for i in errs):
        return out("invalidate", "an approved input changed under an approved CR; mark affected phases stale "
                   "(/app-review invalidate)", blockers=[i["message"] for i in errs if i["code"] == "LIFECYCLE"])
    hard = [i for i in errs if i["code"] in ("APPROVAL", "VERSION")]
    if hard:
        return out("blocked", "approved artifacts changed without an approved CR",
                   blockers=[f"[{i['code']}] {i['file']}: {i['message']}" for i in hard])
    st = prod.states
    for pid in fnd.order:
        if st[pid] not in WORKING:
            continue
        skills = by_phase.get(pid, [])
        for _, name, sk in skills:
            r = resume_action(fnd, prod, pid, name, sk, out, reg)
            if r:
                return r
            if sk.get("per_task"):
                tp = task_progress(prod)
                if tp["total"] and tp["done"] < tp["total"]:
                    if tp["next"]:
                        return out("run_skill", f"{pid} is {st[pid]}: {tp['done']}/{tp['total']} tasks done; next task "
                                   f"{tp['next']} with /{name}", skill=name, phase=pid, task=tp["next"])
                    return out("blocked", f"{pid}: {tp['done']}/{tp['total']} tasks done; no task is ready",
                               phase=pid, blockers=tp["blocked"])
            if not all(present(prod, s, Report()) for s in sk.get("produces") or []):
                verb = "rework" if st[pid] in ("rejected", "stale") else "continue"
                return out("run_skill", f"{pid} is {st[pid]}; {verb} with /{name} (outputs not complete)", skill=name, phase=pid)
            probs = dict(prod.review_problems({pid}))
            if name in probs:
                return out("run_skill", f"{pid}: resume /{name} — {probs[name]}", skill=name, phase=pid)
        last = skills[-1][1]
        gate = fnd.phases[pid].get("gate")
        if gate:
            return out("run_skill", f"{pid} outputs and reviews present; finish /{last} (postflight, then prepare {gate})",
                       skill=last, phase=pid, gate=gate)
        return out("run_skill", f"{pid} outputs and reviews present; finish /{last} (postflight, set complete)",
                   skill=last, phase=pid)
    for pid in fnd.order:
        if st[pid] == "not_started" and not deps_ok(fnd, st, pid):
            first, sk = by_phase[pid][0][1], by_phase[pid][0][2]
            task = task_progress(prod)["next"] if sk.get("per_task") else None
            return out("run_skill", f"start {pid} ({fnd.phases[pid]['name']}) with /{first}"
                       + (f", task {task}" if task else ""), skill=first, phase=pid, task=task)
    if all(st[p] == "approved" for p in fnd.order):
        return out("done", "all phases approved")
    blockers = [f"{p} is {st[p]}" for p in fnd.order if st[p] not in ("approved", "not_started")]
    return out("blocked", "no phase can start or continue", blockers=blockers)


def resume_action(fnd, prod, pid, name, sk, out, reg):
    """Checkpointed work inside a phase (registry `resume`): the next batch, a checkpoint decision or a
    defect-loop step. None when the checkpoint is closed (the normal produces/review/finish logic follows)."""
    kind = sk.get("resume")
    if kind == "exploration":
        probs = prod.exploration_problems()
        if probs:
            x = prod.exploration_open() or {}
            doc = prod.data.get(Product.EXPLORATION) or {}
            lp = (doc.get("last_position") or {}).get("screen") if isinstance(doc, dict) else None
            return out("run_skill", f"{pid}: next discovery batch — {'; '.join(probs)}"
                       + (f"; resume at {lp}" if lp else ""), skill=name, phase=pid)
    elif kind == "design":
        cps = prod.checkpoints()
        for c in cps:
            if c.get("status") == "awaiting_review":
                return out("human_decision", f"design checkpoint {c.get('id')} awaiting the human decision on {c.get('id')}",
                           phase=pid, checkpoint=c.get("id"),
                           blockers=[f"/app-approve {c.get('id')} <accepted|changes_requested> <your name>"])
        for st, verb in (("changes_requested", "rework"), ("in_progress", "continue"), ("planned", "design")):
            c = next((c for c in cps if c.get("status") == st), None)
            if c:
                what = "visual direction" if c.get("kind") == "visual_direction" else ", ".join(c.get("flows") or [])
                return out("run_skill", f"{pid}: {verb} {c.get('id')} ({what})", skill=name, phase=pid, checkpoint=c.get("id"))
        if not any(c.get("id") == "DC1" for c in cps):
            return out("run_skill", f"{pid}: start DC1 visual direction (brand brief, theme, 2-3 key screens)",
                       skill=name, phase=pid, checkpoint="DC1")
        covered = {f for c in cps for f in c.get("flows") or []}
        todo = [f.get("id") for f in prod.in_scope("flows") if f.get("id") not in covered]
        if todo:
            n = max(int(c.get("id", "DC0")[2:] or 0) for c in cps) + 1
            return out("run_skill", f"{pid}: next flow checkpoint DC{n} for {todo[0]} ({len(todo)} flow(s) left)",
                       skill=name, phase=pid, checkpoint=f"DC{n}")
    elif kind == "verification":
        defects = prod.defects()
        tp = task_progress(prod)
        impl = next((n for n, s in reg.items() if s.get("per_task") and s.get("phase") in fnd.phases[pid]["depends_on"]), None)
        for d in defects:
            if d.get("status") == "blocked":
                return out("blocked", f"{pid}: {d.get('id')} is blocked after {d.get('fix_iterations') or 0} fix "
                           "iteration(s) — the human decides (DEC, or /app-change)", phase=pid,
                           blockers=[f"{d.get('id')}: {d.get('blocker')}"])
        for d in defects:
            if d.get("status") == "open" and not d.get("rca"):
                return out("run_skill", f"{pid}: root-cause analysis for {d.get('id')} ({d.get('title')})", skill=name, phase=pid)
        if tp["rework"] and impl:
            t = tp["next"] or tp["rework"][0]   # a task already in progress first, then the first rework task
            bugs = [d.get("id") for d in defects if t in (d.get("task") or []) and d.get("status") in ("open", "fixing")]
            it = max([(d.get("fix_iterations") or 0) for d in defects if d.get("id") in bugs] or [0]) + 1
            return out("run_skill", f"{pid}: rework {t} for {', '.join(bugs) or 'a defect'} (fix iteration {it}/{FIX_CAP}) "
                       f"with /{impl}", skill=impl, phase=fnd.phases[pid]["depends_on"][0], task=t)
        for d in defects:
            if d.get("status") in ("open", "fixing") and (d.get("rca") or {}).get("class") == "implementation":
                return out("run_skill", f"{pid}: {d.get('id')} has an implementation RCA; set its tasks to rework",
                           skill=name, phase=pid)
            if d.get("status") == "fixed":
                return out("run_skill", f"{pid}: retest {d.get('id')} (targeted run of {', '.join(d.get('tc') or [])})",
                           skill=name, phase=pid)
        if all(present(prod, x, Report()) for x in sk.get("produces") or []):
            eq, _ = prod.equivalence_problems()
            if eq:
                return out("run_skill", f"{pid}: complete the equivalence report — {eq[0]}"
                           + (f" (+{len(eq) - 1} more)" if len(eq) > 1 else ""), skill=name, phase=pid)
            rg = prod.regression_problems()
            if rg:
                return out("run_skill", f"{pid}: full regression run before G4 — {rg[0]}", skill=name, phase=pid)
    return None


def task_progress(prod):
    """Backlog tasks vs task-status: counts, the next ready task (in_progress first, then the first todo
    whose depends_on are all done, in backlog order) and why remaining tasks are not ready."""
    backlog = prod.items("04-architecture/backlog.yaml", "tasks")
    status = {t.get("id"): t.get("status") for t in prod.items("05-implementation/task-status.yaml", "tasks")}
    st = {t.get("id"): status.get(t.get("id"), "todo") for t in backlog}
    done = {i for i, s in st.items() if s == "done"}
    rework = [t.get("id") for t in backlog if st[t.get("id")] == "rework"]
    nxt = next((t.get("id") for t in backlog if st[t.get("id")] == "in_progress"), None) or (rework[0] if rework else None)
    blocked = []
    for t in backlog:
        i = t.get("id")
        if st[i] == "blocked":
            blocked.append(f"{i} is blocked (see task-status notes)")
        elif st[i] == "todo":
            missing = [d for d in t.get("depends_on") or [] if d not in done]
            if not missing and nxt is None:
                nxt = i
            elif missing:
                blocked.append(f"{i} waits for {', '.join(missing)}")
    return {"total": len(backlog), "done": len(done), "next": nxt, "blocked": blocked, "rework": rework}


def rework_mode(fnd, prod, sk, after=False):
    """Defect rework (lifecycle.md): a per-task skill of a `complete` non-gated phase may run again while the
    phase that verifies it is working and tasks are in `rework`. Returns that verifying phase, else None."""
    pid = sk.get("phase")
    if not sk.get("per_task") or prod.states.get(pid) != "complete" or fnd.phases[pid].get("gate"):
        return None
    for d in sorted(fnd.downstream(pid), key=fnd.order.index):
        if pid in fnd.phases[d]["depends_on"] and prod.states.get(d) in WORKING:
            if after or task_progress(prod)["rework"]:
                return d
    return None


def next_task(fnd, product):
    prod = Product(product, fnd, Report())
    prod.run()
    return task_progress(prod)


def next_step(fnd, prod, rep=None):
    """One-line form of next_action (status output, tests)."""
    n = next_action(fnd, prod, rep)
    if n["action"] == "human_decision":
        return f"human decision on {n['reason'].rsplit(' on ', 1)[1]} (record it with /app-approve)"
    if n["action"] == "run_skill":
        return f"/{n['skill']}{' ' + n['task'] if n.get('task') else ''} ({n['reason']})"
    return f"{n['action']}: {n['reason']}"


def cmd_status(fnd, product, as_json=False):
    rep = Report()
    prod = Product(product, fnd, rep)
    prod.run()
    st = prod.data.get("status.yaml") or {}
    qs = [q for q in prod.items("questions.yaml", "questions") if q.get("status") == "open"]
    crs = {c: fm.get("status") for c, (_, fm) in prod.crs.items() if fm.get("status") not in ("applied", "rejected")}
    out = {"product": prod.slug, "current_phase": st.get("current_phase"),
           "phases": {p: {"state": prod.states[p], "gate": fnd.gate_of(p),
                          "gate_status": prod.gates.get(fnd.gate_of(p), (None, {}))[1].get("status"),
                          "approver": prod.gates.get(fnd.gate_of(p), (None, {}))[1].get("approver"),
                          "decided_at": prod.gates.get(fnd.gate_of(p), (None, {}))[1].get("decided_at")} for p in fnd.order},
           "reviews": {s: {"latest": v[-1][1], "verdict": v[-1][2].get("verdict")} for s, v in sorted(prod.reviews.items())},
           "factory": factory_info(prod.path),
           "re_review_recommended": re_review_info(prod.path),
           "approved_under": {p: prod.approved_under(p) for p in fnd.order if prod.approved_under(p) is not None},
           "open_questions": [q.get("id") for q in qs], "open_change_requests": crs,
           "next_actions": st.get("next_actions") or [],
           "check": {"errors": len(rep.errors), "warnings": sum(1 for i in rep.items if i["level"] == "warning")},
           "tasks": task_progress(prod),
           "next": next_step(fnd, prod, rep), "next_detail": next_action(fnd, prod, rep)}
    if as_json:
        print(json.dumps(out, indent=2))
        return 0
    fi = out["factory"]
    print(f"{out['product']} — current phase {out['current_phase']}"
          + (f" — factory {fi.get('version')} ({fi.get('commit')})" if fi else ""))
    for p, v in out["phases"].items():
        dec = f" by {v['approver']} {v['decided_at']}" if v.get("approver") else ""
        print(f"  {p} {fnd.phases[p]['name']:<32} {v['state']:<12} {v['gate'] or ''} {v['gate_status'] or ''}{dec}")
    for s, v in out["reviews"].items():
        print(f"review: {s} {v['verdict']} ({v['latest']})")
    for r in out["re_review_recommended"]:
        print(f"re-review recommended: {r.get('phase')} ({r.get('gate')}, approved under factory "
              f"{r.get('approved_under') or '< 0.3.0'}) — factory {r.get('factory_version')}: {r.get('reason')}")
    print(f"open questions: {', '.join(out['open_questions']) or '—'}")
    print(f"open change requests: {', '.join(f'{k} ({v})' for k, v in crs.items()) or '—'}")
    tp = out["tasks"]
    if tp["total"]:
        print(f"P5 tasks: {tp['done']}/{tp['total']} done" + (f", next {tp['next']}" if tp["next"] else ""))
    print(f"factory.py check: {out['check']['errors']} error(s), {out['check']['warnings']} warning(s)")
    for a in out["next_actions"]:
        print(f"next action: {a}")
    print(f"next: {out['next']}")
    for b in out["next_detail"]["blockers"]:
        print(f"  blocker: {b}")
    return 0


def re_review_info(path):
    """`re_review_recommended` entries written by /factory-update into the product lock (never invalidations)."""
    try:
        return list((load_yaml(os.path.join(path, ".factory", "manifest.yaml")) or {}).get("re_review_recommended") or [])
    except Exception:
        return []


def factory_info(path):
    m = os.path.join(path, ".factory", "manifest.yaml")
    try:
        doc = load_yaml(m) or {}
        return {k: (doc.get("factory") or {}).get(k) for k in ("name", "version", "commit")}
    except Exception:
        return {}


def cmd_next(fnd, product, as_json=False):
    rep = Report()
    prod = Product(product, fnd, rep)
    prod.run()
    n = next_action(fnd, prod, rep)
    if as_json:
        print(json.dumps(n, indent=2))
    else:
        print(f"{n['action']}: {n['reason']}" + (f" [skill {n['skill']}]" if n["skill"] else ""))
        for b in n["blockers"]:
            print(f"  blocker: {b}")
    return 0


def _write_frontmatter(path, fm, body):
    with open(path, "w", encoding="utf-8") as f:
        f.write("---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True, width=1000) + "---" + body)


def registered_approver(product):
    """product.approver from .factory/product.yaml (registered once at /factory-new), or None."""
    try:
        a = ((load_yaml(os.path.join(product, ".factory", "product.yaml")) or {}).get("product") or {}).get("approver")
    except Exception:
        return None
    a = str(a).strip() if a else ""
    return a if a and a not in PLACEHOLDERS and a.lower() not in NOT_APPROVERS and not a.startswith("<") else None


def pending_items(fnd, product):
    """Everything waiting for a human decision: pending gates (with their gatecheck result), pending CRs and
    design checkpoints awaiting review. Used by /app-approve without arguments."""
    rep = Report()
    prod = Product(product, fnd, rep)
    prod.run()
    out = []
    for g, (rel, fm) in sorted(prod.gates.items()):
        if fm.get("status") == "pending":
            gc = Report()
            cmd_gatecheck(fnd, product, g, gc)
            out.append({"kind": "gate", "id": g, "file": rel, "covers": fnd.workflow["gates"][g]["covers"],
                        "commit": fm.get("commit"), "decisions": ["approved", "approved_with_conditions", "rejected"],
                        "gatecheck": "OK" if not gc.errors else f"FAIL ({len(gc.errors)} error(s))",
                        "gatecheck_errors": [f"[{i['code']}] {i['file']}: {i['message']}" for i in gc.errors]})
    for c, (rel, fm) in sorted(prod.crs.items()):
        if fm.get("status") == "pending":
            out.append({"kind": "cr", "id": c, "file": rel, "title": fm.get("title"),
                        "affects": fm.get("affects_artifacts") or [], "decisions": ["approved", "rejected"]})
    for cp in prod.checkpoints():
        if cp.get("status") == "awaiting_review":
            out.append({"kind": "checkpoint", "id": cp.get("id"), "file": Product.DESIGN_PROGRESS,
                        "title": "visual direction" if cp.get("kind") == "visual_direction" else ", ".join(cp.get("flows") or []),
                        "screenshots": cp.get("screenshots") or [], "decisions": ["accepted", "changes_requested"]})
    return out


def cmd_pending(fnd, product, as_json=False):
    items = pending_items(fnd, product)
    appr = registered_approver(product)
    if as_json:
        print(json.dumps({"pending": items, "registered_approver": appr}, indent=2))
        return 0
    if not items:
        print("nothing is waiting for a human decision")
    for i in items:
        extra = (f" covers {', '.join(i['covers'])} @ {i['commit']} — gatecheck {i['gatecheck']}" if i["kind"] == "gate"
                 else f" — {i.get('title')}")
        print(f"{i['kind']} {i['id']} ({i['file']}){extra}; decisions: {' | '.join(i['decisions'])}")
        for e in i.get("gatecheck_errors") or []:
            print(f"  {e}")
    print(f"registered approver: {appr or '— (the human states their name)'}")
    return 0


def cmd_approve(fnd, product, gate, cr, decision, approver, statement, conditions, date, checkpoint=None):
    """Record a human decision. Re-validates the gate; refuses anything ambiguous. Exit 1 on refusal.
    Without --gate/--cr/--checkpoint the single pending item is decided (refused when there are 0 or several).
    Without --approver the name registered in .factory/product.yaml is used; --statement (the human's own
    words in chat) is always required — never inferred from the git identity."""
    approver = (approver or "").strip() or (registered_approver(product) or "")
    statement = (statement or "").strip()
    date = date or _dt.date.today().isoformat()
    def refuse(msg):
        print(f"REFUSED: {msg}")
        return 1
    if not (gate or cr or checkpoint):
        items = pending_items(fnd, product)
        if len(items) != 1:
            return refuse(f"{len(items)} item(s) pending ({', '.join(i['id'] for i in items) or 'none'}); name the gate, CR or checkpoint")
        kind, ident = items[0]["kind"], items[0]["id"]
        gate, cr, checkpoint = (ident if kind == "gate" else None), (ident if kind == "cr" else None), (ident if kind == "checkpoint" else None)
    if not approver or approver.lower() in NOT_APPROVERS or approver in PLACEHOLDERS:
        return refuse("an approver name stated by the human is required (never the agent)")
    if not statement:
        return refuse("--statement must quote the human's decision verbatim")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        return refuse(f"bad date {date!r}")
    if checkpoint:
        return _approve_checkpoint(product, checkpoint, decision, approver, statement, date, refuse)
    if cr:
        rel = f"changes/{cr}.md"
        if decision not in ("approved", "rejected"):
            return refuse("a CR decision is approved or rejected")
        if not os.path.isfile(os.path.join(product, rel)):
            return refuse(f"{rel} does not exist")
        fm, body = split_frontmatter(os.path.join(product, rel))
        if (fm or {}).get("status") != "pending":
            return refuse(f"{cr} is {(fm or {}).get('status')!r}; only a pending CR can be decided")
        fm.update(status=decision, approver=approver, decided_at=date)
        _write_frontmatter(os.path.join(product, rel), fm,
                           body.rstrip("\n") + f"\n\n## Decision (human)\n> {statement}\n\n— {approver}, {date}\n")
        print(f"recorded {cr}: {decision} by {approver} on {date}")
        return 0
    if decision not in ("approved", "approved_with_conditions", "rejected"):
        return refuse("decision must be approved, approved_with_conditions or rejected")
    if decision == "approved_with_conditions" and not conditions:
        return refuse("approved_with_conditions needs --conditions")
    if decision != "approved_with_conditions" and conditions:
        return refuse("--conditions only with approved_with_conditions")
    rep = Report()
    cmd_gatecheck(fnd, product, gate, rep)
    if rep.errors:
        rep.print()
        return refuse(f"{gate} does not pass gatecheck; re-prepare it (/app-review prepare {gate}) before deciding")
    rel = os.path.join(product, "gates", f"{gate}.md")
    fm, body = split_frontmatter(rel)
    fv, fc = current_factory(product)
    fm.update(status=decision, approver=approver, decided_at=date, conditions="; ".join(conditions) or None,
              factory_version=fv, factory_commit=fc)
    sec = "## Decision (human)"
    quote = f"\n> {statement}\n\n— {approver}, {date} ({decision})\n"
    body = body.replace(sec, sec + quote, 1) if sec in body else body.rstrip("\n") + f"\n\n{sec}\n{quote}"
    _write_frontmatter(rel, fm, body)
    sp = os.path.join(product, "status.yaml")
    st = load_data(sp)
    covers = fnd.workflow["gates"][gate]["covers"]
    for pid in covers:
        if decision == "rejected":
            if fnd.phases[pid].get("gate") == gate:
                st["phases"][pid] = {"state": "rejected"}
        else:
            st["phases"][pid] = {"state": "approved"}
    st["next_actions"] = [a for a in (st.get("next_actions") or []) if gate not in str(a)]
    st.setdefault("meta", {})["updated"] = date
    with open(sp, "w", encoding="utf-8") as f:
        yaml.safe_dump(st, f, sort_keys=False, allow_unicode=True)
    print(f"recorded {gate}: {decision} by {approver} on {date}; phases {', '.join(covers)} updated")
    return 0


def _approve_checkpoint(product, cid, decision, approver, statement, date, refuse):
    """Design checkpoint decision (lifecycle.md §Checkpoints): accepted | changes_requested. Not a gate."""
    if decision not in ("accepted", "changes_requested"):
        return refuse("a design checkpoint decision is accepted or changes_requested")
    p = os.path.join(product, Product.DESIGN_PROGRESS)
    if not os.path.isfile(p):
        return refuse(f"{Product.DESIGN_PROGRESS} does not exist")
    doc = load_data(p) or {}
    cp = next((c for c in doc.get("checkpoints") or [] if isinstance(c, dict) and c.get("id") == cid), None)
    if cp is None:
        return refuse(f"no checkpoint {cid}")
    if cp.get("status") != "awaiting_review":
        return refuse(f"{cid} is {cp.get('status')!r}; only a checkpoint awaiting_review can be decided")
    if cp.get("decision"):
        cp.setdefault("history", []).append(cp["decision"])
    cp["decision"] = {"decision": decision, "by": approver, "date": date, "statement": statement}
    cp["status"] = decision
    doc.setdefault("meta", {})["updated"] = date
    with open(p, "w", encoding="utf-8") as f:
        yaml.safe_dump(doc, f, sort_keys=False, allow_unicode=True)
    print(f"recorded {cid}: {decision} by {approver} on {date}")
    return 0


def _next_cr_id(product):
    nums = [int(m.group(1)) for f in os.listdir(os.path.join(product, "changes"))
            if (m := re.fullmatch(r"CR-(\d{3,})\.md", f))]
    return f"CR-{(max(nums) + 1 if nums else 1):03d}"


def cmd_cr_impact(fnd, product, ids, artifacts):
    rep = Report()
    prod = Product(product, fnd, rep)
    prod.run()
    unknown = [i for i in ids if i not in prod.defs]
    imp = prod.impact(ids, artifacts)
    imp["unknown_ids"] = unknown
    return imp


def cmd_cr_new(fnd, product, title, change, reason, ids, artifacts, raised_by="claude-code"):
    """Create changes/CR-###.md (status pending) with a traced impact. Never decides it."""
    title, change, reason = (title or "").strip(), (change or "").strip(), (reason or "").strip()
    if not (title and change and reason):
        print("REFUSED: --title, --change and --reason are required")
        return 1
    imp = cmd_cr_impact(fnd, product, ids, artifacts)
    if imp["unknown_ids"]:
        print(f"REFUSED: unknown IDs {', '.join(imp['unknown_ids'])}")
        return 1
    if not imp["approved_artifacts"]:
        print("REFUSED: nothing approved is affected — change the artifacts in their phase without a CR")
        return 1
    cid = _next_cr_id(product)
    tpl = os.path.join(product, "changes", "_template.md")
    _, body_tpl = split_frontmatter(tpl) if os.path.isfile(tpl) else (None, "")
    j = lambda xs: ", ".join(xs) or "—"
    fm = {"id": cid, "title": title, "status": "pending", "raised_by": raised_by,
          "raised_at": _dt.date.today().isoformat(), "affects_ids": imp["ids"],
          "affects_artifacts": imp["approved_artifacts"], "approver": None, "decided_at": None}
    body = (f"\n# {cid} — {title}\n\n## Change\n{change}\n\n## Reason (evidence, defect, decision)\n{reason}\n\n"
            f"## Impact\nGenerated by `factory.py cr-new` from trace links (seeds: {j(list(ids) + list(artifacts))}).\n\n"
            f"| Aspect | Value |\n|---|---|\n| Affected IDs | {j(imp['ids'])} |\n"
            f"| Approved artifacts to change | {j(imp['approved_artifacts'])} |\n"
            f"| Other artifacts referencing them | {j([a for a in imp['artifacts'] if a not in imp['approved_artifacts']])} |\n"
            f"| Gates that become stale | {j(imp['stale_gates'])} |\n| Phases to re-review | {j(imp['stale_phases'])} |\n"
            f"| Test cases affected | {j(imp['test_cases'])} |\n| Tasks affected | {j(imp['tasks'])} |\n\n"
            "Approving this CR permits changing exactly the approved artifacts above; each changed artifact bumps "
            "`version`. Decision: `/app-approve " + cid + " approved|rejected <name>`.\n")
    _write_frontmatter(os.path.join(product, "changes", f"{cid}.md"), fm, body)
    print(json.dumps({"created": f"changes/{cid}.md", **imp}, indent=2))
    return 0


def cmd_cr_applied(fnd, product, cr):
    """Mark an approved CR applied after its artifacts were edited: checks versions, no unauthorized
    change, then sets the CR `applied` and the affected phases `stale` (re-preparation follows)."""
    rel = os.path.join(product, "changes", f"{cr}.md")
    if not os.path.isfile(rel):
        print(f"REFUSED: changes/{cr}.md does not exist")
        return 1
    fm, body = split_frontmatter(rel)
    if (fm or {}).get("status") != "approved":
        print(f"REFUSED: {cr} is {(fm or {}).get('status')!r}; only an approved CR can be applied")
        return 1
    rep = Report()
    prod = Product(product, fnd, rep)
    prod.run()
    bad = [i for i in rep.errors if i["code"] in ("APPROVAL", "VERSION", "SCHEMA", "IDS")]
    if bad:
        rep.print()
        print("REFUSED: fix the errors above (bump versions; change only the CR's artifacts)")
        return 1
    changed = sorted({i["message"].split(" changed via")[0] for i in rep.items
                      if i["code"] == "STALE" and f"via " in i["message"] and cr in i["message"]})
    if not changed:
        print(f"REFUSED: none of {cr}'s artifacts differs from its approved fingerprint; edit them first")
        return 1
    fm["status"] = "applied"
    lines = "\n".join(f"- `{c}` → version {artifact_version(prod.p(c))}" for c in changed)
    _write_frontmatter(rel, fm, body.rstrip("\n") + f"\n\n## Application\nApplied {_dt.date.today().isoformat()}:\n{lines}\n")
    sp = os.path.join(product, "status.yaml")
    st = load_data(sp)
    stale = sorted(p for p in prod.stale_phases if st["phases"][p]["state"] not in ("not_started", "in_progress"))
    for p in stale:
        st["phases"][p] = {"state": "stale"}
    st["next_actions"] = (st.get("next_actions") or []) + [f"Re-prepare after {cr}: {', '.join(stale)} (/app-next)"]
    st.setdefault("meta", {})["updated"] = _dt.date.today().isoformat()
    with open(sp, "w", encoding="utf-8") as f:
        yaml.safe_dump(st, f, sort_keys=False, allow_unicode=True)
    print(f"{cr} applied: {', '.join(changed)}; stale: {', '.join(stale) or '—'}")
    return 0


def cmd_doctor(fnd, product):
    """Product repository health. Never modifies anything."""
    rep = Report()
    for rel in (".factory/product.yaml", ".factory/manifest.yaml", "CLAUDE.md", ".claude/skills/phase-skills.yaml",
                "status.yaml"):
        if not os.path.exists(os.path.join(product, rel)):
            rep.error("DOCTOR", rel, "missing")
    mp = os.path.join(product, ".factory", "manifest.yaml")
    if os.path.exists(mp):
        man = load_yaml(mp) or {}
        for rel, meta in sorted((man.get("files") or {}).items()):
            fp = os.path.join(product, rel)
            if not os.path.exists(fp):
                rep.error("DOCTOR", rel, "factory-managed file missing (restore with /factory-update)")
            elif sha256_file(fp) != meta.get("sha256"):
                rep.warn("DOCTOR", rel, "factory-managed file modified locally (report via /factory-feedback; "
                                        "/factory-update will flag it as a conflict)")
        rep.info("DOCTOR", ".factory/manifest.yaml",
                 f"factory {(man.get('factory') or {}).get('version')} at {(man.get('factory') or {}).get('commit')}")
    if fnd.skills is None:
        rep.error("DOCTOR", ".claude/skills/phase-skills.yaml", "skill registry not found")
    else:
        sub = Report()
        check_skills(fnd, sub)
        for i in sub.items:
            rep.add(i["level"], "DOCTOR", i["file"], i["message"])
    return rep



SKILL_FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)


def check_skills(fnd, rep):
    """Registry ↔ workflow.yaml consistency and SKILL.md structure."""
    if fnd.skills is None:
        rep.info("FOUNDATION", "skills", "no phase-skills.yaml registry")
        return
    reg, where = fnd.skills["skills"], "phase-skills.yaml"
    sections = fnd.skills.get("required_sections") or []
    phase_sections = fnd.skills.get("phase_sections") or []
    agents_dir = os.path.join(os.path.dirname(os.path.abspath(fnd.skills_dir)), "agents")
    by_phase = {}
    for name, sk in reg.items():
        pid = sk.get("phase")
        if pid is None:
            continue
        if pid not in fnd.phases:
            rep.error("FOUNDATION", where, f"{name}: unknown phase {pid}")
            continue
        by_phase.setdefault(pid, []).append((name, sk))
        for k in ("resume", "after"):
            if sk.get(k) and sk[k] not in RESUME_KINDS:
                rep.error("FOUNDATION", where, f"{name}: {k} {sk[k]!r} is not one of {sorted(RESUME_KINDS)}")
        outs = {a["path"] for a in fnd.phases[pid]["outputs"]}
        for s in sk.get("produces") or []:
            if s["path"] not in outs:
                rep.error("FOUNDATION", where, f"{name} produces {s['path']}, not an output of {pid}")
        avail = outs | {a["path"] for u in fnd.upstream(pid) for a in fnd.phases[u]["outputs"]}
        for s in sk.get("requires") or []:
            if s["path"] not in avail:
                rep.error("FOUNDATION", where, f"{name} requires {s['path']}, not produced by {pid} or upstream")
    for pid in fnd.order:
        sks = by_phase.get(pid, [])
        if not sks:
            rep.error("FOUNDATION", where, f"no skill for {pid}")
            continue
        finals = [n for n, s in sks if s.get("final")]
        if len(finals) != 1:
            rep.error("FOUNDATION", where, f"{pid} needs exactly one final skill, has {finals}")
        steps = sorted(s.get("step", 1) for _, s in sks)
        if steps != list(range(1, len(sks) + 1)):
            rep.error("FOUNDATION", where, f"{pid} steps {steps} are not 1..{len(sks)}")
        last = max(sks, key=lambda x: x[1].get("step", 1))[0]
        if finals and finals[0] != last:
            rep.error("FOUNDATION", where, f"{pid}: final skill {finals[0]} is not the last step ({last})")
        produced = {s["path"] for _, sk in sks for s in sk.get("produces") or []}
        for a in fnd.phases[pid]["outputs"]:
            if a["path"] not in produced:
                rep.error("FOUNDATION", where, f"{pid} output {a['path']} is produced by none of its skills")
    dirs = {d for d in os.listdir(fnd.skills_dir) if os.path.isfile(os.path.join(fnd.skills_dir, d, "SKILL.md"))}
    for d in sorted(dirs - set(reg)):
        rep.warn("FOUNDATION", f"skills/{d}", "SKILL.md not in phase-skills.yaml")
    for name in reg:
        p = os.path.join(fnd.skills_dir, name, "SKILL.md")
        if not os.path.isfile(p):
            rep.error("FOUNDATION", f"skills/{name}", "SKILL.md missing")
            continue
        with open(p, encoding="utf-8") as f:
            text = f.read()
        m = SKILL_FM_RE.match(text)
        fm = load_yaml_text(m.group(1)) if m else None
        if not isinstance(fm, dict):
            rep.error("FOUNDATION", f"skills/{name}", "SKILL.md frontmatter missing")
            continue
        if fm.get("name") != name:
            rep.error("FOUNDATION", f"skills/{name}", f"frontmatter name {fm.get('name')!r} != {name}")
        if fm.get("disable-model-invocation") is not True:
            rep.error("FOUNDATION", f"skills/{name}", "disable-model-invocation must be true (manually invoked)")
        if not fm.get("description"):
            rep.error("FOUNDATION", f"skills/{name}", "description missing")
        for sec in sections:
            if not re.search(rf"^## {re.escape(sec)}\s*$", text, re.M):
                rep.error("FOUNDATION", f"skills/{name}", f"section '## {sec}' missing")
        if reg[name].get("phase"):
            for sec in phase_sections:
                if not re.search(rf"^## {re.escape(sec)}\s*$", text, re.M):
                    rep.error("FOUNDATION", f"skills/{name}", f"section '## {sec}' missing")
            rv = reg[name].get("reviewer")
            if rv and not os.path.isfile(os.path.join(agents_dir, f"{rv}.md")):
                rep.error("FOUNDATION", f"skills/{name}", f"reviewer agent {rv} not found in {agents_dir}")
            elif rv and rv not in text:
                rep.error("FOUNDATION", f"skills/{name}", f"SKILL.md does not name its reviewer {rv}")
        if reg[name].get("phase") and f"--skill {name}" not in text:
            rep.error("FOUNDATION", f"skills/{name}", f"does not run preflight/postflight with --skill {name}")


# ── self-test ────────────────────────────────────────────────────────────────
def review_record(slug, skill, phase, reviewer, verdict="pass", blocking=0, commit="abc1234"):
    return (f"---\nproduct: {slug}\nartifact: review\nskill: {skill}\nphase: {phase}\nreviewer: {reviewer}\n"
            f"reviewed_at: {_dt.date.today().isoformat()}\ncommit: {commit}\nverdict: {verdict}\n"
            f"findings: {{blocking: {blocking}, major: 0, minor: 0}}\n---\n# Review\n## Scope\nx\n## Findings\n"
            f"| ID | Severity | Where | Finding | Suggested fix |\n|---|---|---|---|---|\n## Checks run\nx\n")


def write_reviews(ws, fnd, slug, phases, verdict="pass"):
    """Passing review records for every reviewed skill of `phases` (tests and selftest)."""
    os.makedirs(os.path.join(ws, "reviews"), exist_ok=True)
    for name, sk in skill_registry(fnd, required=False).items():
        if sk.get("phase") in phases and sk.get("reviewer"):
            with open(os.path.join(ws, "reviews", f"{name}-01.md"), "w") as f:
                f.write(review_record(slug, name, sk["phase"], sk["reviewer"], verdict, 1 if verdict == "fail" else 0))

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
    dump("01-discovery/exploration-state.yaml", {"areas": [{"key": "main", "name": "Main", "coverage": "complete"}],
         "screens": [{"key": "home", "name": "Home", "area": "main", "status": "visited", "evidence": ["EV-001"]}],
         "frontier": [{"screen": "home", "action": "Tap add", "status": "tried"}], "edges": [],
         "sessions": [{"date": today, "batch": "B1", "observed": ["home"]}], "last_position": {"screen": "home"}})
    hd = {"by": "Tester", "date": today, "statement": "ok"}
    dump("03-design/design-progress.yaml", {"checkpoints": [
        {"id": "DC1", "kind": "visual_direction", "screens": ["S-001"], "status": "accepted", "screenshots": ["x.png"],
         "decision": dict(hd, decision="accepted")},
        {"id": "DC2", "kind": "flow", "flows": ["FL-001"], "status": "accepted", "screenshots": ["y.png"],
         "decision": dict(hd, decision="accepted")}]})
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
                    f"approver: Tester\ndecided_at: {today}\nfactory_version: '{current_factory()[0]}'\n"
                    f"fingerprints:\n" + "\n".join(out) + "\n---\n# {g}\n")
    write_reviews(ws, fnd, "demo-app", ("P1", "P2", "P3"))
    r = check()
    expect("valid populated product has no errors", not r.errors, r)

    # 2b. a failed latest review of an approved phase is a REVIEW error
    rv = os.path.join(ws, "reviews", "app-spec-02.md")
    with open(rv, "w") as f:
        f.write(review_record("demo-app", "app-spec", "P2", "spec-reviewer", "fail", blocking=1))
    r = check()
    expect("failed review of approved phase detected", "REVIEW" in r.codes("error"))
    os.remove(rv)

    # 2c. discovery frontier open in a completed P1 -> EXPLORATION; approval under an older factory -> warning
    ex_p = os.path.join(ws, "01-discovery/exploration-state.yaml")
    with open(ex_p) as f:
        good_ex = f.read()
    g1 = os.path.join(ws, "gates", "G1.md")
    with open(g1) as f:
        good_g1 = f.read()
    with open(g1, "w") as f:   # G1 approved under 0.2.1: no exploration-state.yaml existed then
        f.write("".join(l for l in good_g1.splitlines(True) if "exploration-state" not in l)
                .replace(f"factory_version: '{current_factory()[0]}'", "factory_version: '0.2.1'"))
    os.remove(ex_p)
    r = check()
    expect("legacy approval stays valid (new output/scope only warned)", not r.errors
           and {"STRUCTURE", "APPROVAL"} <= r.codes("warning"), r)
    with open(g1, "w") as f:
        f.write(good_g1)
    with open(ex_p, "w") as f:
        f.write(good_ex)
    states(P1="in_progress", P2="not_started", P3="not_started", P4="not_started")
    os.rename(g1, g1 + ".bak")
    dump("01-discovery/exploration-state.yaml", {"frontier": [{"screen": "home", "action": "Tap add", "status": "untried"}]})
    r = check()
    expect("open discovery frontier allowed while P1 works", "EXPLORATION" not in r.codes("error"))
    states(P1="complete")
    r = check()
    expect("open discovery frontier blocks P1 completion", "EXPLORATION" in r.codes("error"))
    os.rename(g1 + ".bak", g1)
    with open(ex_p, "w") as f:
        f.write(good_ex)
    states(P1="complete", P2="approved", P3="approved", P4="in_progress")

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
    i = sub.add_parser("init"); i.add_argument("slug"); i.add_argument("--name", required=True)
    i.add_argument("--dest", default=PRODUCTS)
    for cmd in ("preflight", "postflight"):
        x = sub.add_parser(cmd); x.add_argument("product"); x.add_argument("--skill", required=True)
        x.add_argument("--json", action="store_true")
    gc = sub.add_parser("gatecheck"); gc.add_argument("product"); gc.add_argument("--gate", required=True)
    gc.add_argument("--json", action="store_true")
    s = sub.add_parser("status"); s.add_argument("product"); s.add_argument("--json", action="store_true")
    n = sub.add_parser("next"); n.add_argument("product"); n.add_argument("--json", action="store_true")
    ap_ = sub.add_parser("approve"); ap_.add_argument("product")
    g_ = ap_.add_mutually_exclusive_group(); g_.add_argument("--gate"); g_.add_argument("--cr")
    g_.add_argument("--checkpoint")
    ap_.add_argument("--decision", required=True); ap_.add_argument("--approver")
    ap_.add_argument("--statement", required=True); ap_.add_argument("--conditions", action="append", default=[])
    ap_.add_argument("--date")
    d = sub.add_parser("doctor"); d.add_argument("product"); d.add_argument("--json", action="store_true")
    pe = sub.add_parser("pending"); pe.add_argument("product"); pe.add_argument("--json", action="store_true")
    ci = sub.add_parser("cr-impact"); ci.add_argument("product"); ci.add_argument("--ids", nargs="*", default=[])
    ci.add_argument("--artifacts", nargs="*", default=[])
    cn = sub.add_parser("cr-new"); cn.add_argument("product"); cn.add_argument("--title", required=True)
    cn.add_argument("--change", required=True); cn.add_argument("--reason", required=True)
    cn.add_argument("--ids", nargs="*", default=[]); cn.add_argument("--artifacts", nargs="*", default=[])
    cn.add_argument("--raised-by", default="claude-code")
    ca = sub.add_parser("cr-applied"); ca.add_argument("product"); ca.add_argument("--cr", required=True)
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
    if a.cmd == "init":
        return cmd_init(fnd, a.slug, a.name, a.dest)
    if a.cmd in ("preflight", "postflight", "gatecheck"):
        rep = Report()
        if a.cmd == "gatecheck":
            cmd_gatecheck(fnd, a.product, a.gate, rep)
        else:
            (cmd_preflight if a.cmd == "preflight" else cmd_postflight)(fnd, a.product, a.skill, rep)
        rep.print(a.json)
        if not a.json:
            print("RESULT: " + ("FAIL — stop and report" if rep.errors else "OK"))
        return 1 if rep.errors else 0
    if a.cmd in ("status", "next", "approve", "doctor", "cr-impact", "cr-new", "cr-applied", "pending") and not os.path.isdir(a.product):
        sys.exit(f"not a directory: {a.product}")
    if a.cmd == "status":
        return cmd_status(fnd, a.product, a.json)
    if a.cmd == "next":
        return cmd_next(fnd, a.product, a.json)
    if a.cmd == "approve":
        if a.gate and a.gate not in fnd.workflow["gates"]:
            sys.exit(f"unknown gate {a.gate}")
        return cmd_approve(fnd, a.product, a.gate, a.cr, a.decision, a.approver, a.statement, a.conditions, a.date,
                           a.checkpoint)
    if a.cmd == "pending":
        return cmd_pending(fnd, a.product, a.json)
    if a.cmd == "cr-impact":
        print(json.dumps(cmd_cr_impact(fnd, a.product, a.ids, a.artifacts), indent=2))
        return 0
    if a.cmd == "cr-new":
        return cmd_cr_new(fnd, a.product, a.title, a.change, a.reason, a.ids, a.artifacts, a.raised_by)
    if a.cmd == "cr-applied":
        return cmd_cr_applied(fnd, a.product, a.cr)
    if a.cmd == "doctor":
        rep = cmd_doctor(fnd, a.product)
        rep.print(a.json)
        return 1 if rep.errors else 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
