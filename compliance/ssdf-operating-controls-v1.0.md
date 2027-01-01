# GitSovereign SSDF Operating Controls v1.0

**Status:** Repository control description; implementation evidence remains separately classified.  
**Scope:** AppelJr/GitSovereign only.  
**Framework:** NIST SP 800-218 SSDF 1.1, mapped indicatively by `compliance/ssdf-80053-mapping-v0.1.yaml`.  
**Policy:** `.github/ssdf-policy.json`.  
**Last source review:** 2026-12-11, commit `327ca586c32f71a7f4eaff43a996330c29b0dd64`.

## 1. Purpose and boundary

This document records repository-visible secure-development controls and their limits. It is not an organization-wide SSDF attestation, certification, independent audit, or claim that every control is implemented. The 42-task checklist remains the implementation-status authority. `UNPROVEN`, `NOT_RUN`, and `BLOCKED` are not PASS.

GitSovereign is a governed Git-operation adapter, not an authorization authority. Its documented call path is Genesis task envelope → GateOne identity/capability verification → Sovereignty-AI-Gate decision → Risk Engine evaluation → GitSovereign execution adapter → SCAR evidence. The model router must not invoke the adapter directly.

## 2. Roles and separation of duties

| Role | Responsibility | Current evidence boundary |
|---|---|---|
| Repository owner | Approves scope, policy, exceptions, branch and release decisions | Owner identity is represented in repository governance; an independently verified signed approval for these controls is not present |
| Maintainer / contributor | Proposes changes on a branch and supplies reviewable evidence | GitHub history and branch workflows are observable; branch-protection enforcement has not been independently verified here |
| CI runner | Executes declared checks against an exact commit | Workflows use read-only contents permissions and native Git checkout; hosted runner image is selected by `ubuntu-latest` |
| Security reviewer | Reviews threat, vulnerability, dependency and release evidence | No named security-response roster or independent review attestation is recorded |
| GateOne / policy authority | Supplies task-bound authorization for governed Git operations | Integration contract only; the Git operation adapter and receipt verifier remain BLOCKED |
| SCAR / evidence verifier | Receives and independently verifies attributed evidence | Local ledger is a BLAKE3-512 hash chain; signature, Merkle proof, remote anchor and independent SCAR persistence are not implemented |

No role may grant itself authority. A coordinator, model, CI job, checklist, or evidence ledger is not an authorization authority.

## 3. Repository controls observed

### 3.1 Source and change control

- Changes are expected to be proposed on dedicated branches and reviewed before promotion.
- Main/release mutation, merge, deletion, deployment, force update, and protected-branch mutation require separate owner authorization under the repository contract.
- CI workflows declare `contents: read` and use native Git checkout rather than an external checkout action.
- Branch-protection and required-review settings are not proven by repository files alone and remain UNPROVEN until queried and retained as evidence.

### 3.2 Build and dependency integrity

- The BLAKE3 implementation is sourced from the `vendor/noble-hashes` Git submodule pinned to commit `c8d739c12a1cde9b4431b3f3115a3fa2282479dc`.
- The upstream package metadata identifies `@noble/hashes` version 2.5.0 and MIT licensing.
- CI verifies the submodule commit, builds from its lockfile, and checks the BLAKE3 empty-input known vector.
- The root repository has no root package manifest or Python dependency lockfile. Python CI currently installs Quart, FastAPI, PyNaCl, Pydantic and pytest-asyncio without version pins. This is a reproducibility and supply-chain gap, not a verified safe dependency state.
- The component inventory records known dependencies and explicitly marks unpinned or unaudited entries.

### 3.3 Secret and source-randomness guards

- `scripts/check_no_secrets.sh` scans selected first-party source/configuration extensions for credential-like patterns. It excludes `vendor/` because the noble-hashes submodule is separately commit-pinned and its upstream test vectors contain intentional password literals. It is heuristic detection, not secret-management enforcement or proof that no secret exists.
- The legacy-named `scripts/check_no_rng_in_policy.sh` scans executable source files under GitSovereign-owned `backend/`, `frontend/`, `integration/`, and `scripts/` trees for selected non-cryptographic randomness patterns. The name is retained for compatibility; its scope is first-party source, not a policy-engine scan.
- GateOne and Sovereignty-AI-Gate own policy evaluation. Those external policy engines are explicitly outside this scanner's scope and are not certified by its PASS result.
- Both guards must exit nonzero on detected violations or scanner execution errors. Missing or empty first-party source roots are execution errors, never clean scans.
- CI must run the guard regression test before relying on the scanner result. The actual repository scan must also execute on the checked-out commit.

### 3.4 Evidence integrity

- `backend/evidence/ledger.js` provides canonical JSON and BLAKE3-512 hash chaining, sequence and previous-hash checks, append locking, and private local file permissions.
- This is an integrity hash chain only. It is not a digital signature, Merkle tree, remote anchor, hardware-backed anti-rollback mechanism, GateOne authorization receipt, or independent SCAR verifier.
- Watchdog output is a SCAR-compatible JSON event emitted to CI output. Durable independent SCAR persistence is not connected.

### 3.5 Runtime and deployment

- Workflow execution is on GitHub-hosted `ubuntu-latest`; the exact image is selected by the platform and is not pinned by this repository.
- Node.js workflows enforce Node 20.19.0 or newer where the BLAKE3 build is used.
- Python version is reported by CI but not pinned to an exact patch version.
- Public HTTPS deployment, DNS ownership, TLS issuance, endpoint hardening, monitoring and operational recovery require separate real infrastructure evidence. Documentation is not proof of deployment.

## 4. Required control operation

1. Every change is tied to a full 40-character commit SHA.
2. CI checks run against that exact commit and fail closed.
3. Dependency source and lock data are verified before build.
4. Secret and first-party source-randomness guards execute with regression tests.
5. The SSDF watchdog evaluates all 42 tasks without promoting non-PASS states.
6. A PASS task requires existing evidence paths, a verifier identity and a valid timestamp.
7. The resulting CI run, commit SHA, workflow logs and evidence digests are retained for review.
8. Any failed, missing, stale or unverifiable control remains FAIL, BLOCKED, NOT_RUN, STALE or UNPROVEN as applicable.

## 5. Exceptions and incident handling

Exceptions require explicit owner authorization, a defined scope, reason, expiry/review date and compensating control. A missing authorization is DENY. Security incidents are handled under `compliance/ssdf-vulnerability-response-v1.0-DRAFT.md`; that document is a proposed repository procedure and is not evidence of a staffed PSIRT or an operational response SLA.

## 6. Known gaps

- Git operation adapter API and task-bound GateOne receipt verifier: BLOCKED.
- Independent SCAR persistence/signature/Merkle/remote anchoring: NOT IMPLEMENTED.
- Security contact and staffed vulnerability-response role: NOT RECORDED.
- Python dependency pinning and lockfile: NOT IMPLEMENTED.
- Independent review and owner-signed control acceptance: NOT EVIDENCED.
- Endpoint hardening, production deployment and live runtime monitoring: NOT VERIFIED.
- Third-party dependency license/security review: NOT COMPLETED.

## 7. Evidence and status

The current checklist is `compliance/ssdf-42-task-checklist-v0.1.yaml`; mapping coverage is `compliance/ssdf-80053-mapping-v0.1.yaml`. Mapping coverage is not implementation status. No checklist status is changed by the presence of this document. The SSDF watchdog is the executable fail-closed evaluator; its result must be read from an actual run on the candidate commit.
