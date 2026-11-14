import hashlib, importlib.util, json, os, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT=Path(__file__).resolve().parents[1]/"scripts"/"ssdf_watchdog.py"
SPEC=importlib.util.spec_from_file_location("ssdf_watchdog",SCRIPT)
WATCHDOG=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(WATCHDOG)

class WatchdogV02Tests(unittest.TestCase):
    def test_parse_hashed_evidence_and_timezone(self):
        source='tasks:\n  - task: PO.1.1\n    status: PASS\n    evidence: [{"path":"proof.txt","sha256":"'+"a"*64+'"}]\n    verified_by: "owner"\n    verified_at: "2026-11-12T19:00:00Z"\n'
        task=WATCHDOG.parse_tasks(source)[0]
        self.assertEqual(task["evidence"][0]["path"],"proof.txt")
        self.assertTrue(WATCHDOG.aware_timestamp(task["verified_at"]))
        self.assertFalse(WATCHDOG.aware_timestamp("2026-11-12T19:00:00"))
    def test_evidence_hash_and_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/"proof.txt").write_text("proof")
            old=WATCHDOG.ROOT; WATCHDOG.ROOT=root
            try:
                record={"task":"PO.1.1","evidence":[{"path":"proof.txt","sha256":hashlib.sha256(b"proof").hexdigest()}],"verified_by":"owner","verified_at":"2026-11-12T19:00:00Z"}
                failures=[]; WATCHDOG.validate_pass_evidence(record,failures); self.assertEqual(failures,[])
                record["evidence"][0]["sha256"]="0"*64
                failures=[]; WATCHDOG.validate_pass_evidence(record,failures)
                self.assertTrue(any("HASH_MISMATCH" in x for x in failures))
                self.assertIsNone(WATCHDOG.safe_evidence_path("../outside"))
            finally: WATCHDOG.ROOT=old
    def test_legacy_evidence_cannot_support_pass(self):
        failures=[]; WATCHDOG.validate_pass_evidence({"task":"PO.1.1","evidence":["proof.txt"],"verified_by":"owner","verified_at":"2026-11-12T19:00:00Z"},failures)
        self.assertIn("TASK_PASS_EVIDENCE_RECORD_INVALID:PO.1.1",failures)
    def test_inline_mapping_registry_and_status_consistency(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"map.yaml"; p.write_text("mappings:\n  - {task: PO.1.1, implementation_status: NOT_RUN}\n")
            failures=[]; mapping=WATCHDOG.registry(p,"implementation_status","MAPPING",failures)
            self.assertEqual(mapping["PO.1.1"]["status"],"NOT_RUN")
        failures=[]; WATCHDOG.cross_check({"PO.1.1":{"status":"PASS"}},{"PO.1.1":{"status":"UNPROVEN"}},{"PO.1.1":{"status":"NOT_RUN"}},failures)
        self.assertIn("TASK_CLASSIFICATION_STATUS_MISMATCH:PO.1.1",failures)
    def test_pending_baseline_stays_blocked_even_when_pinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"baseline.json"; p.write_text('{"status":"CI_OBSERVED_PENDING_OWNER_APPROVAL"}')
            pin=hashlib.sha256(p.read_bytes()).hexdigest(); failures=[]; checks=[]
            with patch.dict(os.environ,{"SSDF_APPROVED_BASELINE_SHA256":pin}):
                status=WATCHDOG.verify_baseline(p,{"baseline_approval_env":"SSDF_APPROVED_BASELINE_SHA256"},{},{},failures,checks)
            self.assertEqual(status,"BLOCKED"); self.assertIn("BASELINE_NOT_OWNER_APPROVED",failures)
    def test_external_pin_mismatch_is_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"baseline.json"; p.write_text('{"status":"OWNER_APPROVED","approval":{"approved_by":"owner","approved_at":"2026-11-12T19:00:00Z","approval_reference":"PR#9"}}')
            failures=[]; checks=[]
            with patch.dict(os.environ,{"SSDF_APPROVED_BASELINE_SHA256":"0"*64}):
                status=WATCHDOG.verify_baseline(p,{"baseline_approval_env":"SSDF_APPROVED_BASELINE_SHA256"},{},{},failures,checks)
            self.assertEqual(status,"FAIL")
    def fixture(self,status):
        temp=tempfile.TemporaryDirectory(); root=Path(temp.name)
        (root/".github"/"workflows").mkdir(parents=True); (root/"compliance").mkdir()
        (root/".github"/"workflows"/"check.yml").write_text("name: check\n")
        (root/"compliance"/"checklist.yaml").write_text(f"tasks:\n  - task: PO.1.1\n    status: {status}\n    evidence: []\n    verified_by: null\n    verified_at: null\n")
        (root/"compliance"/"classification.yaml").write_text(f"tasks:\n  - task: PO.1.1\n    classification: {status}\n")
        (root/"compliance"/"mapping.yaml").write_text("mappings:\n  - {task: PO.1.1, implementation_status: NOT_RUN}\n")
        (root/"compliance"/"baseline.json").write_text('{"status":"CI_OBSERVED_PENDING_OWNER_APPROVAL"}')
        policy={"policy_version":"0.2.0-DRAFT","required_task_count":1,"required_workflows":[".github/workflows/check.yml"],
          "checklist_path":"compliance/checklist.yaml","classification_path":"compliance/classification.yaml",
          "mapping_path":"compliance/mapping.yaml","baseline_path":"compliance/baseline.json",
          "baseline_approval_env":"SSDF_APPROVED_BASELINE_SHA256"}
        (root/".github"/"ssdf-policy.json").write_text(json.dumps(policy))
        subprocess.run(["git","init","-q",str(root)],check=True)
        subprocess.run(["git","-C",str(root),"-c","user.name=Test","-c","user.email=test@example.invalid","add","."],check=True)
        subprocess.run(["git","-C",str(root),"-c","user.name=Test","-c","user.email=test@example.invalid","commit","-qm","fixture"],check=True)
        return temp,root
    def test_explicit_fail_returns_fail_exit_one(self):
        temp,root=self.fixture("FAIL")
        try:
            event,code=WATCHDOG.evaluate(root); self.assertEqual((event["result"],code),("FAIL",1))
            self.assertIn("TASK_EXPLICIT_FAIL:PO.1.1",event["failures"])
        finally: temp.cleanup()
    def test_unproven_and_pending_baseline_return_blocked_exit_two(self):
        temp,root=self.fixture("UNPROVEN")
        try:
            event,code=WATCHDOG.evaluate(root); self.assertEqual((event["result"],code),("BLOCKED",2))
            self.assertIn("BASELINE_NOT_OWNER_APPROVED",event["failures"])
        finally: temp.cleanup()

if __name__=="__main__": unittest.main(verbosity=2)
