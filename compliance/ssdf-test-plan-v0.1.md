# SSDF v0.1 targeted security test plan

## Scope

This plan covers the two executable components changed in remediation commit
`e88740f40a214c8fd6be74c44ba7d5a8e8b29a9a`:

- `backend/evidence/ledger.js`: canonical JSON, SHA-256 chaining, append validation,
  private file permissions, lock handling, tamper detection, and incomplete-record rejection.
- `scripts/ssdf_watchdog.py`: task parsing, PASS evidence requirements, path traversal
  rejection, and verification timestamp validation.
- `scripts/check_no_secrets.sh`: first-party source/configuration pattern scanning with explicit vendor exclusion because the pinned upstream test suite contains intentional password test vectors.
- `tests/test_check_no_secrets.sh`: clean-tree, known-pattern detection, dependency-directory exclusion, vendor-directory exclusion, and scanner execution-error regression cases.

This is not a repository-wide security test plan or a complete secret-detection assurance. The Git-Sovereign adapter remains
explicitly BLOCKED in the repository documentation; no adapter implementation is
claimed or tested here.

## Test cases

### Evidence ledger

1. Canonical JSON recursively sorts object keys.
2. Reject unsupported and circular JSON values.
3. Create a private ledger and append a hash-chained event.
4. Append subsequent events with sequence and previous-hash linkage.
5. Reject caller overrides of reserved chain fields.
6. Detect tampered record content and refuse subsequent append.
7. Detect broken previous-hash linkage.
8. Reject incomplete trailing records.
9. Reject symlink ledger paths.
10. Return newest records first and validate the chain.
11. Refuse append when a lock already exists.

### Secret scanner

1. A clean fixture exits zero and reports the clean result.
2. A known credential-pattern fixture exits nonzero.
3. `node_modules` and pinned `vendor` source are excluded from this heuristic scan.
4. An invalid scan root produces a scanner error and exit code 2.

### SSDF watchdog

1. Parse task ID, status, evidence, verifier, and timestamp fields.
2. Reject PASS without evidence, verifier, and timestamp.
3. Reject path traversal and missing evidence references.
4. Reject malformed verification timestamps.

## Execution record

- GitHub Actions workflow: SSDF Enforcement
- Run ID: `43292687243`
- Commit: `e88740f40a214c8fd6be74c44ba7d5a8e8b29a9a`
- Runtime: Node.js `v24.22.2`; Python 3 (runner; exact version not captured in the job log)
- Watchdog unit tests: 4 passed, 0 failed
- Evidence ledger unit tests: 11 passed, 0 failed
- Python syntax validation: passed
- Node.js syntax validation: passed

## Result and limitations

The targeted tests passed. The final SSDF enforcement evaluation returned
`BLOCKED` because all 42 checklist tasks remain non-PASS. This is intentional:
the tests validate the two targeted components but do not establish organization-wide
SSDF implementation, owner authorization, third-party attestations, endpoint hardening,
vulnerability response operations, or full adapter implementation.

No task is promoted to PASS by this test plan. The checklist remains fail-closed.
