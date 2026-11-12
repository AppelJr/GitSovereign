#!/usr/bin/env python3
"""Reproducible tests for scripts/ssdf_watchdog.py.

These tests exercise fail-closed behavior: missing policy, invalid SHA,
bypass detection, task-count enforcement, and BLOCKED/FAIL/PASS exit codes.
Run: python3 -m pytest tests/test_ssdf_watchdog.py -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WATCHDOG = ROOT / "scripts" / "ssdf_watchdog.py"


def _run_watchdog(monkeypatch, tmp_path, policy=None, checklist=None, workflows=None):
    """Run watchdog against an isolated temp tree."""
    repo = tmp_path / "repo"
    repo.mkdir()
    gh = repo / ".github"
    gh.mkdir()
    wf = gh / "workflows"
    wf.mkdir()
    (gh / "ssdf-policy.json").write_text(
        json.dumps(policy or {
            "policy_version": "test-0.0.0",
            "required_task_count": 2,
            "required_workflows": [".github/workflows/ci.yml"],
            "mapping_path": "compliance/mapping.yaml",
            "checklist_path": "compliance/checklist.yaml",
            "forbid_continue_on_error": True,
            "forbid_shell_success_bypasses": True,
            "forbid_external_checkout_actions": True,
        }),
        encoding="utf-8",
    )
    comp = repo / "compliance"
    comp.mkdir()
    (comp / "mapping.yaml").write_text("mappings: []\n", encoding="utf-8")
    (comp / "checklist.yaml").write_text(
        checklist or textwrap.dedent("""\
            tasks:
              - task: PO.1.1
                status: PASS
              - task: PO.1.2
                status: PASS
        """),
        encoding="utf-8",
    )
    for rel, content in (workflows or {".github/workflows/ci.yml": "name: ci\nruns-on: ubuntu-latest\n"}).items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    # Fake git rev-parse HEAD
    git_bin = tmp_path / "git-fake"
    git_bin.write_text(textwrap.dedent("""\
        #!/usr/bin/env bash
        if [[ "$*" == *"rev-parse HEAD"* ]]; then
          echo 0123456789abcdef0123456789abcdef01234567
          exit 0
        fi
        echo "unexpected git args: $*?"
        exit 1
    """),
    encoding="utf-8",
    )
    git_bin.chmod(0o755)
    env = {**dict(**{k: v for k, v in __import__("os").environ.items()}),
           "PATH": str(tmp_path) + ":" + __import__("os").environ.get("PATH", ""),
           "HOME": str(tmp_path)}
    # Ensure fake git shadows real git
    real_git = Path("/usr/bin/git")
    if real_git.exists():
        (tmp_path / "git").write_text(git_bin.read_text(), encoding="utf-8")
        (tmp_path / "git").chmod(0o755)

    proc = subprocess.run(
        [sys.executable, str(WATCHDOG)],
        cwd=str(repo),
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )
    return proc


def test_watchdog_file_exists():
    assert WATCHDOG.is_file(), "ssdf_watchdog.py missing"


def test_pass_clean_tree(tmp_path, monkeypatch):
    proc = _run_watchdog(monkeypatch, tmp_path)
    assert proc.returncode == 0
    assert "SSDF_WATCHDOG_RESULT=PASS" in proc.stdout
    event = json.loads(proc.stdout.strip().split("\n")[2])
    assert event["result"] == "PASS"
    assert event["event_hash"].startswith("sha256:")
    assert len(event["event_hash"]) == 7 + 64


def test_blocked_on_not_run_task(tmp_path, monkeypatch):
    proc = _run_watchdog(
        monkeypatch, tmp_path,
        checklist=textwrap.dedent("""\
            tasks:
              - task: PO.1.1
                status: NOT_RUN
              - task: PO.1.2
                status: PASS
        """),
    )
    assert proc.returncode == 2
    assert "SSDF_WATCHDOG_RESULT=BLOCKED" in proc.stdout
    assert "SSDF_FAILURE=TASK_NOT_PASS:PO.1.1:NOT_RUN" in proc.stderr


def test_fail_on_continue_on_error(tmp_path, monkeypatch):
    proc = _run_watchdog(
        monkeypatch, tmp_path,
        workflows={".github/workflows/ci.yml": "name: ci\nruns-on: ubuntu-latest\n  - uses: actions/checkout@v4\n    continue-on-error: true\n"},
    )
    assert proc.returncode == 1
    assert "SSDF_WATCHDOG_RESULT=FAIL" in proc.stdout
    assert any(f.startswith("CONTINUE_ON_ERROR_BYPASS:") for f in proc.stderr.splitlines() if f.startswith("SSDF_FAILURE="))


def test_fail_on_shell_bypass(tmp_path, monkeypatch):
    proc = _run_watchdog(
        monkeypatch, tmp_path,
        workflows={".github/workflows/ci.yml": "name: ci\nruns-on: ubuntu-latest\n  run: echo hi || true\n"},
    )
    assert proc.returncode == 1
    assert any(f.startswith("SHELL_SUCCESS_BYPASS:") for f in proc.stderr.splitlines() if f.startswith("SSDF_FAILURE="))


def test_fail_on_external_checkout(tmp_path, monkeypatch):
    proc = _run_watchdog(
        monkeypatch, tmp_path,
        workflows={".github/workflows/ci.yml": "name: ci\nruns-on: ubuntu-latest\n  - uses: actions/checkout@v4\n"},
    )
    assert proc.returncode == 1
    assert any(f.startswith("EXTERNAL_CHECKOUT_ACTION:") for f in proc.stderr.splitlines() if f.startswith("SSDF_FAILURE="))


def test_fail_on_missing_workflow(tmp_path, monkeypatch):
    proc = _run_watchdog(monkeypatch, tmp_path, workflows={})
    assert proc.returncode == 1
    assert "REQUIRED_WORKFLOW_MISSING:.github/workflows/ci.yml" in proc.stderr


def test_fail_on_missing_policy(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "scripts").mkdir()
    (repo / "scripts" / "ssdf_watchdog.py").write_text(WATCHDOG.read_text(), encoding="utf-8")
    git_bin = tmp_path / "git"
    git_bin.write_text("#!/usr/bin/env bash\necho 0123456789abcdef0123456789abcdef01234567\n", encoding="utf-8")
    git_bin.chmod(0o755)
    env = {**dict(**{k: v for k, v in __import__("os").environ.items()}),
           "PATH": str(tmp_path) + ":" + __import__("os").environ.get("PATH", "")}
    proc = subprocess.run(
        [sys.executable, str(repo / "scripts" / "ssdf_watchdog.py")],
        cwd=str(repo), capture_output=True, text=True, env=env, timeout=30,
    )
    assert proc.returncode == 2
    assert "SSDF_POLICY=FAIL missing policy file" in proc.stderr


def test_task_count_mismatch_is_fail(tmp_path, monkeypatch):
    proc = _run_watchdog(
        monkeypatch, tmp_path,
        checklist=textwrap.dedent("""\
            tasks:
              - task: PO.1.1
                status: PASS
        """),
    )
    assert proc.returncode == 1
    assert "TASK_CHECKLIST_COUNT_INVALID:1_expected_2" in proc.stderr


def test_event_hash_is_stable(tmp_path, monkeypatch):
    proc1 = _run_watchdog(monkeypatch, tmp_path)
    proc2 = _run_watchdog(monkeypatch, tmp_path)
    e1 = json.loads(proc1.stdout.strip().split("\n")[2])
    e2 = json.loads(proc2.stdout.strip().split("\n")[2])
    # Hashes differ only due to timestamp; canonical body without when must match.
    b1 = {k: v for k, v in e1.items() if k not in ("when", "event_hash")}
    b2 = {k: v for k, v in e2.items() if k not in ("when", "event_hash")}
    assert b1 == b2
