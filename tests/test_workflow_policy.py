import importlib
import importlib.util
import os
from html import escape
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
AUTHOR = "html-explainer"
AUDIT = "explainer-verify"
CHECKS = (
    "claims_audited_against_truth",
    "simulation_math_parity",
    "analogies_and_limits_tagged",
    "repaired_and_revalidated",
)


class WorkflowPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        configured = os.environ.get("MXPLAIN_PACKAGED_ROOT")
        if configured:
            cls.package = Path(configured)
        else:
            scratch = tempfile.TemporaryDirectory()
            cls.addClassCleanup(scratch.cleanup)
            cls.package = Path(scratch.name)
            prefix = "release/mxplain/"
            with ZipFile(ROOT / "mxplain.mp") as archive:
                for entry in archive.namelist():
                    if not entry.startswith(prefix) or entry.endswith("/"):
                        continue
                    relative = Path(entry[len(prefix):])
                    if relative.parts[0] not in {"capabilities", "prompts", "scripts", "mukade", "muro"} and relative.name not in {
                        "ROUTER.md", "delivery.json", "entries.json", "sources.json",
                    }:
                        continue
                    if relative.parts[0] in {"mukade", "muro"} and relative.suffix not in {".py", ".json"}:
                        continue
                    target = cls.package / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(entry))

        name = "mxplain_test_mukade"
        runtime = "mukade" if (cls.package / "mukade").is_dir() else "muro"
        module_file = cls.package / runtime / "__init__.py"
        spec = importlib.util.spec_from_file_location(name, module_file)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        cls.runtime = importlib.import_module(f"{name}.runtime")
        cls.simulate = importlib.import_module(f"{name}.simulate")

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        home = Path(scratch.name)
        env = patch.dict(os.environ, {"MUKADE_STATE_HOME": str(home / "state")})
        env.start()
        self.addCleanup(env.stop)
        self.project = home / "workspace"
        self.project.mkdir()
        self.coordinator = self.runtime.Coordinator(self.package, self.project, migrate_legacy=False)
        self.html = self.project / "explainer.html"
        shutil.copyfile(ROOT / "examples" / "transformer-attention.html", self.html)

    def classification(self, *steps):
        task = "Produce or audit an HTML explainer."
        catalog = self.coordinator.propose(task, stack=set())
        selections = []
        for step in steps:
            capability = step.split("#", 1)[0]
            if capability == AUTHOR:
                intent = "mxplain.explain-concept"
                judgement = {
                    "needs": [{
                        "requires": "codebase-explainer",
                        "applies": False,
                        "reason": "The example covers a concept.",
                    }],
                }
            else:
                intent = "mxplain.verify-explainer"
                judgement = {}
            selections.append({
                "capability": capability,
                "intent": intent,
                "reason": "The request includes this stage.",
                **judgement,
                **({"step_id": step} if step != capability else {}),
            })
        return {
            **catalog["context"],
            "status": "selected",
            "selections": selections,
            "reason": "The requested stages are in scope.",
            "questions": [],
        }

    def start(self, *steps, new=False):
        decision = self.classification(*steps)
        task = decision["task"]
        plan = self.coordinator.propose(task, classification=decision, stack=set(), new=new)
        self.assertEqual("confirm", plan["mode"])
        return self.coordinator.confirm(task, plan["plan"], classification=decision, stack=set())

    def author(self, step, path):
        return self.coordinator.step_atomic(
            {
                "outputs": {"explainer_html": {"html_path": str(path)}},
                "checks": [
                    {"name": name, "status": "pass", "evidence": "Regression fixture"}
                    for name in step["checks"]
                ],
            },
            step["map_id"],
            step["step_id"],
        )

    def audit(self, step, path, verdict="PASS", **statuses):
        checks = [
            {"name": name, "status": statuses.get(name, "pass"), "evidence": "Regression fixture"}
            for name in CHECKS
        ]
        return self.coordinator.step_atomic(
            {
                "outputs": {"verification_ledger": {"html_path": str(path), "verdict": verdict}},
                "checks": checks,
            },
            step["map_id"],
            step["step_id"],
        )

    def test_authoring_requires_a_following_audit_in_router_and_simulator(self):
        for choices in ((AUTHOR,), (AUDIT, AUTHOR), (f"{AUTHOR}#1", f"{AUTHOR}#2", AUDIT)):
            with self.subTest(choices=choices):
                decision = self.classification(*choices)
                task = decision["task"]
                with self.assertRaisesRegex(ValueError, "explainer-verify"):
                    self.coordinator.propose(task, classification=decision, stack=set())
                context = self.simulate.prepare(self.package, task, [])["context"]
                result = self.simulate.check(self.package, context, decision)
                self.assertFalse(result["valid"])
                self.assertIn("explainer-verify", " ".join(result["errors"]))

    def test_structured_author_output_requires_an_existing_valid_document(self):
        author = self.start(AUTHOR, AUDIT)
        missing = self.project / "missing.html"
        with self.assertRaisesRegex(ValueError, "nonempty local HTML"):
            self.author(author, missing)
        missing.write_text("", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "nonempty local HTML"):
            self.author(author, missing)
        missing.write_text("<h1>Incomplete example</h1>", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "HTML validation failed"):
            self.author(author, missing)
        self.assertEqual(AUTHOR, self.coordinator.resume()["step_id"])

    def test_audit_cannot_target_a_different_file_with_the_same_content(self):
        audit = self.author(self.start(AUTHOR, AUDIT), self.html)
        other = self.project / "different.html"
        shutil.copyfile(self.html, other)
        with self.assertRaisesRegex(ValueError, "must match the generated explainer"):
            self.audit(audit, other)
        completed = self.audit(audit, self.html)
        self.assertEqual("completed", completed["mode"])

    def test_failed_or_untested_audit_cannot_advance_and_can_be_retried(self):
        audit = self.author(self.start(AUTHOR, AUDIT), self.html)
        attempted = [
            {"claims_audited_against_truth": "not-tested"},
            {"repaired_and_revalidated": "fail"},
            {"verdict": "NEEDS SOURCE"},
        ]
        for verdicts in attempted:
            with self.subTest(verdicts=verdicts):
                blocked = self.audit(audit, self.html, **verdicts)
                self.assertEqual("blocked", blocked["mode"])
                self.assertEqual(AUDIT, blocked["step_id"])
                self.assertEqual(AUDIT, self.coordinator.resume()["step_id"])
                with self.assertRaisesRegex(ValueError, "pending step"):
                    self.coordinator.complete(audit["map_id"])
        self.assertEqual("completed", self.audit(audit, self.html, verdict="PASS WITH FIXES")["mode"])
        self.assertEqual("step", self.start(AUTHOR, AUDIT, new=True)["mode"])

    def test_existing_audit_blocks_following_author_until_evidence_passes(self):
        audit = self.start(f"{AUDIT}#1", AUTHOR, f"{AUDIT}#2")
        blocked = self.audit(audit, self.html, verdict="NEEDS SOURCE")
        self.assertEqual("blocked", blocked["mode"])
        self.assertEqual(f"{AUDIT}#1", self.coordinator.resume()["step_id"])
        author = self.audit(audit, self.html)
        self.assertEqual(AUTHOR, author["step_id"])
        generated = self.project / "new.html"
        shutil.copyfile(self.html, generated)
        final = self.author(author, generated)
        with self.assertRaisesRegex(ValueError, "must match the generated explainer"):
            self.audit(final, self.html)
        self.assertEqual("completed", self.audit(final, generated)["mode"])

    def test_audit_only_requires_atomic_handoff_and_rejects_stale_attestation(self):
        audit = self.start(AUDIT)
        ledger = {"html_path": str(self.html), "verdict": "PASS"}
        with self.assertRaisesRegex(ValueError, "step action"):
            self.coordinator.record({"verification_ledger": ledger}, audit["map_id"], AUDIT)
        with self.assertRaisesRegex(ValueError, "active MXplain map"):
            self.coordinator.record_direct({"verification_ledger": ledger}, AUDIT)
        completed = self.audit(audit, self.html)
        self.assertEqual("completed", completed["mode"])
        with self.assertRaisesRegex(ValueError, "completed step"):
            self.coordinator.record_check(
                {"name": CHECKS[0], "status": "not-tested", "evidence": "Stale change"},
                audit["map_id"],
                AUDIT,
            )
        with self.html.open("a", encoding="utf-8") as file:
            file.write("\n<!-- Changed after audit. -->\n")
        with self.assertRaisesRegex(ValueError, "artifact_attestation"):
            self.coordinator.complete(audit["map_id"])

    def test_only_a_page_that_passed_in_a_browser_is_not_opened_again(self):
        workflow = importlib.import_module("mxplain_test_mukade.mxplain_workflow")
        validator = self.project / workflow._VALIDATOR
        validator.parent.mkdir(parents=True)
        validator.write_text(
            "def validate_file(path):\n"
            "    page = path.read_text(encoding='utf-8')\n"
            "    with open(path.with_suffix('.log'), 'a') as log:\n"
            "        log.write('x')\n"
            "    browser = None if 'no browser' in page else {'controls_used': 1}\n"
            "    return {'ok': 'broken' not in page, 'errors': ['broken'], 'stats': {'browser': browser}}\n",
            encoding="utf-8",
        )
        for page, runs in (("passed", 1), ("no browser", 2), ("broken", 2)):
            with self.subTest(page=page):
                path = self.project / f"{page}.html"
                path.write_text(f"{page} {self.project}", encoding="utf-8")
                for _ in range(2):
                    try:
                        workflow.verify_document(path, self.project)
                    except ValueError as exc:
                        self.assertIn("broken", str(exc))
                self.assertEqual("x" * runs, path.with_suffix(".log").read_text())

    def test_audit_denies_an_embed_without_the_browser_qa_contract(self):
        csp = (
            "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
            "img-src data: blob:; media-src data: blob:; font-src data:; connect-src 'none'; "
            "object-src 'none'; base-uri 'none'; form-action 'none'"
        )
        child = (
            '<!doctype html><html lang="en"><head><meta http-equiv="Content-Security-Policy" '
            f'content="{csp}"></head><body>Offline animation</body></html>'
        )
        frame = f'<iframe title="Simulation" sandbox="allow-scripts" srcdoc="{escape(child, quote=True)}"></iframe>'
        host = self.html.read_text(encoding="utf-8").replace("</main>", frame + "</main>", 1)
        self.html.write_text(host, encoding="utf-8")
        audit = self.author(self.start(AUTHOR, AUDIT), self.html)
        with self.assertRaisesRegex(ValueError, "requires the supported Visualize wrapper"):
            self.audit(audit, self.html)
        self.assertEqual(AUDIT, self.coordinator.resume()["step_id"])
