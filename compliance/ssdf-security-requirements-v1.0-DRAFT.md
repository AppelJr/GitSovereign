# GitSovereign Security Requirements v1.0-DRAFT

**Status:** Draft requirements; not owner-approved or independently reviewed.
**Scope:** AppelJr/GitSovereign repository, CI, evidence ledger, dependency intake, and governed Git-operation adapter.
**Authority boundary:** This document defines requirements; it grants no execution, merge, deployment, or credential authority.

## Security objectives
1. Preserve human-owner authority and require operation-specific authorization for every Git mutation.
2. Keep identity, authentication, authorization, provenance, policy, capability, lease, execution, and retention distinct.
3. Default to read-only; deny Git mutation unless a task-bound, audience-bound, unexpired, replay-resistant authorization receipt is cryptographically verified.
4. Bind every authorized operation to repository, immutable commit, branch, permitted paths, operation, actor, expiry, and policy digest.
5. Prevent credentials, private keys, prompts, completions, and sensitive payloads from entering SCAR or ordinary logs.
6. Preserve evidence integrity, sequence, provenance, and failure states; do not equate a hash chain with a digital signature or independent SCAR anchoring.
7. Fail closed on missing, stale, malformed, conflicting, or unverifiable authorization and evidence.
8. Make dependencies and build inputs reproducible, inventoried, license-reviewed, and vulnerability-assessed.
9. Detect, triage, remediate, verify, and disclose vulnerabilities through an owner-approved operational process.
10. Keep deployment and release authorization separate from code acceptance and CI success.

## Required controls
- Least-privilege GitHub permissions and independently verified repository branch/ruleset settings.
- Protected default branch, required independent review, and required status checks.
- Native checkout of exact commit; pinned actions, dependencies, and toolchains where supported.
- Secret and unsafe-randomness scans with fail-closed error handling.
- Static analysis, unit/integration tests, dependency and license review, SBOM and provenance generation.
- Task-bound receipt verification, replay prevention, path confinement, and explicit mutation capabilities.
- Append-only evidence with authenticated producer identity and independent verification.
- Incident intake, risk assessment, remediation tracking, root-cause analysis, and recovery exercises.

## Acceptance criteria
A requirement is PASS only when an exact artifact, reproducible verification method, immutable run/commit reference, verifier identity, and timestamp are recorded. A document's existence alone is not implementation evidence. Owner approval, third-party attestations, independent review, endpoint state, and production operations must be evidenced by their actual authorities; they must not be inferred from CI.

## Residual state
This draft does not assert that the controls above are implemented. The SSDF checklist remains the status authority; unsupported items remain UNPROVEN, BLOCKED, or NOT_RUN.
