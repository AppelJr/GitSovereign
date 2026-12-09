# Change Note — SSDF remediation phase 1

- **Change ID:** GS-SSDF-REMEDIATION-20261209-01
- **Actor / lane:** Assistant implementation / `agent/ssdf-remediation-20261209`
- **Human authorization:** Explicit “Yes” to full SSDF remediation on the existing dedicated `AppelJr/GitSovereign` branch only.
- **GitHub account:** AppelJr only.
- **Repository:** `AppelJr/GitSovereign`
- **Source commit:** `3386ebb1a4d35ac31835be0f4509bc66d6cb0251`
- **Working branch:** `agent/ssdf-remediation-20261209`
- **Protected base:** `main` — read-only; no direct writes.
- **PR:** To be created after phase-1 changes and validation.
- **Machine Owner cryptographic challenge:** NOT_VERIFIED; no separate key proof is claimed.

## Authorized scope

Implement SSDF controls and evidence automation for Git-Sovereign on this dedicated branch. Preserve fail-closed decisions. Do not fabricate external attestations, owner approvals, training completion, endpoint compliance, independent reviews, release archives, vulnerability-feed operation, or durable SCAR anchoring.

This phase-1 patch is limited to:
1. Wire existing secret-pattern and policy-RNG guard scripts into CI and SSDF enforcement.
2. Add a versioned SSDF control implementation register that distinguishes repository-implementable controls from controls requiring external/owner evidence.
3. Add regression checks for the control register and guard wiring.
4. Update this note with exact results after CI executes.

## Risk / blast radius

- CI may newly fail if the existing guard scripts detect a real issue; this is intended fail-closed behavior.
- No runtime service, provider adapter, credentials, repository settings, branch protection, or deployment configuration is changed.
- No status is promoted to PASS merely because a document exists.
- SSDF policy remains BLOCKED while any required task lacks valid implementation evidence or external authorization.

## Before state

- Source commit: `3386ebb1a4d35ac31835be0f4509bc66d6cb0251`.
- CI and SSDF enforcement run BLAKE3 build/tests and watchdog, but do not invoke both existing guard scripts.
- Checklist records 42 tasks as UNPROVEN, BLOCKED, or NOT_RUN.
- SSDF event is CI-log output; no signed or durable SCAR persistence adapter is connected.

## Planned after state

- CI and SSDF enforcement explicitly execute `scripts/check_no_secrets.sh` and `scripts/check_no_rng_in_policy.sh`.
- Control register enumerates implementation owner, evidence class, execution method, and external dependencies for each task.
- Task classifications remain unchanged until executable evidence and required approvals exist.

## Undo

On this branch only, restore the exact pre-change blobs recorded in the resulting commit/change history for each modified file. Remove only new files introduced by this change. Preserve this note and Git history. If a path has subsequent edits, stop and reconcile; do not overwrite newer work or force-push.

## Redo

Reapply the exact reviewed patch from the recorded commit(s) onto the current branch after confirming the base files have not changed. Re-run all affected checks and record the new commit and results.

## Validation

- Repository state inspected at source commit: PASS.
- Phase-1 code/workflow mutation: NOT_RUN at note creation.
- CI execution: NOT_RUN.
- SSDF policy evaluation: BLOCKED pending implementation and independent evidence.
- Main branch writes: NONE.
- Merge: NOT AUTHORIZED.
- Deployment: NOT AUTHORIZED.

## Status

APPROVED — APPLYING. Approval is limited to the scope above; scope changes require renewed review.
