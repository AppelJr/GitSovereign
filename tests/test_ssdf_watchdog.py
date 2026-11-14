import hashlib, importlib.util, json, os, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT=Path(__file__).resolve().parents[1]/"scripts"/"ssdf_watchdog.py"
SPEC=importlib.util.spec_from_file_location("ssdf_watchdog",SCRIPT)
WATCHDOG=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(WATCHDOG)

class WatchdogV02Tests(unittest.TestCase):
    def test_task_parser_and_timezone(self):
        src='tasks:\n  - task: PO.1.1\n    status: PASS\n    evidence: [{"path":"proof","sha256":"'+"a"*64+'"}]\n    verified_by: "owner"\n    verified_at: "2026-11-12T19:00:00Z"\n'
        task=WATCHDOG.parse_tasks(src)[0]
        self.assertEqual(task["task"],"PO.1.1")
        self.assertEqual(task["evidence"][0]["path"],"proof")
        self.assertTrue(WATCHDOG.aware_timestamp(task["verified_at"]))
        self.assertFalse(WATCHDOG.aware_timestamp("2026-11-12T19:00:00"))
    def test_evidence_path_and_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/"proof").write_text("proof")
            old=WATCHDOG.ROOT; WATCHDOG.ROOT=root
            try:
                record={"task":"PO.1.1","evidence":[{"path":"proof","sha256":hashlib.sha256(b"proof").hexdigest()}],"verified_by":"owner","verified_at":"2026-11-12T19:00:00Z"}
                failures=[]; WATCHDOG.validate_pass_evidence(record,failures); self.assertEqual(failures,[])
                record["evidence"][0]["sha256"]="0"*64
                failures=[]; WATCHDOG.validate_pass_evidence(record,failures)
                self.assertTrue(any("HASH_MISMATCH" in x for x in failures))
                self.assertIsNone(WATCHDOG.safe_evidence_path("../outside"))
            finally: WATCHDOG.ROOT=old
    def test_rejects_unhashed_evidence(self):
        failures=[]; WATCHDOG.validate_pass_evidence({"task":"PO.1.1","evidence":["proof"],"verified_by":"owner","verified_at":"2026-11-12T19:00:00Z"},failures)
        self.assertIn("TASK_PASS_EVIDENCE_RECORD_INVALID:PO.1.1",failures)
    def test_mapping_and_registry_consistency(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"map.yaml"; p.write_text("mappings:\n  - {task: PO.1.1, implementation_status: NOT_RUN}\n")
            failures=[]; mapping=WATCHDOG.registry(p,"implementation_status","MAPPING",failures)
            self.assertEqual(mapping["PO.1.1"]["status"],"NOT_RUN")
        failures=[]; WATCHDOG.cross_check({"PO.1.1":{"status":"PASS"}},{"PO.1.1":{"status":"UNPROVEN"}},{"PO.1.1":{"status":"NOT_RUN"}},failures)
        self.assertIn("TASK_CLASSIFICATION_STATUS_MISMATCH:PO.1.1",failures)
    def test_pending_baseline_never_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"baseline.json"; p.write_text('{"status":"CI_OBSERVED_PENDING_OWNER_APPROVAL"}')
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            with patch.dict(os.environ,{"SSDF_APPROVED_BASELINE_SHA256":pin}):
                status=WATCHDOG.verify_baseline(p,{"baseline_approval_env":"SSDF_APPROVED_BASELINE_SHA256"},{},{},[],[])
            self.assertEqual(status,"BLOCKED")
    def test_pin_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"baseline.json"; p.write_text('{"status":"OWNER_APPROVED","approval":{"approved_by":"owner","approved_at":"2026-11-12T19:00:00Z","approval_reference":"PR#9"}}')
            failures=[]
            with patch.dict(os.environ,{"SSDF_APPROVED_BASELINE_SHA256":"0"*64}):
                status=WATCHDOG.verify_baseline(p,{"baseline_approval_env":"SSDF_APPROVED_BASELINE_SHA256"},{},{},failures,[])
            self.assertEqual(status,"FAIL")
            self.assertIn("BASELINE_EXTERNAL_OWNER_PIN_MISMATCH",failures)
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
    def test_explicit_fail_is_fail_exit_one(self):
        temp,root=self.fixture("FAIL")
        try:
            event,code=WATCHDOG.evaluate(root); self.assertEqual((event["result"],code),("FAIL",1))
            self.assertIn("TASK_EXPLICIT_FAIL:PO.1.1",event["failures"])
        finally: temp.cleanup()
    def test_unproven_is_blocked_exit_two(self):
        temp,root=self.fixture("UNPROVEN")
        try:
            event,code=WATCHDOG.evaluate(root); self.assertEqual((event["result"],code),("BLOCKED",2))
        finally: temp.cleanup()

if __name__=="__main__": unittest.main(verbosity=2)
