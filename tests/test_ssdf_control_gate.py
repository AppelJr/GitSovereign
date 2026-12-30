import json
import tempfile
import unittest
from pathlib import Path

from scripts.ssdf_control_gate import evaluate


class SSDFControlGateTests(unittest.TestCase):
    def make_repo(
        self, *, wire_all=True, contents_permission="read",
        unsafe_path=False, main_trigger=True
    ):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / "scripts").mkdir()
        (root / "compliance").mkdir()
        (root / "compliance" / "controls.md").write_text(
            "# SSDF controls\n\nDRAFT — documented controls are not deployed.\n",
            encoding="utf-8",
        )
        (root / "scripts" / "guard_a.sh").write_text("exit 0\n", encoding="utf-8")
        (root / "scripts" / "guard_b.sh").write_text("exit 0\n", encoding="utf-8")
        invocations = "          bash scripts/guard_a.sh\n"
        if wire_all:
            invocations += "          bash scripts/guard_b.sh\n"
        branches = '["main"]' if main_trigger else '["main/**"]'
        workflow = (
            "name: CI\n"
            "on:\n"
            "  pull_request:\n"
            f"    branches: {branches}\n"
            "  push:\n"
            f"    branches: {branches}\n"
            "permissions:\n"
            f"  contents: {contents_permission}\n"
            "jobs:\n"
            "  check:\n"
            "    steps:\n"
            "      - name: guards\n"
            "        run: |\n"
            + invocations
        )
        for name in ("ci.yml", "ssdf-enforcement.yml"):
            (root / ".github" / "workflows" / name).write_text(workflow, encoding="utf-8")
        policy = {
            "required_control_artifacts": [
                "../outside.md" if unsafe_path else "compliance/controls.md"
            ],
            "required_guard_scripts": ["scripts/guard_a.sh", "scripts/guard_b.sh"],
            "guard_workflows": [
                ".github/workflows/ci.yml",
                ".github/workflows/ssdf-enforcement.yml",
            ],
        }
        (root / ".github" / "ssdf-policy.json").write_text(json.dumps(policy), encoding="utf-8")
        return temp, root

    def test_accepts_complete_read_only_guard_wiring(self):
        temp, root = self.make_repo()
        try:
            event, code = evaluate(root)
            self.assertEqual(code, 0)
            self.assertEqual(event["result"], "PASS")
        finally:
            temp.cleanup()

    def test_rejects_guard_not_wired(self):
        temp, root = self.make_repo(wire_all=False)
        try:
            event, code = evaluate(root)
            self.assertEqual(code, 1)
            self.assertTrue(any(item.startswith("GUARD_NOT_WIRED:") for item in event["failures"]))
        finally:
            temp.cleanup()

    def test_rejects_unsafe_control_path(self):
        temp, root = self.make_repo(unsafe_path=True)
        try:
            event, code = evaluate(root)
            self.assertEqual(code, 1)
            self.assertTrue(any(item.startswith("CONTROL_ARTIFACT_MISSING_OR_UNSAFE:") for item in event["failures"]))
        finally:
            temp.cleanup()

    def test_rejects_non_read_only_workflow(self):
        temp, root = self.make_repo(contents_permission="write-all")
        try:
            event, code = evaluate(root)
            self.assertEqual(code, 1)
            self.assertTrue(any(item.startswith("WORKFLOW_CONTENTS_NOT_READ_ONLY:") for item in event["failures"]))
        finally:
            temp.cleanup()

    def test_rejects_ssdf_workflow_that_omits_main_branch_trigger(self):
        temp, root = self.make_repo(main_trigger=False)
        try:
            event, code = evaluate(root)
            self.assertEqual(code, 1)
            self.assertTrue(any(
                item.startswith("WORKFLOW_MAIN_BRANCH_TRIGGER_MISSING:")
                for item in event["failures"]
            ))
        finally:
            temp.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
