# Git-Sovereign SSDF Operating Controls v1.0.0-DRAFT

**Policy scope:** Git-Sovereign repository and its development lifecycle only.  
**Framework:** NIST SP 800-218 SSDF v1.1.  
**Status:** DRAFT — documented controls are not evidence of operational deployment or organizational compliance.  
**Approval:** Human Owner approval and independent verification remain required where identified.

## 1. Security objectives and non-negotiable invariants

1. Default decision is DENY. No repository capability, provider response, CI result, or machine credential grants authority by itself.
2. Changes occur on a dedicated branch. The default branch is read-only to this workflow.
3. A task is PASS only when the required control operated, its output is retained, and an independent verifier confirms the evidence against the exact source revision.
4. Missing evidence is UNPROVEN; an unexecuted control is NOT_RUN; an unmet prerequisite is BLOCKED; demonstrated non-compliance is FAIL; obsolete evidence is STALE.
5. No secrets, private keys, access tokens, or personal data may be placed in evidence artifacts.
6. BLAKE3-512 is the repository evidence-ledger hash function. SHA-256 may be used for compatibility/inventory checks, but must never be represented as BLAKE3, a signature, or an authorization proof.
7. SCAR-compatible JSON in a CI log is not a durable, signed, independently anchored SCAR receipt. Until the persistence adapter and independent verifier are connected, durable SCAR status remains NOT_ESTABLISHED.

## 2. Roles and separation of duties

| Role | Responsibility | Prohibited authority |
|---|---|---|
| Human Owner | Approves policy, risk acceptance, exceptions, releases, and production activation | Cannot be inferred from a GitHub login or commit |
| Machine Owner | Supplies separately controlled machine-side authorization when implemented | Cannot broaden human approval |
| Security reviewer | Independently reviews threat models, controls, findings, and evidence | Cannot approve own implementation |
| Maintainer | Implements reviewed changes on an assigned branch | Cannot merge or deploy by virtue of write access |
| CI runner | Executes pinned, read-only validation jobs | No deployment, secrets access, or repository write permission |
| DevAssist420/coordinator | Translates intent, tracks scope, and coordinates evidence | No policy, signing, Git, or execution authority |
| Third-party supplier | Supplies component provenance, security notices, and attestations | Supplier claims are not accepted without verification |

**Operational status:** Role definitions are documented. Assignment of named personnel, training completion, and independent reviewer appointment require owner-supplied records and are NOT_ESTABLISHED by this document.

## 3. Security requirements for development infrastructure (PO.1.1)

The development infrastructure shall:
- use least-privilege repository and workflow permissions;
- pin third-party actions and dependencies to reviewed immutable revisions where used;
- prefer native Git checkout where required by repository policy;
- validate the exact full commit SHA before executing checks;
- isolate CI jobs from production credentials and deployment environments;
- fail closed on missing dependencies, malformed evidence, policy mismatch, or failed tests;
- retain machine-readable test and security outputs with the source revision;
- prohibit bypasses such as `continue-on-error: true`, shell success fallbacks, or unreviewed checkout actions;
- keep secrets outside source, logs, artifacts, and task evidence;
- require branch protection and owner-controlled merge approval before default-branch integration.

**Verification:** inspect workflow permissions and immutable references; run the guard suite; inspect repository branch-protection settings through GitHub; verify CI artifacts and logs against the exact commit. Branch-protection state is external to repository files and remains BLOCKED until observed.

## 4. Security requirements for developed software (PO.1.2)

Git-Sovereign components shall:
- validate identity, schema, type, size, and trust boundary at every external input;
- keep identity, authorization, provenance, and execution authority separate;
- reject unknown policy states and default to DENY;
- avoid implicit fallback, ambient credentials, hidden network calls, and shared provider memory;
- use maintained standard cryptographic implementations and explicit algorithm identifiers;
- verify hashes, signatures, key identity, freshness, and replay constraints independently;
- make evidence append failure block the protected operation;
- avoid logging credentials or sensitive payloads;
- provide deterministic, negative, tamper, boundary, and failure-path tests;
- document deployment assumptions and recovery/rollback procedures.

Each component must have an owner, threat model, interface contract, dependency inventory, security tests, and review record before release.

## 5. Third-party acquisition and component lifecycle (PO.1.3, PW.4.1, PW.4.4)

Before adoption, record component name, upstream, immutable revision, license, maintainer status, known advisories, transitive dependencies, build instructions, integrity digest, and required runtime permissions. Require supplier security documentation or an explicitly owner-approved exception. Verify source and build output independently. Reassess on version changes and security advisories.

**Operational status:** This process is defined as a draft. The repository's third-party inventory remains NOT_AUDITED; no supplier attestation is implied.

## 6. Roles, training, and owner commitment (PO.2.1–PO.2.3)

Maintain a named role assignment and separation-of-duties record. Training must be role-specific and recorded with participant, curriculum/version, completion date, and verifier. Owner commitment must be a durable, explicit authorization referencing the policy version and scope; it must not be inferred from this remediation authorization.

**Operational status:** Role model documented; named assignments, training records, and policy-level owner commitment remain BLOCKED pending owner records.

## 7. Toolchain and security-check criteria (PO.3.1–PO.3.3, PO.4.1–PO.4.2)

The toolchain inventory must identify runtime/compiler versions, package managers, lockfiles, scanners, test runners, CI workflow paths, and immutable dependency pins. Tool integrity is checked against source and lockfile state. Security checks must define trigger, scope, expected result, failure semantics, artifact location, and verifier.

Required repository checks include:
- secret-pattern scan;
- policy/evidence RNG scan;
- syntax and unit tests;
- dependency and lockfile validation;
- BLAKE3 dependency pin/build verification;
- evidence-ledger tamper and append-failure tests;
- SSDF task/evidence registry consistency;
- workflow integrity and fail-closed policy evaluation.

Outputs must identify the exact full source SHA. CI logs alone do not satisfy long-term evidence retention.

## 8. Environment and endpoint protection (PO.5.1–PO.5.2)

CI environments must be ephemeral, isolated per job, least-privilege, and separated from production. No CI workflow in this scope may deploy or activate a provider. Developer endpoints require an owner-managed baseline covering supported OS versions, disk encryption, screen lock, patching, malware protection where supported, device access control, backup/recovery, and incident reporting.

**Operational status:** CI workflow separation is partly implemented and subject to runtime verification. Developer endpoint compliance cannot be asserted by repository CI and remains BLOCKED pending device-level evidence.

## 9. Software protection, integrity, archives, and provenance (PS.1.1–PS.3.2)

Repository access must be least-privilege and auditable. Release records must include source commit, build workflow, dependency inventory/SBOM, artifact digest, signature/attestation where configured, release identity, and retention location. Provenance must distinguish authorship, ownership, license, dependency origin, and build origin.

A hash is an integrity identifier, not a signature. A self-authored manifest is not independent ownership verification. A JSON log line is not an immutable SCAR anchor. The current ownership manifest is preliminary and the release archive/provenance lifecycle is not yet proven.

## 10. Threat modeling and design review (PW.1.1–PW.2.1)

Every security-sensitive design must record assets, trust boundaries, entry points, data flows, attacker capabilities, abuse cases, impact, likelihood, mitigations, residual risk, and owner decision. Reviews must be performed by a qualified reviewer who did not author the reviewed change. Review evidence must reference the exact commit and include findings, disposition, reviewer identity, and timestamp.

**Operational status:** This policy defines the required process. It does not substitute for a project-specific threat model or an independent review of this change.

## 11. Secure implementation and component engineering (PW.1.2–PW.6.2)

Track security requirements and design decisions against implementation paths and tests. Prefer standard library or maintained, reviewed cryptographic and security components. Internal components require explicit contracts, input validation, error handling, least privilege, bounded resource use, and failure-path tests. Secure coding rules include no hardcoded secrets, no unsafe deserialization, no shell interpolation of untrusted input, no silent exception suppression, no authorization inferred from identity, and no insecure randomness in policy/evidence paths.

Build tooling must use lockfiles, pinned runtimes where practical, reproducible commands, explicit compiler/build flags where applicable, and no lifecycle-script execution for dependencies unless separately reviewed. Non-applicable compiler controls must be supported by an inventory showing the relevant language/build surface; they must not be marked PASS by assumption.

## 12. Code review, static analysis, and testing (PW.7.1–PW.8.2)

Human review is required for security-sensitive changes. Automated analysis must run on the exact commit and retain machine-readable reports. Tests must cover positive behavior, invalid inputs, boundary conditions, authorization denial, dependency failure, tamper detection, replay, and recovery. Test plans must map requirements to test identifiers and actual results. A test file's presence is not proof that the test ran.

## 13. Secure baseline and defaults (PW.9.1–PW.9.2)

Document secure configuration defaults and enforce them in code or CI. Unknown or missing security configuration must not silently enable network access, fallback, tool execution, elevated permissions, or data retention. Any deviation requires an explicit, scoped, owner-approved exception with expiry and compensating controls.

## 14. Vulnerability response lifecycle (RV.1.1–RV.3.4)

Maintain vulnerability intake sources, a reporting channel, triage owner, severity/risk method, remediation SLA policy, disclosure coordination, exception handling, and closure evidence. For each finding, preserve affected revisions, reproducibility, impact, root cause, corrective action, regression test, reviewer, and closure decision. Periodically analyze recurring causes and apply class-level fixes. Review the SDLC when a systemic weakness is found.

**Operational status:** This section defines the required lifecycle. It is not an active PSIRT, public disclosure channel, monitored feed, SLA, or staffed response operation until those resources and owner assignments are established.

## 15. Evidence contract

For every task marked PASS, the evidence record must contain:
- repository-relative path;
- SHA-256 digest of the exact evidence bytes (inventory integrity only);
- exact source commit or run identifier;
- verifier identity distinct from the implementer where independence is required;
- timezone-aware verification timestamp;
- reproducible verification method and actual result.

Evidence must be re-evaluated when its source changes. Missing or mismatched evidence is not PASS. Baseline approval requires a separate owner decision and a protected external digest pin. Durable SCAR status requires a separately verified persistence adapter and independent verifier.

## 16. Approval and implementation boundary

This document is a draft control specification created under the Human Owner's task-scoped authorization to implement SSDF remediation on a dedicated branch. It is not the separate policy-level owner commitment required by PO.2.3, does not approve a cryptographic baseline, does not attest to endpoint or supplier compliance, and does not authorize merge, release, deployment, or provider activation.

**Default disposition remains DENY until each applicable control has operational evidence and required independent/owner approvals.**
