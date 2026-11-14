# SSDF Watchdog v0.2 — verification and execution record

## Scope

This change hardens the existing SSDF enforcement path without changing the
42-task compliance assertions or promoting any task status.

- `scripts/ssdf_watchdog.py`: explicit FAIL severity, fail-closed BLOCKED
  semantics, repository-contained evidence paths, evidence SHA-256 verification,
  timezone-aware non-future timestamps, workflow inventory validation, policy
  path symlink rejection, and baseline comparison.
- Task registry integrity: checklist, classification, and NIST mapping IDs
  must agree; checklist and classification statuses must agree; classification
  summary counts must equal the actual task records.
- `.github/workflows/ssdf-enforcement.yml`: supplies the protected repository
  variable `SSDF_APPROVED_BASELINE_SHA256` to the watchdog. An absent variable
  leaves baseline verification BLOCKED.
- `compliance/ssdf-sha-baseline-v0.1.json`: refreshed observed candidate hashes;
  status remains `CI_OBSERVED_PENDING_OWNER_APPROVAL`.

## Regression coverage

The watchdog suite covers:
1. Checklist scalar parsing and classification field parsing.
2. Inline NIST mapping record parsing.
3. Duplicate task-ID rejection.
4. PASS evidence path containment and SHA-256 content verification.
5. Symlink evidence rejection.
6. Timezone-aware, non-future timestamp enforcement.
7. Rejection of legacy path-only evidence.
8. Pending baseline remains BLOCKED even with a matching digest pin.
9. OWNER_APPROVED baseline still requires the external digest pin.
10. External digest mismatch produces FAIL.
11. Explicit task FAIL produces overall FAIL / exit 1.
12. UNPROVEN task state produces BLOCKED / exit 2.
13. Mismatched task registries produce FAIL.
14. Live repository checklist/classification/mapping inventories contain the same 42 task IDs.
15. Classification summary count drift is rejected.
16. Policy path symlink components are rejected.
18. Malformed workflow inventories fail closed without raising an unhandled exception.

The CI run on commit `a56b76cfdd8c1721756129d764bad97dc25fcf91` executed the
first 14 tests successfully. The expanded tests and latest code changes require
a fresh branch CI run; do not infer a pass from the earlier run.

## Latest observed CI evidence

- Workflow: SSDF Enforcement
- Run ID: `43600500883`
- Job ID: `132464009889`
- Checked-out merge commit: `a56b76cfdd8c1721756129d764bad97dc25fcf91`
- Python syntax validation: PASS
- Watchdog tests: 14 passed, 0 failed
- Evidence-ledger tests: 11 passed, 0 failed
- Watchdog evaluation: BLOCKED, exit code 2
- Overall workflow: failure because the watchdog correctly returned BLOCKED

The 42 task statuses at that run were:
- PASS: 0
- FAIL: 0
- BLOCKED: 8
- NOT_RUN: 16
- STALE: 0
- UNPROVEN: 18

This is an honest compliance block, not a unit-test failure. No task may be
promoted to PASS without independently verifiable evidence, verifier identity,
and a timezone-aware verification timestamp.

## Baseline trust boundary

The baseline is still `CI_OBSERVED_PENDING_OWNER_APPROVAL`. It is not a trust
anchor. SHA-256 is an integrity digest, not a digital signature. Owner approval
requires review of the exact file contents, approval metadata, and the matching
protected Actions repository variable. No owner approval or repository
variable is created by this patch.

## Non-goals

- Do not change `main`.
- Do not turn BLOCKED into PASS or suppress the watchdog exit code.
- Do not claim that all 42 SSDF implementation tasks are complete.
- Do not claim the event hash is a signed or externally durable SCAR ledger.
