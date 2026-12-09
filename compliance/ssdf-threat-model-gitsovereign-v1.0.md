# Git-Sovereign Threat Model v1.0.0-DRAFT

**Scope:** Git-Sovereign repository, CI workflows, local backend, evidence ledger, provider adapters, and repository control plane.  
**Status:** DRAFT — independent security review and owner risk acceptance are pending.  
**Method:** Asset-centric threat analysis with trust-boundary and abuse-case review.

## 1. System boundary

In scope:
- Git repository, branches, pull requests, workflow definitions, and release artifacts.
- CI runners, workflow tokens, dependency checkout/build, and test outputs.
- Local backend/API and policy/evidence modules.
- Provider adapter envelopes and untrusted provider responses.
- Evidence ledger, hash chain, provenance manifests, and future SCAR persistence boundary.

Out of scope for this repository assessment:
- The security posture of the user's physical device fleet.
- External GitHub account security and organization-wide identity provider configuration.
- Third-party supplier internal systems.
- Production deployment infrastructure not represented in this repository.

## 2. Assets and security objectives

| Asset | Objective | Failure impact |
|---|---|---|
| Human Owner authorization | Authenticity, scope, non-repudiation | Unauthorized repository or production action |
| Machine-side authorization | Separate machine identity and bounded capability | Confused-deputy execution |
| Repository source and branch history | Integrity and reviewability | Malicious or unrecoverable code change |
| CI workflow definitions | Integrity, least privilege, fail-closed execution | Credential theft or false-green validation |
| Provider credentials | Confidentiality and lane isolation | Unauthorized provider access |
| Provider requests/responses | Integrity, provenance, untrusted classification | Data leakage or authority confusion |
| Evidence ledger | Integrity, append ordering, tamper detection | Audit evidence corruption |
| Dependency source/build | Integrity and provenance | Supply-chain compromise |
| Release artifacts | Integrity and traceability | Untrusted or unreproducible release |

## 3. Trust boundaries and data flows

1. Human Owner → change proposal: user intent is untrusted until explicit, scoped approval is recorded.
2. GitHub identity/token → repository API: connector capability is not policy authorization; token permissions must be least privilege.
3. Git commit → CI runner: runner must checkout the exact full SHA and must not execute a moving branch reference.
4. CI runner → dependency source: submodule commit and lockfile pin the source; generated build output must be validated before use.
5. Provider → adapter: provider output is untrusted data and cannot authorize tools, Git operations, policy changes, or fallback.
6. Application → evidence ledger: append failure must deny the protected operation; hash-chain integrity is not a signature.
7. CI log → durable evidence store: this boundary is not implemented; CI output is not an immutable SCAR anchor.

## 4. Threats and mitigations

| Threat | Abuse case | Required mitigation | Current evidence state |
|---|---|---|---|
| T-01 Scope escalation | Agent uses available GitHub write capability outside approved branch | Branch-scoped approval, no-main rule, reviewable diff, separate merge authority | Policy documented; external enforcement not fully verified |
| T-02 Workflow tampering | Workflow bypasses tests or suppresses failures | Read-only permissions, no continue-on-error, no shell success fallback, workflow inventory checks | CI guard and watchdog execute; broader workflow inventory still needs review |
| T-03 Dependency substitution | Build consumes unpinned or altered dependency source | Exact submodule SHA, lockfile, source/build verification | BLAKE3 source pin/build verified in CI |
| T-04 Secret disclosure | Credential is committed or printed to logs | Secret scanning, secret isolation, log hygiene, incident response | Secret scan now executes; scanner coverage is pattern-based, not a complete secret-detection guarantee |
| T-05 Weak policy randomness | Non-cryptographic RNG influences authorization/evidence | Prohibit insecure RNG in policy/evidence code; use approved cryptographic APIs for nonces | Existing policy RNG guard executes |
| T-06 Identity/authority confusion | Provider response or identity field is treated as authorization | Separate identity, authorization, provenance, and execution capability | Contract-level controls exist; independent design review pending |
| T-07 Evidence tampering | Ledger record or chain link is modified | BLAKE3-512 chain validation, reserved-field protection, tamper tests, external anchor | Ledger tests pass; external anchor/signature not established |
| T-08 Replay/stale approval | Old approval is reused after scope or source changes | Bind approval to paths, source SHA, diff, expiry/epoch, and exact operation | Governance contract documents invalidation; runtime enforcement remains incomplete |
| T-09 Supply-chain vulnerability | Vulnerable/unlicensed dependency is incorporated | Inventory, license/advisory review, pin, SBOM, supplier evidence | One dependency inventory entry is documented; independent review pending |
| T-10 Vulnerability response failure | Finding is not triaged or remediation is not tracked | Monitored intake, assigned owner, risk rating, remediation record, regression test | Process draft only; operational response channel not established |

## 5. Risk treatment

- **Avoid:** no live provider transport, deployment, or privileged tool execution in this remediation.
- **Mitigate:** exact source checkout, read-only CI permissions, security guards, fail-closed task evaluation, hash-chain tests.
- **Transfer:** third-party supplier assurance only where a verified contract/attestation exists; none is inferred.
- **Accept:** residual risks require explicit Human Owner acceptance tied to the exact revision and expiry. No residual risk is accepted by this draft.

## 6. Verification plan

- Run secret and policy-RNG guards on the exact PR head.
- Verify BLAKE3 submodule SHA, lockfile install, generated module, and official digest test.
- Run watchdog and evidence-ledger regression suites.
- Review all workflows and permissions.
- Obtain independent reviewer sign-off on this threat model and the resulting code diff.
- Verify GitHub branch protection, endpoint posture, third-party licenses/advisories, release provenance, and vulnerability intake through their authoritative systems.

## 7. Residual risks and disposition

The threat model is a repository-specific draft, not an independently reviewed assessment. No claim is made that every threat is mitigated or that production deployment is secure. Independent review, owner risk decisions, endpoint evidence, supplier assurance, and operational vulnerability response remain pending.

**Disposition:** UNPROVEN pending independent review and evidence for the mitigations above.
