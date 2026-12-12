# GitSovereign Threat Model v1.0

**Status:** Initial repository-scoped threat model; review and validation remain OPEN.  
**Scope:** AppelJr/GitSovereign repository, its CI workflows, evidence ledger, dependency/build path, and intended governed Git-operation boundary.  
**Source revision reviewed:** `327ca586c32f71a7f4eaff43a996330c29b0dd64` (2026-12-11).  
**Method:** Asset, trust-boundary, threat, existing-control and residual-risk analysis. This is not a penetration-test report.

## 1. System purpose and security objective

GitSovereign is intended to execute narrowly scoped Git operations only after external authorization and return structured evidence. It must not decide who is authorized. The primary security objectives are:

- Prevent unauthorized repository mutation.
- Bind every operation to the correct repository, task, actor, capability, policy epoch and commit.
- Preserve confidentiality of credentials and private repository data.
- Preserve integrity and traceability of source, build dependencies and evidence.
- Fail closed when authorization, identity, policy, dependency integrity or evidence is missing or invalid.

The repository currently documents the contract and a local evidence ledger. The Git execution adapter and GateOne receipt verifier are explicitly absent/BLOCKED. Threat mitigations that depend on those missing components are requirements, not implemented controls.

## 2. Assets

| Asset | Security property | Consequence of compromise |
|---|---|---|
| Repository source and refs | Integrity, availability, provenance | Malicious code, unauthorized branch or release changes |
| GitHub credentials and workflow token | Confidentiality, least privilege | Repository access or unauthorized actions |
| GateOne authorization receipt and task envelope | Authenticity, integrity, freshness, scope | Unauthorized operation if forged, replayed or misbound |
| Policy and capability definitions | Integrity, version binding | Policy bypass or scope expansion |
| BLAKE3 submodule and npm lock data | Source/build integrity | Compromised hashing/build toolchain |
| Python packages installed in CI | Supply-chain integrity | Compromised test or policy execution |
| CI logs and artifacts | Integrity, attribution, retention | False assurance or loss of audit evidence |
| Local evidence ledger and SCAR receipts | Integrity, ordering, attribution | Evidence forgery, truncation or false provenance |
| Owner identity and approval records | Authenticity, non-repudiation | Unauthorized policy or release acceptance |

## 3. Trust boundaries and data flows

1. **Human owner → repository governance:** human approvals must be explicit and operation-specific.
2. **Genesis → GateOne:** task identity and requester context are untrusted until authenticated and authorized.
3. **GateOne / Sovereignty-AI-Gate → GitSovereign:** only a cryptographically verified, task-bound, audience-bound and unexpired receipt may authorize a narrow operation.
4. **GitSovereign → Git host:** credentials are execution secrets and must never enter task payloads, logs or SCAR.
5. **GitHub Actions → source/dependencies:** CI retrieves exact commit and pinned submodule source; hosted runner and package registry remain external trust dependencies.
6. **Application → evidence ledger:** event content is untrusted input; canonicalization and chain validation protect local integrity but do not authenticate the event producer.
7. **Ledger / CI → independent SCAR verifier:** no production independent persistence or cryptographic attestation path is currently demonstrated.

## 4. Threat scenarios

| ID | Threat / attack path | Existing evidence or control | Residual status |
|---|---|---|---|
| T-01 | Direct model/router invocation bypasses authorization | README and adapter contract prohibit direct invocation | BLOCKED: adapter enforcement and receipt verifier absent |
| T-02 | Forged, stale, wrong-audience or replayed authorization receipt | Contract specifies issuer, audience, task/capability fields, expiry and one-use replay protection | BLOCKED: verifier and replay store absent |
| T-03 | Confused-deputy operation against a different repository or branch | Contract requires repository identity and explicit scopes | UNPROVEN: no live adapter integration test |
| T-04 | Excessive GitHub token permissions or leaked credentials | Workflows declare contents: read; secret scanner exists | PARTIAL: repository settings and token behavior need independent verification; scanner is heuristic |
| T-05 | Secret scanner silently skips arguments or returns false clean status | CI runs scanner; current script defect was observed in run 48905840759 | FAIL until corrected scanner and regression test execute successfully |
| T-06 | Dependency substitution or compromised upstream build source | Noble-hashes submodule commit is pinned and checked; npm lockfile is used | PARTIAL: npm registry, optional platform packages and hosted runner remain external dependencies |
| T-07 | Unpinned Python packages change between CI runs | Quart workflow installs packages directly with pip and no lockfile | FAIL / remediation required |
| T-08 | Hash-chain event altered, reordered or truncated | Ledger verifies canonical BLAKE3-512 hash, sequence and previous-hash linkage | PARTIAL: local hash chain is not signed, remotely anchored or independent SCAR |
| T-09 | Evidence producer fabricates a PASS or references missing evidence | Watchdog requires evidence paths, verifier and timestamp; non-PASS checklist states block | PARTIAL: verifier identity is a field, not independently authenticated by watchdog |
| T-10 | CI workflow weakens checks through bypass flags or external checkout | Watchdog scans workflow files for selected bypass patterns | PARTIAL: pattern checks are not a complete workflow-policy parser |
| T-11 | Compromised hosted runner or package registry | Exact source SHA, pinned submodule and read-only workflow permissions reduce exposure | UNPROVEN: no self-hosted isolated runner attestation or registry mirror verification |
| T-12 | Vulnerability reported but not triaged or remediated | Draft response procedure is defined in this release | BLOCKED: no staffed security contact, tracked operational queue or SLA evidence |
| T-13 | Availability loss through malicious or accidental repository/CI changes | CI and GitHub-hosted infrastructure provide execution path | UNPROVEN: recovery, backup and restore exercises not evidenced |
| T-14 | Sensitive data enters logs, evidence or issue content | Workflow tokens are masked by GitHub; design prohibits credentials in SCAR | PARTIAL: log scanning/redaction and retention review not independently tested |

## 5. Attack surfaces

- GitHub repository refs, pull requests, branch and contents APIs.
- GitHub Actions workflow YAML and runner environment.
- Native Git checkout and authenticated fetch.
- Git submodule metadata and pinned upstream source.
- npm package registry and lockfile-resolved build dependencies.
- Python package installation from the configured package index.
- Provider adapter request/response envelopes.
- Future Git-operation API, authorization receipt parser and replay protection.
- Local evidence ledger file, lock file, filesystem permissions and process boundary.
- CI logs, workflow artifacts and future SCAR persistence adapter.

## 6. Required mitigations and release gates

- Implement a receipt verifier that validates signature, issuer, audience, task ID, actor, capability, scopes, policy hash, issue/expiry time and replay state. Reject missing or ambiguous fields.
- Bind repository owner/name, immutable commit, branch and allowed paths to the authorization receipt.
- Keep read-only as default. Separate capabilities for branch creation, file writes, push, merge, deletion, force update and deployment.
- Never log credentials. Restrict workflow permissions and verify repository-level settings independently.
- Pin Python dependencies and record hashes; retain npm lock integrity and submodule commit checks.
- Correct and regression-test the secret scanner; fail on scanner execution errors.
- Authenticate evidence producers; do not treat a caller-provided verifier string as proof of reviewer identity.
- Add independent SCAR receipt signing, persistence, Merkle proof and remote anchoring before claiming those capabilities.
- Establish a real vulnerability intake owner, monitored channel, response tracking and tested escalation/recovery.
- Test negative cases: missing receipt, invalid signature, wrong audience, expired receipt, replay, repository mismatch, path escape, denied operation, scanner error and evidence tampering.

## 7. Risk disposition

The dominant risk is unauthorized Git mutation if an execution adapter is activated without task-bound authorization enforcement. The current safe disposition is **BLOCKED / DEFAULT DENY**: do not activate or route Git operations through a model or provider adapter. The absence of the execution API is not to be papered over with a stub or a claim of readiness.

Other unresolved risks include unpinned Python dependencies, mutable hosted-runner images, incomplete secret scanning, and lack of independent evidence anchoring. These remain open until separately verified.

## 8. Review record

This version is an initial source-based analysis authored for the repository remediation branch. It has not been independently reviewed, penetration tested, approved as organizational policy, or signed by the owner. Those states remain OPEN / UNPROVEN.
