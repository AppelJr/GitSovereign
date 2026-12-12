import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ssdf_watchdog.py"
SPEC = importlib.util.spec_from_file_location("ssdf_watchdog", SCRIPT)
WATCHDOG = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WATCHDOG)


class ParseTasksTests(unittest.TestCase):
    def test_parses_all_task_fields(self):
        source = '''tasks:\n  - task: PO.1.1\n    status: PASS\n    evidence: ["README.md"]\n    verified_by: "reviewer"\n    verified_at: "2026-11-12T19:00:00Z"\n'''
        tasks = WATCHDOG.parse_tasks(source)
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["task"], "PO.1.1")
        self.assertEqual(tasks[0]["status"], "PASS")
        self.assertEqual(tasks[0]["evidence"], ["README.md"])
        self.assertEqual(tasks[0]["verified_by"], '"reviewer"')

    def test_checklist_cannot_promote_task_beyond_classification(self):
        tasks = WATCHDOG.parse_tasks("""  - task: PS.3.2
    status: PASS
""")
        classifications = WATCHDOG.parse_classifications("""  - task: PS.3.2
    classification: NOT_RUN
""")
        failures = []
        WATCHDOG.validate_classifications(tasks, classifications, failures)
        self.assertIn("TASK_CLASSIFICATION_MISMATCH:PS.3.2:PASS:NOT_RUN", failures)

    def test_classification_inventory_must_match_checklist(self):
        tasks = WATCHDOG.parse_tasks("""  - task: PS.3.2
    status: NOT_RUN
""")
        failures = []
        WATCHDOG.validate_classifications(tasks, [], failures)
        self.assertIn("TASK_CLASSIFICATION_INVENTORY_MISMATCH", failures)

    def test_duplicate_classification_ids_are_rejected_even_when_values_conflict(self):
        tasks = WATCHDOG.parse_tasks("""  - task: PS.3.2
    status: PASS
""")
        classifications = WATCHDOG.parse_classifications("""  - task: PS.3.2
    classification: PASS
  - task: PS.3.2
    classification: NOT_RUN
""")
        failures = []
        WATCHDOG.validate_classifications(tasks, classifications, failures)
        self.assertIn("TASK_CLASSIFICATION_DUPLICATE_ID", failures)

    def test_duplicate_identical_classifications_are_also_rejected(self):
        tasks = WATCHDOG.parse_tasks("""  - task: PS.3.2
    status: NOT_RUN
""")
        classifications = WATCHDOG.parse_classifications("""  - task: PS.3.2
    classification: NOT_RUN
  - task: PS.3.2
    classification: NOT_RUN
""")
        failures = []
        WATCHDOG.validate_classifications(tasks, classifications, failures)
        self.assertIn("TASK_CLASSIFICATION_DUPLICATE_ID", failures)

    def test_rejects_pass_without_evidence_verifier_and_timestamp(self):
        failures = []
        WATCHDOG._validate_pass_evidence({
            "task": "PO.1.1", "evidence": [], "verified_by": "null", "verified_at": "null"
        }, failures)
        self.assertIn("TASK_PASS_EVIDENCE_EMPTY:PO.1.1", failures)
        self.assertIn("TASK_PASS_VERIFIER_MISSING:PO.1.1", failures)
        self.assertIn("TASK_PASS_TIMESTAMP_MISSING:PO.1.1", failures)

    def test_rejects_path_traversal_and_missing_evidence(self):
        self.assertIsNone(WATCHDOG._safe_evidence_path("../outside.txt"))
        self.assertIsNone(WATCHDOG._safe_evidence_path("missing-evidence.txt"))

    def test_validates_timestamp_format(self):
        failures = []
        WATCHDOG._validate_pass_evidence({
            "task": "PO.1.1", "evidence": ["README.md"],
            "verified_by": '"reviewer"', "verified_at": '"not-a-date"'
        }, failures)
        self.assertIn("TASK_PASS_TIMESTAMP_INVALID:PO.1.1", failures)


if __name__ == "__main__":
    unittest.main()
