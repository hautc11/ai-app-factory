"""Tests for the phase-workflow commands of factory.py: init, preflight, postflight, gatecheck, status,
and the skill-registry checks of check-foundation.

Run: .venv/bin/python -m unittest discover -s tools/validation/tests -v
"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import factory as fx  # noqa: E402

REGISTRY = """
version: 1
required_sections: [Purpose, Steps]
skills:
  app-init:
    phase: P0
    step: 1
    final: true
    produces:
      - {path: 00-intake/product-brief.md, columns: {Value: '.+'}}
      - {path: 00-intake/authorization.md, columns: {'Authorized (yes/no)': 'yes|no'}}
  app-discover:
    phase: P1
    step: 1
    final: false
    produces:
      - {path: 01-discovery/evidence.yaml, key: evidence}
      - {path: 01-discovery/evidence/}
  app-analyze:
    phase: P1
    step: 2
    final: true
    requires:
      - {path: 01-discovery/evidence.yaml, key: evidence}
    produces:
      - {path: 01-discovery/screens.yaml, key: screens}
      - {path: 01-discovery/discovery-report.md}
"""


def quiet(fn, *a, **kw):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **kw)


def fill_cells(path, value):
    """Fill every empty cell of every Markdown table row (not header/separator) with `value`."""
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f.read().splitlines():
            if line.startswith("|") and not re.match(r"^\|[\s:|-]+\|$", line):
                while re.search(r"\|\s*\|", line):
                    line = re.sub(r"\|\s*\|", f"| {value} |", line, count=1)
            out.append(line)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def set_states(ws, **states):
    p = os.path.join(ws, "status.yaml")
    doc = fx.load_data(p)
    for k, v in states.items():
        doc["phases"][k] = {"state": v}
    with open(p, "w", encoding="utf-8") as f:
        fx.yaml.safe_dump(doc, f, sort_keys=False)


def gate_record(ws, fnd, gate, status="pending", rows=None, body_extra=""):
    prod = fx.Product(ws, fnd, fx.Report())
    fps = "\n".join(f"  {rel}: {{sha256: {fx.sha256_path(os.path.join(ws, rel))}, "
                    f"version: {json.dumps(fx.artifact_version(os.path.join(ws, rel)))}}}"
                    for rel in prod.gate_scope(gate))
    items = fnd.gates["common"] + fnd.gates["gates"][gate]
    rows = rows if rows is not None else [f"| {i['id']} | {i['type']} | {i['text']} | pass | ok |" for i in items]
    decided = "approver: Tester\ndecided_at: 2026-01-01\n" if status != "pending" else ""
    text = (f"---\ngate: {gate}\nstatus: {status}\nprepared_by: claude-code\nprepared_at: 2026-01-01\n"
            f"commit: abc123\n{decided}fingerprints:\n{fps}\n---\n# {gate}\n\n## Checklist\n"
            "| ID | Type | Check | Result (pass/fail/n.a.) | Evidence |\n|---|---|---|---|---|\n"
            + "\n".join(rows) + f"\n\n## Validator output\n0 errors.\n\n## Self-review\nNo risks.\n{body_extra}")
    with open(os.path.join(ws, "gates", f"{gate}.md"), "w", encoding="utf-8") as f:
        f.write(text)


class PhaseWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="phase-wf-")
        self.skills = os.path.join(self.tmp, "skills")
        os.makedirs(self.skills)
        with open(os.path.join(self.skills, "phase-skills.yaml"), "w") as f:
            f.write(REGISTRY)
        self.fnd = fx.Foundation(skills=self.skills)
        self.products = os.path.join(self.tmp, "products")
        os.makedirs(self.products)
        self.ws = os.path.join(self.products, "demo-notes")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_cmd(self, fn, *args):
        rep = fx.Report()
        fn(self.fnd, *args, rep)
        return rep

    def init(self):
        quiet(fx.cmd_init, self.fnd, "demo-notes", "Demo Notes", self.products)

    def complete_p0(self):
        fill_cells(os.path.join(self.ws, "00-intake/product-brief.md"), "pass")
        fill_cells(os.path.join(self.ws, "00-intake/authorization.md"), "no")

    def approve_g0(self):
        self.complete_p0()
        gate_record(self.ws, self.fnd, "G0", status="approved")
        set_states(self.ws, P0="approved")

    # init ------------------------------------------------------------------
    def test_init_creates_filled_workspace_and_never_overwrites(self):
        self.init()
        self.assertTrue(os.path.isfile(os.path.join(self.ws, "status.yaml")))
        self.assertFalse(os.path.exists(os.path.join(self.ws, "README.md")))
        for dp, _, fs in os.walk(self.ws):
            for fn in fs:
                if fn.endswith((".md", ".yaml", ".json")) and fn != "_template.md":
                    with open(os.path.join(dp, fn), encoding="utf-8") as f:
                        text = f.read()
                    for ph in fx.PLACEHOLDERS:
                        self.assertNotIn(ph, text, f"{fn} keeps {ph}")
        rep = fx.Report()
        fx.Product(self.ws, self.fnd, rep).run()
        self.assertEqual(rep.errors, [])
        with self.assertRaises(SystemExit):
            quiet(fx.cmd_init, self.fnd, "demo-notes", "Again", self.products)
        with self.assertRaises(SystemExit):
            quiet(fx.cmd_init, self.fnd, "Bad_Slug", "X", self.products)

    # preflight -------------------------------------------------------------
    def test_preflight_init_on_missing_workspace_is_ok(self):
        rep = self.run_cmd(fx.cmd_preflight, self.ws, "app-init")
        self.assertEqual(rep.errors, [])

    def test_preflight_blocks_unapproved_dependency(self):
        self.init()
        rep = self.run_cmd(fx.cmd_preflight, self.ws, "app-discover")
        self.assertTrue(any("dependency P0" in i["message"] for i in rep.errors), rep.items)

    def test_preflight_step2_needs_phase_in_progress_and_required_outputs(self):
        self.init()
        self.approve_g0()
        rep = self.run_cmd(fx.cmd_preflight, self.ws, "app-analyze")
        self.assertTrue(any("P1 is not_started" in i["message"] for i in rep.errors), rep.items)
        set_states(self.ws, P1="in_progress")
        rep = self.run_cmd(fx.cmd_preflight, self.ws, "app-analyze")
        self.assertTrue(any("'evidence' is empty" in i["message"] for i in rep.errors), rep.items)

    def test_preflight_passes_after_g0_approval(self):
        self.init()
        self.approve_g0()
        rep = self.run_cmd(fx.cmd_preflight, self.ws, "app-discover")
        self.assertEqual(rep.errors, [], rep.items)

    def test_preflight_blocks_phase_in_review_and_approved(self):
        self.init()
        self.complete_p0()
        gate_record(self.ws, self.fnd, "G0")
        set_states(self.ws, P0="in_review")
        rep = self.run_cmd(fx.cmd_preflight, self.ws, "app-init")
        self.assertTrue(any("awaiting the human decision" in i["message"] for i in rep.errors), rep.items)

    def test_preflight_blocks_tampered_approved_input(self):
        self.init()
        self.approve_g0()
        with open(os.path.join(self.ws, "00-intake/product-brief.md"), "a") as f:
            f.write("edit\n")
        rep = self.run_cmd(fx.cmd_preflight, self.ws, "app-discover")
        self.assertIn("APPROVAL", rep.codes("error"))

    # postflight ------------------------------------------------------------
    def test_postflight_rejects_unfilled_template(self):
        self.init()
        rep = self.run_cmd(fx.cmd_postflight, self.ws, "app-init")
        msgs = " ".join(i["message"] for i in rep.errors)
        self.assertIn("'Value'", msgs)
        self.assertIn("'Authorized (yes/no)'", msgs)
        self.assertIn("'Result (pass/fail/n.a.)'", msgs)

    def test_postflight_reports_self_review_fail(self):
        self.init()
        fill_cells(os.path.join(self.ws, "00-intake/product-brief.md"), "fail")
        fill_cells(os.path.join(self.ws, "00-intake/authorization.md"), "no")
        rep = self.run_cmd(fx.cmd_postflight, self.ws, "app-init")
        self.assertTrue(any("self-review reports fail" in i["message"] for i in rep.errors), rep.items)

    def test_postflight_passes_when_filled(self):
        self.init()
        self.complete_p0()
        rep = self.run_cmd(fx.cmd_postflight, self.ws, "app-init")
        self.assertEqual(rep.errors, [], rep.items)

    def test_postflight_nonfinal_requires_items(self):
        self.init()
        self.approve_g0()
        set_states(self.ws, P1="in_progress")
        rep = self.run_cmd(fx.cmd_postflight, self.ws, "app-discover")
        msgs = " ".join(i["message"] for i in rep.errors)
        self.assertIn("'evidence' is empty", msgs)
        self.assertIn("directory has no files", msgs)

    # gatecheck -------------------------------------------------------------
    def test_gatecheck_valid_then_tampered(self):
        self.init()
        self.complete_p0()
        gate_record(self.ws, self.fnd, "G0")
        rep = self.run_cmd(fx.cmd_gatecheck, self.ws, "G0")
        self.assertEqual(rep.errors, [], rep.items)
        with open(os.path.join(self.ws, "00-intake/authorization.md"), "a") as f:
            f.write("late edit\n")
        rep = self.run_cmd(fx.cmd_gatecheck, self.ws, "G0")
        self.assertTrue(any("outdated" in i["message"] for i in rep.errors), rep.items)

    def test_gatecheck_incomplete_checklist_and_decided_status(self):
        self.init()
        self.complete_p0()
        gate_record(self.ws, self.fnd, "G0", rows=["| GX-01 | auto | x | pass | ok |", "| GX-02 | auto | x |  | ok |"])
        rep = self.run_cmd(fx.cmd_gatecheck, self.ws, "G0")
        msgs = " ".join(i["message"] for i in rep.errors)
        self.assertIn("G0-01 missing", msgs)
        self.assertIn("GX-02: result", msgs)
        gate_record(self.ws, self.fnd, "G0", status="approved")
        rep = self.run_cmd(fx.cmd_gatecheck, self.ws, "G0")
        self.assertTrue(any("only a human decides" in i["message"] for i in rep.errors))

    # status ----------------------------------------------------------------
    def test_next_step(self):
        self.init()
        prod = fx.Product(self.ws, self.fnd, fx.Report()); prod.run()
        self.assertIn("/app-init", fx.next_step(self.fnd, prod))
        self.complete_p0()
        gate_record(self.ws, self.fnd, "G0")
        set_states(self.ws, P0="in_review")
        prod = fx.Product(self.ws, self.fnd, fx.Report()); prod.run()
        self.assertIn("human decision on G0", fx.next_step(self.fnd, prod))
        gate_record(self.ws, self.fnd, "G0", status="approved")
        set_states(self.ws, P0="approved")
        prod = fx.Product(self.ws, self.fnd, fx.Report()); prod.run()
        self.assertIn("/app-discover", fx.next_step(self.fnd, prod))
        set_states(self.ws, P1="in_progress")
        prod = fx.Product(self.ws, self.fnd, fx.Report()); prod.run()
        self.assertIn("/app-discover", fx.next_step(self.fnd, prod))


class SkillRegistryTest(unittest.TestCase):
    """check-foundation's registry checks, on a generated full registry."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="skills-reg-")
        base = fx.Foundation()
        self.reg = {"version": 1, "required_sections": ["Purpose", "Steps"], "skills": {}}
        for pid in base.order:
            name = f"s-{pid.lower()}"
            self.reg["skills"][name] = {"phase": pid, "step": 1, "final": True,
                                        "produces": [{"path": a["path"]} for a in base.phases[pid]["outputs"]]}
            self.skill_md(name)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def skill_md(self, name, dmi="true", sections=("Purpose", "Steps")):
        os.makedirs(os.path.join(self.tmp, name), exist_ok=True)
        body = "".join(f"## {s}\nx\n" for s in sections)
        with open(os.path.join(self.tmp, name, "SKILL.md"), "w") as f:
            f.write(f"---\nname: {name}\ndescription: d\ndisable-model-invocation: {dmi}\n---\n{body}"
                    f"Run factory.py preflight --skill {name}\n")

    def check(self):
        with open(os.path.join(self.tmp, "phase-skills.yaml"), "w") as f:
            fx.yaml.safe_dump(self.reg, f)
        rep = fx.Report()
        fx.check_skills(fx.Foundation(skills=self.tmp), rep)
        return rep

    def test_valid_registry(self):
        self.assertEqual(self.check().errors, [])

    def test_detects_registry_and_skill_defects(self):
        self.reg["skills"]["s-p3"]["final"] = False
        self.reg["skills"]["s-p2"]["produces"].append({"path": "04-architecture/backlog.yaml"})
        self.reg["skills"]["s-p4"]["produces"] = self.reg["skills"]["s-p4"]["produces"][:1]
        self.skill_md("s-p5", dmi="false")
        self.skill_md("s-p6", sections=("Purpose",))
        msgs = " ".join(i["message"] for i in self.check().errors)
        self.assertIn("P3 needs exactly one final skill", msgs)
        self.assertIn("not an output of P2", msgs)
        self.assertIn("produced by none of its skills", msgs)
        self.assertIn("disable-model-invocation must be true", msgs)
        self.assertIn("section '## Steps' missing", msgs)

    def test_installed_registry_is_consistent(self):
        fnd = fx.Foundation()
        if fnd.skills is None:
            self.skipTest("no .claude/skills/phase-skills.yaml installed")
        rep = fx.Report()
        fx.check_skills(fnd, rep)
        self.assertEqual(rep.errors, [], rep.items)


class ApprovalReviewNextTest(unittest.TestCase):
    """approve (human decision recording), REVIEW gate rule and next_action, on a registry with reviewers."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="approve-")
        self.skills = os.path.join(self.tmp, "skills")
        os.makedirs(self.skills)
        reg = REGISTRY.replace("  app-init:\n", "  app-init:\n    reviewer: intake-reviewer\n") \
                      .replace("  app-discover:\n", "  app-discover:\n    reviewer: discovery-reviewer\n")
        with open(os.path.join(self.skills, "phase-skills.yaml"), "w") as f:
            f.write(reg)
        self.fnd = fx.Foundation(skills=self.skills)
        self.products = os.path.join(self.tmp, "products")
        os.makedirs(self.products)
        self.ws = os.path.join(self.products, "demo-notes")
        quiet(fx.cmd_init, self.fnd, "demo-notes", "Demo Notes", self.products)
        fill_cells(os.path.join(self.ws, "00-intake/product-brief.md"), "pass")
        fill_cells(os.path.join(self.ws, "00-intake/authorization.md"), "no")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def review(self, skill, phase, verdict="pass", n=1):
        os.makedirs(os.path.join(self.ws, "reviews"), exist_ok=True)
        with open(os.path.join(self.ws, "reviews", f"{skill}-{n:02d}.md"), "w") as f:
            f.write(fx.review_record("demo-notes", skill, phase, "r", verdict, 1 if verdict == "fail" else 0))

    def prepare_g0(self):
        gate_record(self.ws, self.fnd, "G0")
        set_states(self.ws, P0="in_review")

    def approve(self, **kw):
        args = dict(gate="G0", cr=None, decision="approved", approver="Hau Tran", statement="Approve G0",
                    conditions=[], date=None)
        args.update(kw)
        return quiet(fx.cmd_approve, self.fnd, self.ws, args.pop("gate"), args.pop("cr"), args.pop("decision"),
                     args.pop("approver"), args.pop("statement"), args.pop("conditions"), args.pop("date"))

    def check(self):
        rep = fx.Report()
        fx.Product(self.ws, self.fnd, rep).run()
        return rep

    def test_gatecheck_requires_passing_review(self):
        self.prepare_g0()
        rep = fx.Report(); fx.cmd_gatecheck(self.fnd, self.ws, "G0", rep)
        self.assertTrue(any(i["code"] == "REVIEW" and "app-init" in i["message"] for i in rep.errors), rep.items)
        self.review("app-init", "P0", "fail")
        rep = fx.Report(); fx.cmd_gatecheck(self.fnd, self.ws, "G0", rep)
        self.assertTrue(any("is fail" in i["message"] for i in rep.errors), rep.items)
        self.review("app-init", "P0", "pass", n=2)
        rep = fx.Report(); fx.cmd_gatecheck(self.fnd, self.ws, "G0", rep)
        self.assertEqual(rep.errors, [], rep.items)

    def test_approve_records_only_a_named_human_decision(self):
        self.prepare_g0()
        self.review("app-init", "P0")
        self.assertEqual(self.approve(approver="claude-code"), 1)
        self.assertEqual(self.approve(approver=""), 1)
        self.assertEqual(self.approve(statement=" "), 1)
        self.assertEqual(self.approve(decision="ok"), 1)
        self.assertEqual(self.approve(decision="approved_with_conditions"), 1)   # conditions required
        fm, _ = fx.split_frontmatter(os.path.join(self.ws, "gates/G0.md"))
        self.assertEqual(fm["status"], "pending")                              # nothing recorded by refusals
        self.assertEqual(self.approve(), 0)
        fm, body = fx.split_frontmatter(os.path.join(self.ws, "gates/G0.md"))
        self.assertEqual((fm["status"], fm["approver"]), ("approved", "Hau Tran"))
        self.assertIn("> Approve G0", body)
        self.assertEqual(fx.load_data(os.path.join(self.ws, "status.yaml"))["phases"]["P0"]["state"], "approved")
        self.assertEqual(self.check().errors, [])
        self.assertEqual(self.approve(), 1)                                    # no longer pending

    def test_approve_refuses_stale_fingerprints_and_missing_review(self):
        self.prepare_g0()
        self.assertEqual(self.approve(), 1)                                    # no review yet
        self.review("app-init", "P0")
        with open(os.path.join(self.ws, "00-intake/product-brief.md"), "a") as f:
            f.write("late edit\n")
        self.assertEqual(self.approve(), 1)
        fm, _ = fx.split_frontmatter(os.path.join(self.ws, "gates/G0.md"))
        self.assertEqual(fm["status"], "pending")

    def test_reject_and_conditions(self):
        self.prepare_g0()
        self.review("app-init", "P0")
        self.assertEqual(self.approve(decision="rejected", statement="Rejected: scope unclear"), 0)
        self.assertEqual(fx.load_data(os.path.join(self.ws, "status.yaml"))["phases"]["P0"]["state"], "rejected")
        prod = fx.Product(self.ws, self.fnd, fx.Report()); prod.run()
        n = fx.next_action(self.fnd, prod)
        self.assertEqual((n["action"], n["skill"]), ("run_skill", "app-init"))

    def test_cr_decision(self):
        with open(os.path.join(self.ws, "changes", "CR-001.md"), "w") as f:
            f.write("---\nid: CR-001\ntitle: t\nstatus: pending\nraised_by: claude-code\nraised_at: 2026-01-01\n"
                    "affects_ids: []\naffects_artifacts: [00-intake/product-brief.md]\n---\n# CR\n")
        prod = fx.Product(self.ws, self.fnd, fx.Report()); prod.run()
        self.assertEqual(fx.next_action(self.fnd, prod)["action"], "human_decision")
        self.assertEqual(self.approve(gate=None, cr="CR-001", decision="approved_with_conditions"), 1)
        self.assertEqual(self.approve(gate=None, cr="CR-001", statement="Approve CR-001"), 0)
        fm, _ = fx.split_frontmatter(os.path.join(self.ws, "changes/CR-001.md"))
        self.assertEqual((fm["status"], fm["approver"]), ("approved", "Hau Tran"))

    def test_next_action_sequence(self):
        prod = fx.Product(self.ws, self.fnd, fx.Report()); prod.run()
        n = fx.next_action(self.fnd, prod)
        self.assertEqual((n["action"], n["skill"]), ("run_skill", "app-init"))
        self.assertIn("no independent review", n["reason"])                   # outputs filled, review missing
        self.prepare_g0()
        self.review("app-init", "P0")
        prod = fx.Product(self.ws, self.fnd, fx.Report()); prod.run()
        n = fx.next_action(self.fnd, prod)
        self.assertEqual((n["action"], n["gate"]), ("human_decision", "G0"))
        self.assertTrue(n["blockers"][0].startswith("/app-approve G0"))
        self.approve()
        prod = fx.Product(self.ws, self.fnd, fx.Report()); prod.run()
        n = fx.next_action(self.fnd, prod)
        self.assertEqual((n["action"], n["skill"], n["phase"]), ("run_skill", "app-discover", "P1"))
        # an unauthorized edit of the approved brief blocks everything
        with open(os.path.join(self.ws, "00-intake/product-brief.md"), "a") as f:
            f.write("edit\n")
        rep = fx.Report(); prod = fx.Product(self.ws, self.fnd, rep); prod.run()
        self.assertEqual(fx.next_action(self.fnd, prod, rep)["action"], "blocked")


def dump(ws, rel, extra):
    p = os.path.join(ws, rel)
    doc = fx.load_data(p)
    doc.update(extra)
    with open(p, "w", encoding="utf-8") as f:
        fx.yaml.safe_dump(doc, f, sort_keys=False)


class ChangeAndTasksTest(unittest.TestCase):
    """CR lifecycle (create → pending → approve → apply → stale → re-prepare; reject → no change) and
    task-by-task P5 progression, on the installed product-template registry (with reviewers)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cr-")
        self.fnd = fx.Foundation()
        self.ws = os.path.join(self.tmp, "demo-notes")
        quiet(fx.cmd_init, self.fnd, "demo-notes", "Demo Notes", self.tmp)
        ws = self.ws
        fill_cells(os.path.join(ws, "00-intake/product-brief.md"), "pass")
        fill_cells(os.path.join(ws, "00-intake/authorization.md"), "no")
        ev = {"id": "EV-001", "type": "adb_screenshot", "description": "x", "file": None, "captured_at": "2026-01-01",
              "captured_by": "t", "device": "emu", "app_version": "1.0", "redacted": True}
        dump(ws, "01-discovery/evidence.yaml", {"evidence": [ev]})
        sup = {"basis": "observed", "confidence": "high", "evidence": ["EV-001"]}
        dump(ws, "01-discovery/screens.yaml", {"screens": [dict(sup, id="S-001", name="Home", purpose="p", scope="in_scope",
                                                            states=[dict(sup, id="ST-001", name="empty")])], "navigation": []})
        dump(ws, "02-spec/spec.yaml", {
            "features": [dict(sup, id="F-001", title="t", goal="g", priority="must", scope="in_scope", screens=["S-001"],
                              offline={"strategy": "local"})],
            "flows": [dict(sup, id="FL-001", title="t", scope="in_scope", features=["F-001"],
                           steps=[{"screen": "S-001", "state": "ST-001", "action": "a"}])],
            "rules": [dict(sup, id="BR-001", statement="Totals round down", scope="in_scope", features=["F-001"])],
            "entities": [], "nfrs": []})
        set_states(ws, P0="approved", P1="complete", P2="approved")
        for g in ("G0", "G1"):
            gate_record(ws, self.fnd, g, status="approved")
        fx.write_reviews(ws, self.fnd, "demo-notes", ("P1", "P2"))
        self.assertEqual(self.check().errors, [])

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def check(self):
        rep = fx.Report()
        fx.Product(self.ws, self.fnd, rep).run()
        return rep

    def nxt(self):
        rep = fx.Report()
        prod = fx.Product(self.ws, self.fnd, rep)
        prod.run()
        return fx.next_action(self.fnd, prod, rep)

    def cr_new(self, **kw):
        return quiet(fx.cmd_cr_new, self.fnd, self.ws, kw.get("title", "Round totals up"),
                     "Totals round up instead of down", "Reference rounds up (EV-001)", kw.get("ids", ["BR-001"]), [])

    def approve_cr(self, cr, decision):
        return quiet(fx.cmd_approve, self.fnd, self.ws, None, cr, decision, "Hau Tran", f"{decision} {cr}", [], None)

    def spec_sha(self):
        return fx.sha256_file(os.path.join(self.ws, "02-spec/spec.yaml"))

    def test_impact_traces_downstream(self):
        imp = fx.cmd_cr_impact(self.fnd, self.ws, ["F-001"], [])
        self.assertTrue({"F-001", "FL-001", "BR-001"} <= set(imp["ids"]))
        self.assertIn("02-spec/spec.yaml", imp["approved_artifacts"])
        self.assertEqual(imp["stale_gates"], ["G1"])
        self.assertEqual(imp["stale_phases"], ["P2"])

    def test_create_approve_apply_stale_reprepare(self):
        self.assertEqual(quiet(fx.cmd_cr_new, self.fnd, self.ws, "t", "c", "r", ["F-999"], []), 1)   # unknown ID
        self.assertEqual(self.cr_new(), 0)
        fm, body = fx.split_frontmatter(os.path.join(self.ws, "changes/CR-001.md"))
        self.assertEqual((fm["status"], fm["approver"]), ("pending", None))
        self.assertIn("02-spec/spec.yaml", fm["affects_artifacts"])
        self.assertIn("| Gates that become stale | G1 |", body)
        self.assertEqual(self.check().errors, [])
        n = self.nxt()
        self.assertEqual(n["action"], "human_decision")
        self.assertIn("/app-approve CR-001", n["blockers"][0])
        self.assertEqual(self.approve_cr("CR-001", "approved"), 0)
        n = self.nxt()
        self.assertEqual((n["action"], n["cr"]), ("apply_cr", "CR-001"))
        # applying before editing, or without a version bump, is refused
        self.assertEqual(quiet(fx.cmd_cr_applied, self.fnd, self.ws, "CR-001"), 1)
        spec = os.path.join(self.ws, "02-spec/spec.yaml")
        doc = fx.load_data(spec)
        doc["rules"][0]["statement"] = "Totals round up"
        with open(spec, "w") as f:
            fx.yaml.safe_dump(doc, f, sort_keys=False)
        self.assertIn("VERSION", self.check().codes("error"))
        self.assertEqual(quiet(fx.cmd_cr_applied, self.fnd, self.ws, "CR-001"), 1)
        doc["meta"]["version"] = 2
        doc["meta"]["status"] = "draft"
        with open(spec, "w") as f:
            fx.yaml.safe_dump(doc, f, sort_keys=False)
        self.assertEqual(quiet(fx.cmd_cr_applied, self.fnd, self.ws, "CR-001"), 0)
        fm, body = fx.split_frontmatter(os.path.join(self.ws, "changes/CR-001.md"))
        self.assertEqual(fm["status"], "applied")
        self.assertIn("`02-spec/spec.yaml` → version 2", body)
        phases = fx.load_data(os.path.join(self.ws, "status.yaml"))["phases"]
        self.assertEqual((phases["P1"]["state"], phases["P2"]["state"]), ("complete", "stale"))
        self.assertEqual(self.check().errors, [])
        n = self.nxt()
        self.assertEqual((n["action"], n["skill"], n["phase"]), ("run_skill", "app-spec", "P2"))
        # re-prepare G1 through the gate flow, then the human approves again
        gate_record(self.ws, self.fnd, "G1")
        set_states(self.ws, P2="in_review")
        rep = fx.Report(); fx.cmd_gatecheck(self.fnd, self.ws, "G1", rep)
        self.assertEqual(rep.errors, [], rep.items)
        self.assertEqual(self.nxt()["action"], "human_decision")
        self.assertEqual(quiet(fx.cmd_approve, self.fnd, self.ws, "G1", None, "approved", "Hau Tran", "Approve", [], None), 0)
        self.assertEqual(self.check().errors, [])
        n = self.nxt()
        self.assertEqual((n["action"], n["skill"]), ("run_skill", "app-design"))

    def test_rejected_cr_changes_nothing(self):
        before, nxt_before = self.spec_sha(), self.nxt()
        self.assertEqual(self.cr_new(), 0)
        self.assertEqual(self.approve_cr("CR-001", "rejected"), 0)
        fm, _ = fx.split_frontmatter(os.path.join(self.ws, "changes/CR-001.md"))
        self.assertEqual(fm["status"], "rejected")
        self.assertEqual(self.spec_sha(), before)
        self.assertEqual(quiet(fx.cmd_cr_applied, self.fnd, self.ws, "CR-001"), 1)
        n = self.nxt()
        self.assertEqual((n["action"], n["skill"]), (nxt_before["action"], nxt_before["skill"]))
        self.assertEqual(self.check().errors, [])

    def test_implement_one_task_at_a_time(self):
        ws = self.ws
        dump(ws, "03-design/design-map.yaml", {"figma_file": None, "entries": [{"screen": "S-001", "state": "ST-001"}]})
        tasks = [{"id": "T-001", "title": "a", "implements": ["F-001", "FL-001", "BR-001"], "tests": ["TC-001"]},
                 {"id": "T-002", "title": "b", "implements": ["F-001"], "depends_on": ["T-003"]},
                 {"id": "T-003", "title": "c", "implements": ["F-001"], "depends_on": ["T-001"]}]
        dump(ws, "04-architecture/backlog.yaml", {"tasks": tasks})
        dump(ws, "04-architecture/test-plan.yaml", {"test_cases": [{"id": "TC-001", "title": "t", "verifies": ["F-001", "FL-001", "BR-001"],
                                                                    "level": "unit", "steps": ["s"], "expected": "e", "automated": True}]})
        set_states(ws, P3="approved", P4="approved")
        for g in ("G2", "G3"):
            gate_record(ws, self.fnd, g, status="approved")
        fx.write_reviews(ws, self.fnd, "demo-notes", ("P3", "P4"))
        self.assertEqual(self.check().errors, [])
        n = self.nxt()
        self.assertEqual((n["skill"], n["task"]), ("app-implement", "T-001"))     # P5 start
        os.makedirs(os.path.join(ws, "app"))
        with open(os.path.join(ws, "app", "build.gradle.kts"), "w") as f:
            f.write("// app\n")
        set_states(ws, P5="in_progress")

        def statuses(**kw):
            dump(ws, "05-implementation/task-status.yaml",
                 {"tasks": [{"id": i, "status": kw.get(i.replace("-", "_"), "todo")} for i in ("T-001", "T-002", "T-003")]})
        statuses()
        self.assertEqual(self.nxt()["task"], "T-001")
        statuses(T_001="done")
        n = self.nxt()
        self.assertEqual((n["action"], n["task"]), ("run_skill", "T-003"))        # T-002 waits for T-003
        statuses(T_001="done", T_002="in_progress")
        self.assertEqual(self.nxt()["task"], "T-002")                             # resume in_progress first
        statuses(T_001="done", T_003="blocked")
        n = self.nxt()
        self.assertEqual(n["action"], "blocked")
        self.assertTrue(any("T-003 is blocked" in b for b in n["blockers"]))
        statuses(T_001="done", T_002="done", T_003="done")
        n = self.nxt()                                                            # completion run: review missing
        self.assertEqual((n["skill"], n["task"]), ("app-implement", None))
        self.assertIn("no independent review", n["reason"])
        fx.write_reviews(ws, self.fnd, "demo-notes", ("P5",))
        n = self.nxt()
        self.assertIn("finish /app-implement", n["reason"])


if __name__ == "__main__":
    unittest.main()
