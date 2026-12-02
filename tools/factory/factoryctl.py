#!/usr/bin/env python3
"""AI App Factory — product repository bootstrap, controlled sync, health checks and feedback.

Commands (run from the factory repository with its .venv python):
  new <dest> --name NAME [--slug S] [intake hints] [--ref REF | --from-worktree] [--no-git]
             [--remote URL --approve-remote] [--git-user-name N --git-user-email E]
             [--python PATH | --setup-venv] [--dry-run] [--json]
      Create a NEW independent product repository at <dest> (outside any git repository): seed the
      workspace, install factory-managed files, write .factory/product.yaml and .factory/manifest.yaml,
      git init (local only), commit, validate. Never overwrites; never pushes.
  update <product> [--ref REF | --from-worktree] [--dry-run] [--take-factory PATH]... [--keep-local PATH]...
             [--add-missing-seeds] [--allow-dirty] [--json]
      Controlled sync of factory-managed files. Updates only files unchanged since install; reports
      local modifications and conflicts; never writes protected product paths (factory.yaml `protected`).
  doctor [<product>] [--json]
      Factory health (manifest, git, check-foundation, adb, user-level MCP names) and, with a product,
      its drift and integrity. Read-only.
  feedback --title T --body B [--category C] [--product P]
      Record factory feedback from product work as feedback/FB-###.md in the factory.
  plan [--ref REF | --from-worktree]
      Print the managed and seeded file lists of the manifest (debug).
  ds-status [--json]
      Master Design System state in the factory worktree: latest approved version, pending reviews, and the
      fingerprinted files that differ from the approved record (products never receive an unapproved DS).
  ds-review --version X.Y [--figma-file NAME] [--include PATH]... [--json]
      After a reviewed DS change (/factory-design-system): create foundation/design-system/review/
      ds-review-vX.Y.md with status pending, fresh fingerprints and a self-review skeleton. Never approves.
  ds-approve --version X.Y --decision approved|rejected --approver NAME --statement TEXT [--json]
      Record the human's decision on a pending DS review (stated in chat, verbatim). Refuses stale fingerprints.

`new` and `update` refuse to distribute a factory commit whose fingerprinted Master Design System files differ
from the latest approved ds-review record. `update` classifies changes as tooling or requirement; requirement
changes that touch approved phases are reported and recorded as `re_review_recommended` in the product lock
(approvals are never invalidated; status.yaml is never written).

Content always comes from a git commit of the factory (default HEAD) unless --from-worktree is given
(development only; recorded as <commit>-dirty).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import fnmatch
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("Missing dependencies. Run: python3 -m venv .venv && .venv/bin/pip install -r tools/validation/requirements.txt")

FACTORY = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SLUG_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
FILL_EXT = (".md", ".yaml", ".yml", ".json")
NAME_PH = "<New Product Name>"
NOT_APPROVERS = {"claude", "claude-code", "agent", "assistant", "ai"}
DS_REVIEW_DIR = "foundation/design-system/review"
# Requirement-type sources: a change can alter what an approved phase had to satisfy.
REQUIREMENT_SOURCES = ("product-template/.claude/rules/", "foundation/templates/", "foundation/quality-gates/",
                       "foundation/workflows/", "foundation/standards/", "foundation/schemas/",
                       "foundation/design-system/")


class FactoryError(Exception):
    pass


# ── helpers ──────────────────────────────────────────────────────────────────
def git(cwd, *args, check=True, binary=False):
    r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=not binary)
    if check and r.returncode != 0:
        raise FactoryError(f"git {' '.join(args)} failed in {cwd}: {(r.stderr or b'').strip() if not binary else r.stderr}")
    return r.stdout if binary else r.stdout.strip()


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def today():
    return _dt.date.today().isoformat()


def inside_git_repo(path):
    """True if `path` (or its nearest existing ancestor) is inside a git work tree."""
    p = os.path.abspath(path)
    while not os.path.exists(p):
        p = os.path.dirname(p)
    r = subprocess.run(["git", "-C", p, "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == "true"


def excluded(src, patterns):
    return any(fnmatch.fnmatch(src, pat) or (pat.endswith("/**") and src.startswith(pat[:-2])) for pat in patterns)


def under(path, prefixes):
    for pre in prefixes:
        if pre.endswith("/") and (path == pre.rstrip("/") or path.startswith(pre)):
            return pre
        if path == pre:
            return pre
    return None


# ── source export ────────────────────────────────────────────────────────────
class Source:
    """A frozen copy of the factory at a commit (or the working tree) in a temp directory."""

    def __init__(self, factory=FACTORY, ref="HEAD", worktree=False):
        self.factory = factory
        self.tmp = tempfile.mkdtemp(prefix="aif-src-")
        self.root = os.path.join(self.tmp, "src")
        os.makedirs(self.root)
        head = git(factory, "rev-parse", "HEAD")
        if worktree:
            files = git(factory, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")
            for rel in filter(None, files):
                sp = os.path.join(factory, rel)
                if os.path.isfile(sp):
                    dp = os.path.join(self.root, rel)
                    os.makedirs(os.path.dirname(dp), exist_ok=True)
                    shutil.copy2(sp, dp)
            dirty = bool(git(factory, "status", "--porcelain"))
            self.commit = head[:12] + ("-dirty" if dirty else "")
            self.ref = "worktree"
        else:
            self.commit = git(factory, "rev-parse", f"{ref}^{{commit}}")[:12]
            data = git(factory, "archive", "--format=tar", ref, binary=True)
            with tarfile.open(fileobj=io.BytesIO(data)) as tf:
                if sys.version_info >= (3, 12):
                    tf.extractall(self.root, filter="data")
                else:
                    tf.extractall(self.root)
            self.ref = ref
        mp = os.path.join(self.root, "factory.yaml")
        if not os.path.isfile(mp):
            raise FactoryError(f"factory.yaml not found at {self.ref} ({self.commit})")
        with open(mp, encoding="utf-8") as f:
            self.manifest = yaml.safe_load(f)
        r = subprocess.run(["git", "-C", factory, "remote", "get-url", "origin"], capture_output=True, text=True)
        self.remote = r.stdout.strip() or None

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def files(self, section):
        """[(src_rel, dest_rel)] for a manifest section ('managed' or 'seeded')."""
        out, excl = [], self.manifest.get("exclude") or []
        for m in self.manifest.get(section) or []:
            src, dest, own_excl = m["src"], m["dest"], m.get("exclude") or []
            sp = os.path.join(self.root, src)
            if src.endswith("/"):
                if not os.path.isdir(sp):
                    raise FactoryError(f"{section} source {src} missing at {self.commit}")
                for dp, dirs, fs in os.walk(sp):
                    dirs.sort()
                    for fn in sorted(fs):
                        rel_in = os.path.relpath(os.path.join(dp, fn), sp).replace(os.sep, "/")
                        s = src + rel_in
                        if excluded(s, excl) or rel_in in own_excl:
                            continue
                        d = os.path.normpath(os.path.join(dest, rel_in)).replace(os.sep, "/")
                        out.append((s, d))
            else:
                if not os.path.isfile(sp):
                    raise FactoryError(f"{section} source {src} missing at {self.commit}")
                if not excluded(src, excl):
                    out.append((src, dest))
        dests = [d for _, d in out]
        dup = {d for d in dests if dests.count(d) > 1}
        if dup:
            raise FactoryError(f"{section}: several sources map to {sorted(dup)}")
        return out

    def read(self, src):
        with open(os.path.join(self.root, src), "rb") as f:
            return f.read()

    def mode(self, src):
        return os.stat(os.path.join(self.root, src)).st_mode & 0o777

    def validate(self):
        """Manifest consistency: managed dests never protected, managed and seeded disjoint."""
        prot = self.manifest.get("protected") or []
        errs = []
        managed = self.files("managed")
        for s, d in managed:
            if under(d, prot):
                errs.append(f"managed {s} → {d} is a protected product path")
        md = {d for _, d in managed}
        for s, d in self.files("seeded"):
            if d in md:
                errs.append(f"{d} is both managed and seeded")
        f = self.manifest.get("factory") or {}
        if not re.fullmatch(r"\d+\.\d+\.\d+", str(f.get("version", ""))):
            errs.append("factory.version must be semver x.y.z")
        errs += ds_guard(self.root)
        return errs


# ── master design system approval ────────────────────────────────────────────
def _frontmatter(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 4)
    return (yaml.safe_load(text[4:end]) or {}), text[end + 4:]


def _vkey(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v)))


def ds_reviews(root):
    """[(version, rel, frontmatter)] of foundation/design-system/review/ds-review-v*.md, oldest first."""
    d = os.path.join(root, DS_REVIEW_DIR)
    out = []
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        m = re.fullmatch(r"ds-review-v(\d+\.\d+(?:\.\d+)?)\.md", fn)
        if m:
            fm, _ = _frontmatter(os.path.join(d, fn))
            out.append((m.group(1), f"{DS_REVIEW_DIR}/{fn}", fm or {}))
    return sorted(out, key=lambda x: _vkey(x[0]))


def ds_status(root):
    """Compare the fingerprinted DS files at `root` with the latest approved review (and pending ones)."""
    revs = ds_reviews(root)
    approved = [r for r in revs if r[2].get("status") in ("approved", "approved_with_conditions")]
    res = {"approved": None, "approved_record": None, "changed": [], "pending": [], "pending_matches": None,
           "latest_record": revs[-1][0] if revs else None}
    if not approved:
        return res
    ver, rel, fm = approved[-1]
    res.update(approved=ver, approved_record=rel)
    fps = fm.get("fingerprints") or {}
    for path, sha in sorted(fps.items()):
        p = os.path.join(root, path)
        if not os.path.isfile(p) or sha256_file(p) != sha:
            res["changed"].append(path)
    for v, r, f in revs:
        if f.get("status") == "pending" and _vkey(v) > _vkey(ver):
            res["pending"].append(v)
            pf = f.get("fingerprints") or {}
            if pf and all(os.path.isfile(os.path.join(root, k)) and sha256_file(os.path.join(root, k)) == h
                          for k, h in pf.items()):
                res["pending_matches"] = v
    return res


def ds_guard(root):
    """Errors that forbid distributing the factory at `root` to products (unapproved DS)."""
    st = ds_status(root)
    if not st["approved"] or not st["changed"]:
        return []
    why = (f"Master Design System v{st['pending_matches']} is pending human approval" if st["pending_matches"]
           else "no review record covers the change (run /factory-design-system)")
    return [f"fingerprinted design-system files differ from approved v{st['approved']} "
            f"({', '.join(st['changed'][:4])}{' …' if len(st['changed']) > 4 else ''}): {why}"]


def cmd_ds_status(a, out):
    st = ds_status(a.factory)
    out.update(st)
    out["distributable"] = not ds_guard(a.factory)
    return 0


def cmd_ds_review(a, out):
    root = a.factory
    ver = a.version.strip()
    if not re.fullmatch(r"\d+\.\d+", ver):
        raise FactoryError("--version must be MAJOR.MINOR (e.g. 0.2)")
    st = ds_status(root)
    if not st["approved"]:
        raise FactoryError("no approved design-system review found")
    if st["latest_record"] and _vkey(ver) <= _vkey(st["latest_record"]):
        raise FactoryError(f"version {ver} must be greater than the latest review record v{st['latest_record']}")
    rel = f"{DS_REVIEW_DIR}/ds-review-v{ver}.md"
    if os.path.exists(os.path.join(root, rel)):
        raise FactoryError(f"{rel} already exists")
    _, base_rel, base = next(r for r in ds_reviews(root) if r[0] == st["approved"])
    paths = list((base.get("fingerprints") or {}).keys()) + [p for p in a.include if p not in (base.get("fingerprints") or {})]
    missing = [p for p in paths if not os.path.isfile(os.path.join(root, p))]
    if missing:
        raise FactoryError(f"fingerprinted file(s) missing: {', '.join(missing)}")
    if not st["changed"] and not a.include:
        raise FactoryError(f"nothing changed since approved v{st['approved']}; no review needed")
    fps = {p: sha256_file(os.path.join(root, p)) for p in paths}
    fm = {"review": f"DS-REVIEW-{ver}", "subject": f"AIF Master Design System v{ver} (change from v{st['approved']})",
          "status": "pending", "prepared_by": "claude-code", "prepared_at": today(), "approver": None,
          "decided_at": None, "decision_notes": None, "previous": base_rel,
          "figma_file": a.figma_file, "fingerprints": fps}
    changed = "\n".join(f"| `{p}` | {'changed' if p in st['changed'] else ('added' if p not in (base.get('fingerprints') or {}) else 'unchanged')} |"
                        for p in paths)
    body = (f"\n# Design System review — AIF Master Design System v{ver}\n\n"
            f"**Decision requested:** approve, approve with conditions, or reject v{ver}. Only a human decides "
            "(`factoryctl ds-approve` with their statement from chat). Until then products keep receiving "
            f"v{st['approved']}: `factoryctl new/update` refuse to distribute changed fingerprinted files.\n\n"
            f"## 1. What changed\n| File | Change |\n|---|---|\n{changed}\n\n"
            "Describe each token/component/tooling change and why (feedback items, decisions).\n\n"
            "## 2. Verification evidence\n| Check | Result | How |\n|---|---|---|\n"
            "| Token references, cycles, themes | | `dstokens check --all` |\n"
            "| Generated outputs current | | `dstokens build --check` |\n"
            "| Unit tests | | `python -m unittest discover -s tools/design-tokens/tests` |\n"
            "| Figma master file name verified (\"AIF - Master Design System\") | | `figma_execute` read of `figma.root.name` |\n"
            "| Figma variables = repo (read-back parity) | | variable read-back diffed against `build/factory-default.figma.json` |\n"
            "| Visual check | | screenshots after each step |\n\n"
            "## 3. Impact on products\nProducts approved at G2 under the previous DS keep their approval; "
            "`/factory-update` reports \"re-review recommended\" for their P3.\n\n"
            "## Self-review\n| Criterion | Result (pass/fail/n.a.) | Note |\n|---|---|---|\n"
            "| Fingerprints taken after the last change | | |\n| Previous approved record unchanged | | |\n"
            "| Figma checks actually run (else marked not verified) | | |\n\n## Decision (human)\n")
    with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
        f.write("---\n" + yaml.safe_dump(fm, sort_keys=False, width=1000, allow_unicode=True) + "---" + body)
    out.update({"created": rel, "version": ver, "changed": st["changed"], "status": "pending"})
    return 0


def cmd_ds_approve(a, out):
    root = a.factory
    approver, statement = (a.approver or "").strip(), (a.statement or "").strip()
    if not approver or approver.lower() in NOT_APPROVERS or approver.startswith("<"):
        raise FactoryError("an approver name stated by the human is required (never the agent)")
    if not statement:
        raise FactoryError("--statement must quote the human's decision verbatim")
    if a.decision not in ("approved", "approved_with_conditions", "rejected"):
        raise FactoryError("decision must be approved, approved_with_conditions or rejected")
    rec = next((r for r in ds_reviews(root) if r[0] == a.version), None)
    if not rec:
        raise FactoryError(f"no review record ds-review-v{a.version}.md")
    v, rel, fm = rec
    if fm.get("status") != "pending":
        raise FactoryError(f"{rel} is {fm.get('status')!r}; only a pending review can be decided")
    stale = [k for k, h in (fm.get("fingerprints") or {}).items()
             if not os.path.isfile(os.path.join(root, k)) or sha256_file(os.path.join(root, k)) != h]
    if stale:
        raise FactoryError(f"fingerprints outdated ({', '.join(stale)}); re-create the review record")
    path = os.path.join(root, rel)
    fm2, body = _frontmatter(path)
    fm2.update(status=a.decision, approver=approver, decided_at=a.date or today(),
               decision_notes=f"Decided in chat by {approver}, verbatim: {json.dumps(statement)}")
    body = body.rstrip("\n") + f"\n> {statement}\n\n— {approver}, {a.date or today()} ({a.decision})\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write("---\n" + yaml.safe_dump(fm2, sort_keys=False, width=1000, allow_unicode=True) + "---" + body)
    out.update({"recorded": rel, "decision": a.decision, "approver": approver})
    return 0


# ── bootstrap ────────────────────────────────────────────────────────────────
def fill(text, slug, name):
    return text.replace("<slug>", slug).replace(NAME_PH, name).replace("<Product name>", name).replace("YYYY-MM-DD", today())


def set_yaml_scalar(text, key, value):
    """Replace `  key: null` in a commented YAML file without losing comments."""
    if value is None:
        return text
    v = json.dumps(value) if not re.fullmatch(r"[\w.:-]+", str(value)) else str(value)
    return re.sub(rf"^(\s*{re.escape(key)}:)\s*null\b", lambda m: f"{m.group(1)} {v}", text, count=1, flags=re.M)


def cmd_new(a, out):
    name = (a.name or "").strip()
    if not name or name == NAME_PH:
        raise FactoryError("--name (the NEW product name) is required")
    slug = a.slug or re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not SLUG_RE.fullmatch(slug):
        raise FactoryError(f"invalid slug {slug!r}: lowercase kebab-case of the new product name")
    dest = os.path.abspath(a.dest)
    if os.path.exists(dest) and (not os.path.isdir(dest) or os.listdir(dest)):
        raise FactoryError(f"refusing to overwrite: {dest} exists and is not empty")
    fac = os.path.abspath(a.factory)
    if dest == fac or dest.startswith(fac + os.sep):
        raise FactoryError("product repositories live outside the factory repository")
    if inside_git_repo(os.path.dirname(dest)) and not a.allow_nested:
        raise FactoryError(f"{dest} would be nested inside an existing git repository; choose a folder outside it")
    if a.remote and not a.approve_remote:
        raise FactoryError("--remote needs --approve-remote (explicit human approval in chat); nothing was created")
    if a.approver_name is not None and (not a.approver_name.strip() or a.approver_name.strip().lower() in NOT_APPROVERS):
        raise FactoryError("--approver-name must be the human approver's name (stated by them), never the agent")
    with Source(a.factory, a.ref, a.from_worktree) as src:
        errs = src.validate()
        if errs:
            raise FactoryError("factory.yaml invalid: " + "; ".join(errs))
        seeded, managed = src.files("seeded"), src.files("managed")
        plan = {"dest": dest, "slug": slug, "name": name, "factory_version": src.manifest["factory"]["version"],
                "factory_commit": src.commit, "seeded": len(seeded), "managed": len(managed),
                "git": not a.no_git, "remote": a.remote}
        if a.dry_run:
            out["plan"] = plan
            out["files"] = {"seeded": [d for _, d in seeded], "managed": [d for _, d in managed]}
            return 0
        os.makedirs(dest, exist_ok=True)
        seeded_hashes, files = {}, {}
        for s, d in seeded:
            data = src.read(s)
            if s.endswith(FILL_EXT) and not os.path.basename(s).startswith("_template"):
                data = fill(data.decode("utf-8"), slug, name).encode("utf-8")
            if d == ".factory/product.yaml":
                t = data.decode("utf-8")
                for k, v in (("reference_package", a.reference_package), ("reference_version", a.reference_version),
                             ("device_serial", a.device), ("device_model", a.device_model),
                             ("approver", a.approver_name)):
                    t = set_yaml_scalar(t, k, v)
                data = t.encode("utf-8")
            write(dest, d, data, src.mode(s))
            seeded_hashes[d] = sha256_bytes(data)
        for s, d in managed:
            data = src.read(s)
            write(dest, d, data, src.mode(s))
            files[d] = {"sha256": sha256_bytes(data), "src": s}
        lock = {"factory": {"name": src.manifest["factory"]["name"], "version": src.manifest["factory"]["version"],
                            "layout": src.manifest["factory"].get("layout"), "commit": src.commit, "ref": src.ref,
                            "source_remote": src.remote},
                "installed_at": today(), "updated_at": today(),
                "history": [{"action": "bootstrap", "version": src.manifest["factory"]["version"],
                             "commit": src.commit, "date": today()}],
                "files": files, "seeded": seeded_hashes}
        write_lock(dest, lock)
    python = setup_python(dest, a)
    result = {"plan": plan, "python": python}
    if not a.no_git:
        result["git"] = git_init(dest, a, slug, plan)
    result["validation"] = validate_product(dest)
    out.update(result)
    return 0 if result["validation"]["ok"] else 1


def write(root, rel, data, mode=None):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)
    if mode is not None:
        os.chmod(p, mode)


def write_lock(dest, lock):
    p = os.path.join(dest, ".factory", "manifest.yaml")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write("# Factory lock — written by tools/factory/factoryctl.py (bootstrap/update). Do not edit.\n")
        yaml.safe_dump(lock, f, sort_keys=False, width=1000)


def setup_python(dest, a):
    if a.setup_venv:
        subprocess.run([sys.executable, "-m", "venv", os.path.join(dest, ".venv")], check=True)
        req = os.path.join(dest, ".factory", "tools", "validation", "requirements.txt")
        r = subprocess.run([os.path.join(dest, ".venv", "bin", "pip"), "install", "-q", "-r", req])
        return {"mode": "venv", "ok": r.returncode == 0}
    py = a.python or sys.executable
    with open(os.path.join(dest, ".factory", "python"), "w") as f:   # git-ignored, local only
        f.write(py + "\n")
    return {"mode": "local-pointer", "interpreter": py}


def git_identity(a):
    name = a.git_user_name or git(a.factory, "config", "--local", "user.name", check=False)
    email = a.git_user_email or git(a.factory, "config", "--local", "user.email", check=False)
    return name, email


def git_init(dest, a, slug, plan):
    r = {"initialized": False, "committed": False, "remote": None}
    git(dest, "init", "-q")
    git(dest, "symbolic-ref", "HEAD", "refs/heads/main")
    r["initialized"] = True
    name, email = git_identity(a)
    if name and email:
        git(dest, "config", "--local", "user.name", name)
        git(dest, "config", "--local", "user.email", email)
        git(dest, "add", "-A")
        msg = (f"{slug}: P0 bootstrap from {plan['factory_version']} ({plan['factory_commit']})\n\n"
               f"Created by tools/factory/factoryctl.py new.")
        if a.trailer:
            msg += "\n\n" + a.trailer
        git(dest, "commit", "-q", "-m", msg)
        r["committed"] = True
        r["head"] = git(dest, "rev-parse", "--short", "HEAD")
    else:
        r["note"] = "no repo-local git identity (factory has none and none given): files staged-free, not committed"
    if a.remote:
        git(dest, "remote", "add", "origin", a.remote)
        r["remote"] = a.remote
    return r


def run_product_tool(dest, *args):
    env = dict(os.environ, AIF_PYTHON=env_python(dest))
    r = subprocess.run([os.path.join(dest, ".factory", "bin", "factory"), *args], cwd=dest, capture_output=True,
                       text=True, env=env)
    return r.returncode, (r.stdout + r.stderr).strip()


def env_python(dest):
    if os.environ.get("AIF_PYTHON"):
        return os.environ["AIF_PYTHON"]
    venv = os.path.join(dest, ".venv", "bin", "python")
    if os.path.exists(venv):
        return venv
    ptr = os.path.join(dest, ".factory", "python")
    if os.path.exists(ptr):
        return open(ptr).read().strip()
    return sys.executable


def validate_product(dest):
    res = {}
    for label, args in (("check-foundation", ("check-foundation",)), ("check", ("check", ".")),
                        ("doctor", ("doctor", ".")), ("next", ("next", "."))):
        code, text = run_product_tool(dest, *args)
        res[label] = {"exit": code, "summary": text.splitlines()[-1] if text else ""}
    res["ok"] = all(v["exit"] == 0 for v in res.values() if isinstance(v, dict))
    return res


# ── update / sync ────────────────────────────────────────────────────────────
def load_lock(product):
    p = os.path.join(product, ".factory", "manifest.yaml")
    if not os.path.isfile(p):
        raise FactoryError(f"{product} is not a factory product repository (.factory/manifest.yaml missing)")
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def plan_update(product, src, lock, take_factory=(), keep_local=(), add_missing_seeds=False):
    """Compute sync actions. Pure: reads the product, writes nothing."""
    prot = src.manifest.get("protected") or []
    base = lock.get("files") or {}
    new = {d: (s, src.read(s)) for s, d in src.files("managed")}
    acts = []
    for d in sorted(set(new) | set(base)):
        p = os.path.join(product, d)
        local = sha256_file(p) if os.path.isfile(p) else None
        b = (base.get(d) or {}).get("sha256")
        if d in new:
            s, data = new[d]
            n = sha256_bytes(data)
            if b is None:
                kind = "add" if local is None else ("same" if local == n else "conflict")
                why = "new managed file" if local is None else "an untracked local file exists at this path"
            elif n == b:
                kind = "unchanged" if local == b else ("missing" if local is None else "local_modified")
                why = {"missing": "deleted locally; factory unchanged (restore with --take-factory)",
                       "local_modified": "modified locally; factory unchanged (kept)"}.get(kind, "")
            elif local == b:
                kind, why = "update", "factory changed; local copy unmodified"
            elif local == n:
                kind, why = "same", "local copy already equals the new factory version"
            else:
                kind = "conflict"
                why = "factory changed and the local copy was " + ("deleted" if local is None else "modified")
            if kind in ("conflict", "missing") and d in take_factory:
                kind, why = "overwrite", "conflict resolved by --take-factory (local change discarded)"
            elif kind == "conflict" and d in keep_local:
                kind, why = "keep_local", "conflict resolved by --keep-local (stays flagged as locally modified)"
            acts.append({"path": d, "action": kind, "src": s, "sha256": n, "why": why})
        else:
            if local is None:
                acts.append({"path": d, "action": "gone", "why": "removed from factory; already absent"})
            elif local == b:
                acts.append({"path": d, "action": "remove", "why": "removed from factory; local copy unmodified"})
            elif d in take_factory:
                acts.append({"path": d, "action": "remove", "why": "removed from factory; --take-factory"})
            else:
                acts.append({"path": d, "action": "conflict" if d not in keep_local else "keep_local",
                             "why": "removed from factory but modified locally"})
    for s, d in src.files("seeded"):
        if not os.path.exists(os.path.join(product, d)):
            acts.append({"path": d, "action": "seed" if add_missing_seeds else "seed_available", "src": s,
                         "why": "new template file in this factory version; product-owned once created"})
    for x in acts:
        if x["action"] in ("add", "update", "overwrite", "remove") and under(x["path"], prot):
            raise FactoryError(f"refusing: sync would write protected product path {x['path']}")
        x["class"] = classify(x.get("src") or base.get(x["path"], {}).get("src") or "")
    return acts


def classify(src):
    """tooling: applies directly (scripts, skills, agents, docs, bin); requirement: rules, templates, gate
    checklists, workflows, standards, schemas, design system (may change what an approved phase had to meet)."""
    return "requirement" if src.startswith(REQUIREMENT_SOURCES) else "tooling"


def _load_text_yaml(data):
    try:
        return yaml.safe_load(data) if data else None
    except Exception:
        return None


def requirement_impact(product, src, acts):
    """Approved phases a requirement-type change may affect. Read-only; never invalidates anything.
    Returns [{phase, gate, approved_under, reasons}]."""
    st = _load_text_yaml(_read(os.path.join(product, "status.yaml"))) or {}
    states = {p: (v or {}).get("state") for p, v in (st.get("phases") or {}).items()}
    wf = _load_text_yaml(src.read("foundation/workflows/workflow.yaml")) or {}
    phases = {p["id"]: p for p in wf.get("phases") or []}
    gate_of = {pid: g for g, spec in (wf.get("gates") or {}).items() for pid in spec.get("covers") or []}
    approved = [p for p in phases if states.get(p) in ("approved", "stale")]
    if not approved:
        return []
    old_wf = _load_text_yaml(_read(os.path.join(product, ".factory/foundation/workflows/workflow.yaml"))) or {}
    old_ph = {p["id"]: p for p in old_wf.get("phases") or []}
    old_g = _load_text_yaml(_read(os.path.join(product, ".factory/foundation/quality-gates/gates.yaml"))) or {}
    new_g = _load_text_yaml(src.read("foundation/quality-gates/gates.yaml")) or {}
    impact = {}

    def hit(pids, reason):
        for p in pids:
            if p in approved:
                impact.setdefault(p, [])
                if reason not in impact[p]:
                    impact[p].append(reason)
    for x in acts:
        if x.get("class") != "requirement" or x["action"] not in ("add", "update", "overwrite", "remove", "conflict", "keep_local"):
            continue
        s = x.get("src") or ""
        name = s.split("/")[-1]
        if s == "foundation/workflows/workflow.yaml":
            for pid, ph in phases.items():
                o = old_ph.get(pid) or {}
                if [i for i in ph.get("inputs") or []] != list(o.get("inputs") or []) or \
                        [a.get("path") for a in ph.get("outputs") or []] != [a.get("path") for a in o.get("outputs") or []]:
                    hit([pid], "workflow.yaml: inputs/outputs changed")
        elif s == "foundation/quality-gates/gates.yaml":
            if (old_g.get("common") or []) != (new_g.get("common") or []):
                hit(approved, "gates.yaml: common checklist changed")
            for g, items in (new_g.get("gates") or {}).items():
                if items != ((old_g.get("gates") or {}).get(g) or []):
                    hit([p for p, gg in gate_of.items() if gg == g], f"gates.yaml: {g} checklist changed")
        elif s.startswith("foundation/schemas/"):
            schema = name[: -len(".schema.json")] if name.endswith(".schema.json") else name
            users = [pid for pid, ph in phases.items() for a in ph.get("outputs") or [] if a.get("schema") == schema]
            hit(users or approved, f"schema {schema} changed")
        elif s.startswith("foundation/templates/product-workspace/"):
            rel = s[len("foundation/templates/product-workspace/"):]
            users = [pid for pid, ph in phases.items() for a in ph.get("outputs") or []
                     if rel == a.get("template") or (a.get("template", "").endswith("/") and rel.startswith(a["template"]))]
            hit(users, f"template {rel} changed")
        elif s.startswith("foundation/design-system/"):
            hit(["P3"], f"design system: {name} changed")
        else:   # rules, standards, other templates: cross-cutting
            hit(approved, f"{s.split('/')[-2]}/{name} changed")
    return [{"phase": p, "gate": gate_of.get(p), "reasons": r} for p, r in sorted(impact.items())]


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def cmd_update(a, out):
    product = os.path.abspath(a.product)
    lock = load_lock(product)
    if not a.dry_run and not a.allow_dirty and git(product, "status", "--porcelain", check=False):
        raise FactoryError("product working tree has uncommitted changes; commit them first (or --allow-dirty)")
    with Source(a.factory, a.ref, a.from_worktree) as src:
        errs = src.validate()
        if errs:
            raise FactoryError("factory.yaml invalid: " + "; ".join(errs))
        acts = plan_update(product, src, lock, set(a.take_factory), set(a.keep_local), a.add_missing_seeds)
        counts = {}
        for x in acts:
            counts[x["action"]] = counts.get(x["action"], 0) + 1
        conflicts = [x for x in acts if x["action"] == "conflict"]
        impact = requirement_impact(product, src, acts)
        gates_dir = os.path.join(product, "gates")
        for i in impact:
            gp = os.path.join(gates_dir, f"{i['gate']}.md") if i.get("gate") else None
            fm = _frontmatter(gp)[0] if gp and os.path.isfile(gp) else {}
            i.update(approved_under=(fm or {}).get("factory_version"), factory_version=src.manifest["factory"]["version"],
                     reason="; ".join(i.pop("reasons")), date=today())
        out["impact"] = impact
        out["classes"] = {c: sum(1 for x in acts if x.get("class") == c and x["action"] not in ("unchanged", "same", "gone"))
                          for c in ("tooling", "requirement")}
        out.update({"product": product, "from": {"version": lock["factory"]["version"], "commit": lock["factory"]["commit"]},
                    "to": {"version": src.manifest["factory"]["version"], "commit": src.commit},
                    "counts": counts, "actions": [x for x in acts if x["action"] != "unchanged"],
                    "applied": False})
        if conflicts:
            out["error"] = (f"{len(conflicts)} conflict(s); nothing was written. Resolve each with "
                            "--keep-local PATH or --take-factory PATH (the latter discards local changes).")
            return 2
        if a.dry_run:
            return 0
        slug = product_slug(product)
        name = product_name(product)
        files = dict(lock.get("files") or {})
        for x in acts:
            k, d = x["action"], x["path"]
            if k in ("add", "update", "overwrite", "same"):
                write(product, d, src.read(x["src"]), src.mode(x["src"]))
                files[d] = {"sha256": x["sha256"], "src": x["src"]}
            elif k == "keep_local":
                if "sha256" in x:
                    files[d] = {"sha256": x["sha256"], "src": x["src"], "local_override": True}
                else:
                    files.pop(d, None)
            elif k in ("remove", "gone"):
                if os.path.isfile(os.path.join(product, d)):
                    os.remove(os.path.join(product, d))
                files.pop(d, None)
            elif k == "seed":
                data = src.read(x["src"])
                if x["src"].endswith(FILL_EXT) and not os.path.basename(x["src"]).startswith("_template"):
                    data = fill(data.decode("utf-8"), slug, name).encode("utf-8")
                write(product, d, data, src.mode(x["src"]))
                lock.setdefault("seeded", {})[d] = sha256_bytes(data)
            elif k in ("unchanged", "local_modified"):
                files[d] = dict(files.get(d) or {}, src=x["src"])
        lock["files"] = files
        lock["factory"].update(version=src.manifest["factory"]["version"], layout=src.manifest["factory"].get("layout"),
                               commit=src.commit, ref=src.ref)
        lock["updated_at"] = today()
        if impact:   # never invalidates approvals: recorded for the human, shown by `factory status`
            keep = [r for r in lock.get("re_review_recommended") or [] if r.get("phase") not in {i["phase"] for i in impact}]
            lock["re_review_recommended"] = keep + impact
        lock.setdefault("history", []).append({"action": "update", "version": src.manifest["factory"]["version"],
                                               "commit": src.commit, "date": today()})
        write_lock(product, lock)
        out["applied"] = True
    out["validation"] = validate_product(product)
    return 0 if out["validation"]["ok"] else 1


def product_slug(product):
    with open(os.path.join(product, ".factory", "product.yaml"), encoding="utf-8") as f:
        return (yaml.safe_load(f) or {})["product"]["slug"]


def product_name(product):
    with open(os.path.join(product, ".factory", "product.yaml"), encoding="utf-8") as f:
        return (yaml.safe_load(f) or {})["product"]["name"]


# ── doctor ───────────────────────────────────────────────────────────────────
def user_mcp_servers():
    """Names (only) of MCP servers in the user-level Claude Code config. Values are never read out."""
    p = os.path.expanduser("~/.claude.json")
    try:
        with open(p, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception:
        return None
    names = set((doc.get("mcpServers") or {}).keys())
    return sorted(names)


def cmd_doctor(a, out):
    checks = []

    def add(level, what, msg):
        checks.append({"level": level, "check": what, "message": msg})

    add("ok", "python", sys.version.split()[0])
    try:
        import jsonschema  # noqa: F401
        add("ok", "python deps", "pyyaml, jsonschema importable")
    except ImportError:
        add("error", "python deps", "jsonschema missing: .venv/bin/pip install -r tools/validation/requirements.txt")
    try:
        head = git(a.factory, "rev-parse", "--short", "HEAD")
        dirty = git(a.factory, "status", "--porcelain")
        add("ok" if not dirty else "warn", "factory git",
            f"HEAD {head}" + (" — uncommitted changes are NOT included in new products (commit first)" if dirty else ""))
        with Source(a.factory, "HEAD") as src:
            errs = src.validate()
            for e in errs:
                add("error", "factory.yaml", e)
            if not errs:
                add("ok", "factory.yaml", f"version {src.manifest['factory']['version']}: "
                    f"{len(src.files('managed'))} managed, {len(src.files('seeded'))} seeded files at HEAD")
    except FactoryError as e:
        add("error", "factory", str(e))
    r = subprocess.run([sys.executable, os.path.join(a.factory, "tools", "validation", "factory.py"), "check-foundation"],
                       capture_output=True, text=True)
    add("ok" if r.returncode == 0 else "error", "check-foundation", (r.stdout.strip().splitlines() or [""])[-1])
    adb = shutil.which("adb")
    if not adb:
        add("warn", "adb", "not on PATH (needed from P0 for device checks; install Android platform-tools)")
    else:
        r = subprocess.run([adb, "devices"], capture_output=True, text=True, timeout=20)
        devs = [l.split("\t") for l in r.stdout.splitlines()[1:] if "\t" in l]
        add("ok" if devs else "warn", "adb", f"{len(devs)} device(s): " + ", ".join(f"{s} ({st})" for s, st in devs)
            if devs else "no device attached (never booted automatically)")
    names = user_mcp_servers()
    if names is None:
        add("warn", "mcp", "~/.claude.json not readable; cannot confirm the user-level figma-console server")
    else:
        add("ok" if "figma-console" in names else "warn", "mcp",
            "user-level figma-console server configured" if "figma-console" in names
            else "figma-console not in user-level MCP servers (needed from P3; see docs/mcp-setup.md)")
    if a.product:
        product = os.path.abspath(a.product)
        try:
            lock = load_lock(product)
            with Source(a.factory, "HEAD") as src:
                acts = plan_update(product, src, lock)
                fv = src.manifest["factory"]["version"]
            pv = lock["factory"]["version"]
            add("ok" if pv == fv else "warn", "product version",
                f"product on {pv} ({lock['factory']['commit']}), factory HEAD {fv}")
            pending = [x for x in acts if x["action"] in ("add", "update", "remove", "seed_available")]
            local = [x["path"] for x in acts if x["action"] in ("local_modified", "conflict", "missing")]
            if pending:
                add("warn", "product drift", f"{len(pending)} managed change(s) available (/factory-update dry-run)")
            if local:
                add("warn", "product local changes", f"{len(local)} managed file(s) modified/missing locally: "
                    + ", ".join(local[:8]) + (" …" if len(local) > 8 else ""))
            code, text = run_product_tool(product, "doctor", ".")
            add("ok" if code == 0 else "error", "product doctor", (text.splitlines() or [""])[-1])
            code, text = run_product_tool(product, "check", ".")
            add("ok" if code == 0 else "error", "product check", (text.splitlines() or [""])[-1])
            mcp = os.path.join(product, ".mcp.json")
            if os.path.exists(mcp):
                with open(mcp, encoding="utf-8") as f:
                    txt = f.read()
                if re.search(r'(?i)"(token|api[_-]?key|secret|password|authorization)"\s*:\s*"(?!\$\{)', txt):
                    add("error", "product .mcp.json", "contains a literal credential; use ${ENV_VAR} references")
                else:
                    add("ok", "product .mcp.json", "present, no literal credentials detected")
        except FactoryError as e:
            add("error", "product", str(e))
    out["checks"] = checks
    return 1 if any(c["level"] == "error" for c in checks) else 0


# ── feedback ─────────────────────────────────────────────────────────────────
def cmd_feedback(a, out):
    d = os.path.join(a.factory, "feedback")
    os.makedirs(d, exist_ok=True)
    nums = [int(m.group(1)) for f in os.listdir(d) if (m := re.fullmatch(r"FB-(\d{3,})\.md", f))]
    fid = f"FB-{(max(nums) + 1 if nums else 1):03d}"
    ctx = {"product": None, "product_factory_version": None, "product_factory_commit": None}
    if a.product:
        lock = load_lock(os.path.abspath(a.product))
        ctx = {"product": product_slug(os.path.abspath(a.product)),
               "product_factory_version": lock["factory"]["version"],
               "product_factory_commit": lock["factory"]["commit"]}
    fm = {"id": fid, "title": a.title.strip(), "category": a.category, "status": "open", "raised_at": today(),
          "raised_by": a.raised_by, "factory_commit": git(a.factory, "rev-parse", "--short", "HEAD"), **ctx}
    with open(os.path.join(d, f"{fid}.md"), "w", encoding="utf-8") as f:
        f.write("---\n" + yaml.safe_dump(fm, sort_keys=False, width=1000) + "---\n"
                f"# {fid} — {a.title.strip()}\n\n## Observation\n{a.body.strip()}\n\n"
                "## Triage (factory maintainer)\n- Affected factory artifacts:\n- Decision:\n")
    out.update({"created": f"feedback/{fid}.md", **fm})
    return 0


def cmd_plan(a, out):
    with Source(a.factory, a.ref, a.from_worktree) as src:
        out.update({"version": src.manifest["factory"]["version"], "commit": src.commit,
                    "errors": src.validate(), "managed": [d for _, d in src.files("managed")],
                    "seeded": [d for _, d in src.files("seeded")]})
    return 1 if out["errors"] else 0


# ── output ───────────────────────────────────────────────────────────────────
def render(cmd, out):
    if "error" in out and (cmd != "update" or "from" not in out):
        print(f"ERROR: {out['error']}")
        return
    if cmd == "new":
        if "plan" in out and "validation" not in out:
            p = out["plan"]
            print(f"DRY RUN — would create {p['dest']} ({p['slug']}, \"{p['name']}\") from factory "
                  f"{p['factory_version']} ({p['factory_commit']}): {p['seeded']} seeded + {p['managed']} managed files")
            return
        p, g, v = out["plan"], out.get("git") or {}, out["validation"]
        print(f"created {p['dest']}  ({p['slug']}, factory {p['factory_version']} @ {p['factory_commit']})")
        print(f"  files: {p['seeded']} seeded, {p['managed']} managed; python: {out['python']}")
        if g:
            print(f"  git: initialized{', committed ' + g['head'] if g.get('committed') else ' (not committed: ' + g.get('note', '') + ')'}"
                  f"; remote: {g.get('remote') or 'none (local only)'}")
        for k in ("check-foundation", "check", "doctor", "next"):
            print(f"  {k:<17} exit {v[k]['exit']}: {v[k]['summary']}")
        print("next: open Claude Code in the new folder and run /app-next" if v["ok"] else "VALIDATION FAILED — see above")
    elif cmd == "update":
        print(f"update {out.get('product')}: {out['from']['version']} ({out['from']['commit']}) → "
              f"{out['to']['version']} ({out['to']['commit']})" + ("" if out.get("applied") else "  [not applied]"))
        print("  " + ", ".join(f"{k}: {v}" for k, v in sorted(out["counts"].items())))
        if out.get("classes"):
            print("  changes: " + ", ".join(f"{k}: {v}" for k, v in out["classes"].items()))
        for x in out["actions"]:
            print(f"  {x['action'].upper():<15} {x['path']}  [{x.get('class', '?')}] — {x['why']}")
        for i in out.get("impact") or []:
            print(f"  RE-REVIEW RECOMMENDED {i['phase']} ({i['gate']}, approved under factory "
                  f"{i.get('approved_under') or '< 0.3.0'}): {i['reason']} — approvals stay valid; a CR applies new requirements")
        if out.get("error"):
            print(f"ERROR: {out['error']}")
        if out.get("validation"):
            for k in ("check-foundation", "check", "doctor"):
                print(f"  {k:<17} exit {out['validation'][k]['exit']}: {out['validation'][k]['summary']}")
    elif cmd == "ds-status":
        print(f"Master Design System: approved v{out['approved']} ({out['approved_record']})")
        print(f"  changed since approval: {', '.join(out['changed']) or 'none'}")
        print(f"  pending reviews: {', '.join('v' + v for v in out['pending']) or 'none'}"
              + (f" (v{out['pending_matches']} matches the current files)" if out.get("pending_matches") else ""))
        print(f"  distributable to products: {'yes' if out['distributable'] else 'NO — awaiting a human-approved review'}")
    elif cmd in ("ds-review", "ds-approve"):
        print(json.dumps(out, indent=2))
    elif cmd == "doctor":
        for c in out["checks"]:
            print(f"{c['level'].upper():5} {c['check']:<22} {c['message']}")
    else:
        print(json.dumps(out, indent=2))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--factory", default=FACTORY, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def source_opts(p):
        g = p.add_mutually_exclusive_group()
        g.add_argument("--ref", default="HEAD", help="factory git ref to install from (default HEAD)")
        g.add_argument("--from-worktree", action="store_true", help="use uncommitted factory files (development)")
        p.add_argument("--json", action="store_true")

    n = sub.add_parser("new")
    n.add_argument("dest")
    n.add_argument("--name", required=True)
    n.add_argument("--slug")
    n.add_argument("--reference-package")
    n.add_argument("--reference-version")
    n.add_argument("--device")
    n.add_argument("--device-model")
    n.add_argument("--approver-name", help="human approver's name, as stated by them (product.yaml product.approver)")
    n.add_argument("--no-git", action="store_true")
    n.add_argument("--remote")
    n.add_argument("--approve-remote", action="store_true")
    n.add_argument("--git-user-name")
    n.add_argument("--git-user-email")
    n.add_argument("--trailer", help="extra commit trailer line(s) for the bootstrap commit")
    n.add_argument("--python")
    n.add_argument("--setup-venv", action="store_true")
    n.add_argument("--allow-nested", action="store_true", help=argparse.SUPPRESS)
    n.add_argument("--dry-run", action="store_true")
    source_opts(n)
    u = sub.add_parser("update")
    u.add_argument("product")
    u.add_argument("--dry-run", action="store_true")
    u.add_argument("--take-factory", action="append", default=[])
    u.add_argument("--keep-local", action="append", default=[])
    u.add_argument("--add-missing-seeds", action="store_true")
    u.add_argument("--allow-dirty", action="store_true")
    source_opts(u)
    d = sub.add_parser("doctor")
    d.add_argument("product", nargs="?")
    d.add_argument("--json", action="store_true")
    f = sub.add_parser("feedback")
    f.add_argument("--title", required=True)
    f.add_argument("--body", required=True)
    f.add_argument("--category", choices=["bug", "gap", "improvement", "question"], default="improvement")
    f.add_argument("--product")
    f.add_argument("--raised-by", default="claude-code")
    f.add_argument("--json", action="store_true")
    pl = sub.add_parser("plan")
    source_opts(pl)
    dss = sub.add_parser("ds-status"); dss.add_argument("--json", action="store_true")
    dsr = sub.add_parser("ds-review"); dsr.add_argument("--version", required=True)
    dsr.add_argument("--figma-file", default="AIF - Master Design System")
    dsr.add_argument("--include", action="append", default=[], help="extra file to fingerprint (factory-relative)")
    dsr.add_argument("--json", action="store_true")
    dsa = sub.add_parser("ds-approve"); dsa.add_argument("--version", required=True)
    dsa.add_argument("--decision", required=True); dsa.add_argument("--approver", required=True)
    dsa.add_argument("--statement", required=True); dsa.add_argument("--date"); dsa.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    out = {}
    try:
        code = {"new": cmd_new, "update": cmd_update, "doctor": cmd_doctor, "feedback": cmd_feedback,
                "plan": cmd_plan, "ds-status": cmd_ds_status, "ds-review": cmd_ds_review,
                "ds-approve": cmd_ds_approve}[a.cmd](a, out)
    except FactoryError as e:
        out["error"] = str(e)
        code = 2
    if getattr(a, "json", False) or a.cmd in ("feedback", "plan"):
        print(json.dumps(out, indent=2, default=str))
    else:
        render(a.cmd, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
