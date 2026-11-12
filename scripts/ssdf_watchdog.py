#!/usr/bin/env python3
"""Fail-closed SSDF policy watchdog for Git-Sovereign.

Emits a SCAR-compatible JSON evidence event to stdout. This is not a durable
SCAR ledger, does not sign records, and has no repository mutation authority.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / ".github" / "ssdf-policy.json"
TASK_RE = re.compile(r"^\s*- task:\s*([A-Z]{2}\.\d+\.\d+)\s*$", re.MULTILINE)
STATUS_RE = re.compile(r"^\s+status:\s*(PASS|FAIL|BLOCKED|NOT_RUN|STALE|UNPROVEN)\s*$", re.MULTILINE)


def main() -> int:
    failures: list[str] = []
    checks: list[dict] = []
    if not POLICY_PATH.is_file():
        print("SSDF_POLICY=FAIL missing policy file", file=sys.stderr)
        return 2

    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    version = policy.get("policy_version")
    if not isinstance(version, str) or not version:
        failures.append("POLICY_VERSION_MISSING")

    head = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
    ).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", head):
        failures.append("FULL_COMMIT_SHA_INVALID")

    workflow_dir = ROOT / ".github" / "workflows"
    workflow_hashes: dict[str, str] = {}
    for relative in policy.get("required_workflows", []):
        path = ROOT / relative
        if not path.is_file():
            failures.append("REQUIRED_WORKFLOW_MISSING:" + relative)
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        workflow_hashes[relative] = digest
        checks.append({"check": "required_workflow_sha256", "status": "PASS", "path": relative, "sha256": digest})

    if workflow_dir.is_dir():
        workflow_files = sorted(workflow_dir.glob("*.yml")) + sorted(workflow_dir.glob("*.yaml"))
        for path in workflow_files:
            rel = path.relative_to(ROOT).as_posix()
            content = path.read_text(encoding="utf-8")
            if re.search(r"(?im)^\s*continue-on-error\s*:\s*true\s*(?:#.*)?$", content):
                failures.append("CONTINUE_ON_ERROR_BYPASS:" + rel)
            if re.search(r"(?m)\|\|\s*(?:true|:)(?:\s|$)", content):
                failures.append("SHELL_SUCCESS_BYPASS:" + rel)
            if re.search(r"(?im)^\s*uses\s*:\s*actions/checkout(?:@|\s|$)", content):
                failures.append("EXTERNAL_CHECKOUT_ACTION:" + rel)
    else:
        failures.append("WORKFLOW_DIRECTORY_MISSING")

    mapping_path = ROOT / policy["mapping_path"]
    checklist_path = ROOT / policy["checklist_path"]
    for label, path in (("mapping", mapping_path), ("checklist", checklist_path)):
        if not path.is_file():
            failures.append(label.upper() + "_FILE_MISSING")
        else:
            checks.append({"check": label + "_present_sha256", "status": "PASS", "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})

    task_ids: list[str] = []
    task_statuses: list[str] = []
    if checklist_path.is_file():
        source = checklist_path.read_text(encoding="utf-8")
        task_ids = TASK_RE.findall(source)
        task_statuses = STATUS_RE.findall(source)
        expected = int(policy.get("required_task_count", 42))
        if len(task_ids) != expected or len(set(task_ids)) != expected:
            failures.append(f"TASK_CHECKLIST_COUNT_INVALID:{len(task_ids)}_expected_{expected}")
        if len(task_statuses) != expected:
            failures.append(f"TASK_STATUS_COUNT_INVALID:{len(task_statuses)}_expected_{expected}")
        for i, status in enumerate(task_statuses):
            if status != "PASS":
                task = task_ids[i] if i < len(task_ids) else f"index-{i}"
                failures.append(f"TASK_NOT_PASS:{task}:{status}")

    structural_failures = [f for f in failures if not f.startswith("TASK_NOT_PASS:")]
    result = "FAIL" if structural_failures else ("BLOCKED" if failures else "PASS")
    event = {
        "schema": "scar-compatible-event/v1",
        "event_type": "SSDF_POLICY_WATCHDOG",
        "policy_version": version,
        "who": os.environ.get("GITHUB_ACTOR", "local-operator"),
        "what": "evaluate_ssdf_enforcement",
        "when": datetime.now(timezone.utc).isoformat(),
        "where": os.environ.get("GITHUB_REPOSITORY", "local") + "@" + head,
        "why": "fail-closed SSDF 1.1 enforcement",
        "how": "scripts/ssdf_watchdog.py",
        "authorization": "read-only CI evaluation; no mutation authority",
        "memory_loaded": False,
        "network_accessed": bool(os.environ.get("GITHUB_ACTIONS")),
        "files_changed": [],
        "result": result,
        "workflow_sha256": workflow_hashes,
        "checks": checks,
        "failures": failures,
    }
    canonical = json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    event["event_hash"] = "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    print("SSDF_POLICY_VERSION=" + str(version))
    print("SSDF_WATCHDOG_RESULT=" + result)
    print(json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    for failure in failures:
        print("SSDF_FAILURE=" + failure, file=sys.stderr)
    return 0 if result == "PASS" else (2 if result == "BLOCKED" else 1)


if __name__ == "__main__":
    raise SystemExit(main())
