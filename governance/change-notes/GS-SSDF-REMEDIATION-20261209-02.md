# Change Note — SSDF remediation

- **Change ID:** GS-SSDF-REMEDIATION-20261209-02
- **Actor / lane:** Assistant implementation / `agent/ssdf-remediation-clean-20261209`
- **Human authorization:** Explicit “Yes” to full SSDF remediation on a dedicated `AppelJr/GitSovereign` branch only.
- **GitHub account:** AppelJr only.
- **Repository:** `AppelJr/GitSovereign`
- **Base commit:** `8fee5531ac8e92c3228f0a19d2c5cdac60eb5237` (`main`, read-only)
- **Working branch:** `agent/ssdf-remediation-clean-20261209`
- **PR:** To be created after branch validation.
- **Machine Owner cryptographic challenge:** NOT_VERIFIED.

## Authorized scope

Implement repository-side SSDF controls and evidence automation on this branch. Preserve fail-closed behavior. Do not fabricate supplier attestations, endpoint compliance, training completion, independent review, owner baseline approval, release archives, vulnerability-feed operation, or durable SCAR anchoring.

## Phase 1 changes

1. Add the pinned BLAKE3 source initialization and build to SSDF enforcement so evidence-ledger tests execute against the generated upstream module.
2. Wire the repository secret-pattern and policy-RNG guards into CI and SSDF enforcement.
3. Correct the secret scanner's broken multiline grep invocation and make scanner errors fail closed.
4. Add a versioned SSDF operating-controls draft.
5. Add an executable control gate that checks required control artifacts, read-only workflow permissions, and guard invocation wiring.
6. Add regression tests for valid wiring and negative cases.

## Risk / blast radius

- CI will fail on detected credential-shaped content, policy RNG, missing control artifacts, unsafe workflow permissions, or missing guard wiring.
- This is repository-side control implementation only. No runtime service, provider adapter, credentials, GitHub repository settings, branch protection, or deployment target is changed.
- Documentation presence and workflow wiring do not establish organizational compliance.
- All 42 task states remain unchanged unless actual task-specific evidence is independently verified.

## Undo

On this branch only, restore exact prior file blobs from Git history for modified files and remove only files introduced by this change. Preserve this note and Git history. If a target has later edits, stop and reconcile. Never force-push or reset shared history.

## Redo

Reapply the exact reviewed patch from the recorded commits after confirming current base blobs. Re-run all affected workflows and record new commit/run identifiers.

## Validation

- BLAKE3 pin/build: NOT_RUN on this clean branch at note creation.
- Secret/RNG guard execution: NOT_RUN on this clean branch.
- Control gate and regression tests: NOT_RUN on this clean branch.
- SSDF task evaluation: BLOCKED until all required task evidence and approvals are established.
- Main branch writes: NONE.
- Merge and deployment: NOT AUTHORIZED.

## Status

APPROVED — APPLYING, within the explicit branch-only authorization.
