# SSDF v0.2 watchdog test plan

## v0.2 enforcement scope

- Explicit task FAIL produces overall FAIL (exit 1).
- BLOCKED, NOT_RUN, STALE, and UNPROVEN remain BLOCKED (exit 2) unless a higher-severity failure exists.
- Checklist, classification, and NIST mapping task-ID sets must match; checklist and classification statuses must agree. Mapping implementation status remains distinct from mapping coverage.
- PASS requires evidence records with repository-relative path and SHA-256 digest, a verifier, and a timezone-aware ISO-8601 timestamp.
- Calculated workflow/artifact hashes are not called verified until compared with the owner-approved baseline.
- Baseline approval requires OWNER_APPROVED metadata and an exact digest in protected Actions repository variable SSDF_APPROVED_BASELINE_SHA256. Missing approval is BLOCKED; pin mismatch or content drift is FAIL.
- Event hashing remains unkeyed SHA-256, not a signature or durable external SCAR anchor.

## Regression coverage

1. Parse task fields and hashed evidence.
2. Require timezone-aware timestamps.
3. Validate evidence path containment and content hash.
4. Reject unhashed legacy evidence for PASS.
5. Parse inline NIST mapping records.
6. Detect task-ID and classification-status divergence.
7. Keep pending baseline BLOCKED even if pinned.
8. Treat external pin mismatch as FAIL.
9. Verify explicit task FAIL returns exit 1.
8. Verify UNPROVEN plus pending baseline returns BLOCKED / exit 2.

## Local candidate execution

The branch contains eight regression tests. Exact committed-branch execution has not been independently observed in this session; treat CI validation as NOT RUN until GitHub Actions reports a run and result. Prior local candidate results do not substitute for testing these exact committed bytes.

## Owner action

The baseline remains CI_OBSERVED_PENDING_OWNER_APPROVAL. Do not configure the repository variable until the owner reviews and approves the expected hashes. The variable is an integrity pin, not a secret or credential.