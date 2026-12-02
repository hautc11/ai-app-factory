"""Integration tests for tools/factory/factoryctl.py: bootstrap of an independent product repository,
controlled update with conflict detection, protected paths, remote approval, and the product's own tools.

A temporary factory git repository is built from the current factory working tree (tracked + untracked,
not ignored files), so the tests exercise exactly the code under review. Products are created in a
temporary folder outside any git repository.

Run: .venv/bin/python -m unittest discover -s tools/factory/tests -v
"""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import factoryctl as fc  # noqa: E402

REAL = fc.FACTORY
yaml = fc.yaml


def sh(cwd, *args):
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def rd(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def yl(path):
    return yaml.safe_load(rd(path))


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = fc.main(list(argv))
    return code, buf.getvalue()


class FactoryctlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="factoryctl-")
        cls.factory = os.path.join(cls.tmp, "factory")
        files = fc.git(REAL, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")
        for rel in filter(None, files):
            sp = os.path.join(REAL, rel)
            if os.path.isfile(sp):
                dp = os.path.join(cls.factory, rel)
                os.makedirs(os.path.dirname(dp), exist_ok=True)
                shutil.copy2(sp, dp)
        sh(cls.factory, "git", "init", "-q")
        sh(cls.factory, "git", "config", "--local", "user.name", "Factory Test")
        sh(cls.factory, "git", "config", "--local", "user.email", "factory-test@example.invalid")
        sh(cls.factory, "git", "add", "-A")
        sh(cls.factory, "git", "commit", "-q", "-m", "test factory")
        cls.products = os.path.join(cls.tmp, "products")
        os.makedirs(cls.products)
        cls.env_py = sys.executable
        os.environ["AIF_PYTHON"] = sys.executable

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def new(self, name, *extra):
        dest = os.path.join(self.products, name)
        code, out = run("--factory", self.factory, "new", dest, "--name", name.replace("-", " ").title(), *extra)
        return code, out, dest

    def commit_factory(self, rel, text, mode="a"):
        with open(os.path.join(self.factory, rel), mode) as f:
            f.write(text)
        sh(self.factory, "git", "commit", "-qam", f"change {rel}")
        return fc.git(self.factory, "rev-parse", "HEAD")[:12]

    def product_tool(self, dest, *args):
        return subprocess.run([os.path.join(dest, ".factory", "bin", "factory"), *args], cwd=dest,
                              capture_output=True, text=True)

    # bootstrap ---------------------------------------------------------------
    def test_new_creates_independent_valid_repo(self):
        code, out, dest = self.new("alpha-notes", "--reference-package", "com.example.ref", "--device", "emulator-5554")
        self.assertEqual(code, 0, out)
        # own git history, not nested, local only
        self.assertEqual(os.path.realpath(sh(dest, "git", "rev-parse", "--show-toplevel")), os.path.realpath(dest))
        self.assertEqual(sh(dest, "git", "rev-list", "--count", "HEAD"), "1")
        head_commit = fc.git(self.factory, "rev-parse", "HEAD")[:12]
        self.assertIn(head_commit, sh(dest, "git", "log", "-1", "--format=%B"))
        self.assertEqual(sh(dest, "git", "remote"), "")
        self.assertEqual(sh(dest, "git", "status", "--porcelain"), "")
        self.assertEqual(sh(dest, "git", "config", "--local", "user.name"), "Factory Test")
        # skills, agents, rules, tools
        reg = yl(os.path.join(dest, ".claude/skills/phase-skills.yaml"))
        for name in reg["skills"]:
            self.assertTrue(os.path.isfile(os.path.join(dest, ".claude/skills", name, "SKILL.md")), name)
        for name in ("app-next", "app-status", "app-review", "app-approve", "app-change"):
            self.assertIn(name, reg["skills"])
        agents = [f for f in os.listdir(os.path.join(dest, ".claude/agents")) if f.endswith("-reviewer.md")]
        self.assertEqual(len(agents), 8)
        self.assertTrue(os.path.isfile(os.path.join(dest, ".claude/rules/quality-gates.md")))
        for tool in ("factory", "devicectl", "dstokens", "init-android"):
            self.assertTrue(os.access(os.path.join(dest, ".factory/bin", tool), os.X_OK), tool)
        for rel in (".factory/tools/validation/factory.py", ".factory/foundation/workflows/workflow.yaml",
                    ".factory/foundation/android-starter/init_project.py", ".factory/docs/command-reference.md"):
            self.assertTrue(os.path.isfile(os.path.join(dest, rel)), rel)
        self.assertFalse(os.path.exists(os.path.join(dest, "app")), "no Android source before P5")
        self.assertFalse(os.path.exists(os.path.join(dest, ".factory/foundation/android-starter/verification")))
        # approved design-system files are byte-identical to the factory
        for rel in ("foundation/design-system/tokens/primitives.json", "tools/design-tokens/dstokens.py",
                    "foundation/schemas/theme.schema.json"):
            self.assertEqual(fc.sha256_file(os.path.join(dest, ".factory", rel)), fc.sha256_file(os.path.join(REAL, rel)))
        # configuration
        cfg = yl(os.path.join(dest, ".factory/product.yaml"))
        self.assertEqual(cfg["product"]["slug"], "alpha-notes")
        self.assertEqual(cfg["intake"]["reference_package"], "com.example.ref")
        lock = yl(os.path.join(dest, ".factory/manifest.yaml"))
        fyaml = yl(os.path.join(self.factory, "factory.yaml"))
        self.assertEqual(lock["factory"]["version"], fyaml["factory"]["version"])
        self.assertEqual(lock["factory"]["commit"], head_commit)
        for rel, meta in lock["files"].items():
            self.assertEqual(fc.sha256_file(os.path.join(dest, rel)), meta["sha256"], rel)
        # workflow state and the product's own validator
        st = yl(os.path.join(dest, "status.yaml"))
        self.assertEqual(st["current_phase"], "P0")
        self.assertEqual(st["phases"]["P0"]["state"], "in_progress")
        self.assertTrue(all(v["state"] == "not_started" for k, v in st["phases"].items() if k != "P0"))
        for args in (("check-foundation",), ("check", "."), ("doctor", ".")):
            r = self.product_tool(dest, *args)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.product_tool(dest, "next", ".", "--json")
        self.assertIn('"skill": "app-init"', r.stdout)
        r = self.product_tool(dest, "preflight", ".", "--skill", "app-discover")
        self.assertNotEqual(r.returncode, 0)                       # missing prerequisite: G0 not approved
        self.assertIn("dependency P0", r.stdout)
        # selftest runs inside the product too
        self.assertEqual(self.product_tool(dest, "selftest").returncode, 0)

    def test_new_refuses_overwrite_nesting_and_unapproved_remote(self):
        code, out, dest = self.new("beta-notes")
        self.assertEqual(code, 0, out)
        before = sh(dest, "git", "rev-parse", "HEAD")
        code, out = run("--factory", self.factory, "new", dest, "--name", "Beta Notes")
        self.assertEqual(code, 2)
        self.assertIn("refusing to overwrite", out)
        self.assertEqual(sh(dest, "git", "rev-parse", "HEAD"), before)
        code, out = run("--factory", self.factory, "new", os.path.join(dest, "inner"), "--name", "Inner")
        self.assertEqual(code, 2)
        self.assertIn("nested", out)
        code, out = run("--factory", self.factory, "new", os.path.join(self.factory, "x"), "--name", "X")
        self.assertEqual(code, 2)
        gamma = os.path.join(self.products, "gamma")
        code, out = run("--factory", self.factory, "new", gamma, "--name", "Gamma", "--remote", "git@example.invalid:x/y.git")
        self.assertEqual(code, 2)
        self.assertIn("approve-remote", out)
        self.assertFalse(os.path.exists(gamma))
        code, out = run("--factory", self.factory, "new", gamma, "--name", "Gamma", "--remote",
                        "git@example.invalid:x/y.git", "--approve-remote")
        self.assertEqual(code, 0, out)
        self.assertEqual(sh(gamma, "git", "remote", "get-url", "origin"), "git@example.invalid:x/y.git")
        self.assertEqual(sh(gamma, "git", "branch", "-r"), "")    # never pushed / fetched

    def test_dry_run_writes_nothing(self):
        dest = os.path.join(self.products, "delta")
        code, out = run("--factory", self.factory, "new", dest, "--name", "Delta", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("DRY RUN", out)
        self.assertFalse(os.path.exists(dest))

    # update ------------------------------------------------------------------
    def test_update_sync_conflicts_and_protected_paths(self):
        code, out, dest = self.new("epsilon-notes")
        self.assertEqual(code, 0, out)
        spec_before = fc.sha256_file(os.path.join(dest, "02-spec/functional-spec.md"))
        code, out = run("--factory", self.factory, "update", dest, "--dry-run", "--json")
        self.assertEqual(code, 0, out)
        self.assertNotIn('"update"', out.replace('"applied"', ""))
        # factory changes one managed rule and one seeded template (product-owned → never synced)
        self.commit_factory("product-template/.claude/rules/safety.md", "\n- Test rule line.\n")
        self.commit_factory("foundation/templates/product-workspace/02-spec/functional-spec.md", "\nTemplate change.\n")
        code, out = run("--factory", self.factory, "update", dest, "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("UPDATE          .claude/rules/safety.md", out)
        self.assertIn(".factory/foundation/templates/product-workspace/02-spec/functional-spec.md", out)
        self.assertNotIn(" 02-spec/functional-spec.md", out)
        self.assertNotIn("Test rule line", rd(os.path.join(dest, ".claude/rules/safety.md")))  # dry run
        code, out = run("--factory", self.factory, "update", dest)
        self.assertEqual(code, 0, out)
        self.assertIn("Test rule line", rd(os.path.join(dest, ".claude/rules/safety.md")))
        self.assertEqual(fc.sha256_file(os.path.join(dest, "02-spec/functional-spec.md")), spec_before)
        lock = yl(os.path.join(dest, ".factory/manifest.yaml"))
        self.assertEqual(lock["factory"]["commit"], fc.git(self.factory, "rev-parse", "HEAD")[:12])
        self.assertEqual([h["action"] for h in lock["history"]], ["bootstrap", "update"])
        sh(dest, "git", "add", "-A")
        sh(dest, "git", "commit", "-qm", "factory update")
        # dirty product refused
        with open(os.path.join(dest, "PRODUCT.md"), "a") as f:
            f.write("note\n")
        code, out = run("--factory", self.factory, "update", dest)
        self.assertEqual(code, 2)
        self.assertIn("uncommitted", out)
        sh(dest, "git", "commit", "-qam", "note")
        # local modification + factory change = conflict, nothing written
        with open(os.path.join(dest, ".claude/rules/safety.md"), "a") as f:
            f.write("- Local product tweak.\n")
        sh(dest, "git", "commit", "-qam", "local tweak")
        self.commit_factory("product-template/.claude/rules/safety.md", "- Second factory line.\n")
        self.commit_factory("product-template/.claude/rules/testing.md", "\n- Another factory line.\n")
        lock_before = rd(os.path.join(dest, ".factory/manifest.yaml"))
        code, out = run("--factory", self.factory, "update", dest)
        self.assertEqual(code, 2, out)
        self.assertIn("CONFLICT        .claude/rules/safety.md", out)
        text = rd(os.path.join(dest, ".claude/rules/safety.md"))
        self.assertIn("Local product tweak", text)
        self.assertNotIn("Second factory line", text)
        self.assertNotIn("Another factory line", rd(os.path.join(dest, ".claude/rules/testing.md")))
        self.assertEqual(rd(os.path.join(dest, ".factory/manifest.yaml")), lock_before)
        # explicit resolution: keep the local file, take the rest
        code, out = run("--factory", self.factory, "update", dest, "--keep-local", ".claude/rules/safety.md")
        self.assertEqual(code, 0, out)
        self.assertIn("Local product tweak", rd(os.path.join(dest, ".claude/rules/safety.md")))
        self.assertIn("Another factory line", rd(os.path.join(dest, ".claude/rules/testing.md")))
        r = self.product_tool(dest, "doctor", ".")
        self.assertIn(".claude/rules/safety.md", r.stdout)        # still flagged as locally modified

    def test_update_refuses_manifest_that_targets_protected_paths(self):
        code, out, dest = self.new("zeta-notes")
        self.assertEqual(code, 0, out)
        path = os.path.join(self.factory, "factory.yaml")
        orig = rd(path)
        try:
            self.commit_factory("factory.yaml", orig.replace(
                "  - {src: docs/mcp-setup.md,                      dest: .factory/docs/mcp-setup.md}",
                "  - {src: docs/mcp-setup.md,                      dest: 02-spec/functional-spec.md}"), mode="w")
            spec = rd(os.path.join(dest, "02-spec/functional-spec.md"))
            code, out = run("--factory", self.factory, "update", dest)
            self.assertEqual(code, 2)
            self.assertIn("protected product path", out)
            self.assertEqual(rd(os.path.join(dest, "02-spec/functional-spec.md")), spec)
        finally:
            self.commit_factory("factory.yaml", orig, mode="w")

    def test_add_missing_seed_never_overwrites(self):
        code, out, dest = self.new("eta-notes")
        self.assertEqual(code, 0, out)
        os.remove(os.path.join(dest, "reviews/_template.md"))
        with open(os.path.join(dest, "status.yaml"), "a") as f:
            f.write("# product edit\n")
        sh(dest, "git", "commit", "-qam", "simulate older product")
        code, out = run("--factory", self.factory, "update", dest, "--dry-run")
        self.assertIn("SEED_AVAILABLE  reviews/_template.md", out)
        code, out = run("--factory", self.factory, "update", dest, "--add-missing-seeds")
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(dest, "reviews/_template.md")))
        self.assertIn("# product edit", rd(os.path.join(dest, "status.yaml")))

    def test_update_classifies_and_recommends_re_review(self):
        code, out, dest = self.new("iota-notes")
        self.assertEqual(code, 0, out)
        st_path = os.path.join(dest, "status.yaml")
        st = yl(st_path)
        for p in ("P0", "P1", "P2"):
            st["phases"][p] = {"state": "approved"}
        with open(st_path, "w") as f:
            yaml.safe_dump(st, f, sort_keys=False)
        with open(os.path.join(dest, "gates", "G1.md"), "w") as f:
            f.write("---\ngate: G1\nstatus: approved\nprepared_by: claude-code\nprepared_at: 2026-01-01\n"
                    "commit: abc\napprover: Tester\ndecided_at: 2026-01-01\nfactory_version: '0.2.1'\n"
                    "fingerprints: {}\n---\n# G1\n")
        sh(dest, "git", "add", "-A")
        sh(dest, "git", "commit", "-qm", "simulate approved G1")
        status_before = rd(st_path)
        g1_before = rd(os.path.join(dest, "gates", "G1.md"))
        gates = os.path.join(self.factory, "foundation/quality-gates/gates.yaml")
        orig = rd(gates)
        try:
            self.commit_factory("foundation/quality-gates/gates.yaml", orig.replace(
                "  G2:\n", "    - {id: G1-99, type: manual, text: New test requirement}\n  G2:\n", 1), mode="w")
            self.commit_factory("tools/adb/README.md", "\nTooling note.\n")
            code, out = run("--factory", self.factory, "update", dest, "--dry-run", "--json")
            import json as _j
            res = _j.loads(out)
            self.assertGreaterEqual(res["classes"]["tooling"], 1)
            self.assertGreaterEqual(res["classes"]["requirement"], 1)
            imp = {i["phase"]: i for i in res["impact"]}
            self.assertEqual(sorted(imp), ["P1", "P2"])          # only approved phases covered by G1
            self.assertIn("G1 checklist changed", imp["P2"]["reason"])
            self.assertEqual(imp["P2"]["approved_under"], "0.2.1")
            kinds = {x["path"]: x["class"] for x in res["actions"]}
            self.assertEqual(kinds[".factory/tools/adb/README.md"], "tooling")
            self.assertEqual(kinds[".factory/foundation/quality-gates/gates.yaml"], "requirement")
            run("--factory", self.factory, "update", dest)
            lock = yl(os.path.join(dest, ".factory/manifest.yaml"))
            self.assertEqual(sorted(r["phase"] for r in lock["re_review_recommended"]), ["P1", "P2"])
            # approvals are never invalidated by an update
            self.assertEqual(rd(st_path), status_before)
            self.assertEqual(rd(os.path.join(dest, "gates", "G1.md")), g1_before)
            r = self.product_tool(dest, "status", ".")
            self.assertIn("re-review recommended: P2 (G1, approved under factory 0.2.1)", r.stdout)
        finally:
            self.commit_factory("foundation/quality-gates/gates.yaml", orig, mode="w")

    def test_new_registers_approver_name(self):
        code, out, dest = self.new("kappa-notes", "--approver-name", "Hau Tran")
        self.assertEqual(code, 0, out)
        self.assertEqual(yl(os.path.join(dest, ".factory/product.yaml"))["product"]["approver"], "Hau Tran")
        code, out = run("--factory", self.factory, "new", os.path.join(self.products, "lambda"), "--name", "Lambda",
                        "--approver-name", "claude")
        self.assertEqual(code, 2)
        self.assertFalse(os.path.exists(os.path.join(self.products, "lambda")))

    def test_design_system_guard_review_and_approval(self):
        fac = os.path.join(self.tmp, "ds-factory")
        sh(self.tmp, "git", "clone", "-q", self.factory, fac)
        sh(fac, "git", "config", "--local", "user.name", "Factory Test")
        sh(fac, "git", "config", "--local", "user.email", "factory-test@example.invalid")
        v01 = os.path.join(fac, "foundation/design-system/review/ds-review-v0.1.md")
        v01_sha = fc.sha256_file(v01)
        code, out = run("--factory", fac, "ds-status", "--json")
        self.assertIn('"distributable": true', out)
        prim = os.path.join(fac, "foundation/design-system/tokens/primitives.json")
        with open(prim, "a") as f:
            f.write("\n")
        sh(fac, "git", "commit", "-qam", "DS change")
        dest = os.path.join(self.products, "mu")
        code, out = run("--factory", fac, "new", dest, "--name", "Mu")
        self.assertEqual(code, 2)
        self.assertIn("no review record covers the change", out)
        self.assertFalse(os.path.exists(dest))
        self.assertEqual(run("--factory", fac, "ds-review", "--version", "0.1")[0], 2)   # not newer
        code, out = run("--factory", fac, "ds-review", "--version", "0.2")
        self.assertEqual(code, 0, out)
        rec = os.path.join(fac, "foundation/design-system/review/ds-review-v0.2.md")
        fm = yaml.safe_load(rd(rec).split("---")[1])
        self.assertEqual(fm["status"], "pending")
        self.assertEqual(fm["fingerprints"]["foundation/design-system/tokens/primitives.json"], fc.sha256_file(prim))
        self.assertEqual(run("--factory", fac, "ds-review", "--version", "0.2")[0], 2)   # exists
        sh(fac, "git", "add", "-A"); sh(fac, "git", "commit", "-qm", "DS review pending")
        code, out = run("--factory", fac, "new", dest, "--name", "Mu")
        self.assertEqual(code, 2)
        self.assertIn("pending human approval", out)
        code, out = run("--factory", fac, "ds-approve", "--version", "0.2", "--decision", "approved",
                        "--approver", "claude", "--statement", "ok")
        self.assertEqual(code, 2)
        code, out = run("--factory", fac, "ds-approve", "--version", "0.2", "--decision", "approved",
                        "--approver", "Hau Tran", "--statement", "Approve DS 0.2")
        self.assertEqual(code, 0, out)
        sh(fac, "git", "commit", "-qam", "DS 0.2 approved")
        code, out = run("--factory", fac, "new", dest, "--name", "Mu")
        self.assertEqual(code, 0, out)
        self.assertEqual(fc.sha256_file(v01), v01_sha)                 # approved v0.1 record untouched

    # feedback / doctor ---------------------------------------------------------
    def test_feedback_and_doctor(self):
        code, out, dest = self.new("theta-notes")
        code, out = run("--factory", self.factory, "feedback", "--title", "Gate text unclear", "--body", "x",
                        "--product", dest, "--category", "gap")
        self.assertEqual(code, 0, out)
        fb = os.path.join(self.factory, "feedback", "FB-001.md")
        self.assertIn("product: theta-notes", rd(fb))
        os.remove(fb)
        code, out = run("--factory", self.factory, "doctor", dest)
        self.assertIn("product version", out)
        self.assertIn("product check", out)


if __name__ == "__main__":
    unittest.main()
