[![Quart App CI](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/Quart.yml/badge.svg)](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/Quart.yml) [![Python CI](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/python-ci.yml/badge.svg)](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/python-ci.yml) [![CI](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/ci.yml/badge.svg)](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/ci.yml) [![Repository Watchdog](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/repository-watchdog.yml/badge.svg)](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/repository-watchdog.yml)
# Git-Sovereign

Target governed repository-operation adapter for the Parallel-12 sovereign stack. The existing Node adapter exposes only read-only Git status, log, and branch-list operations. A live serving endpoint and production trust binding remain unverified.

Git-Sovereign is **not** an authorization authority. It never decides who may act. It executes narrow, pre-authorized Git operations and returns structured evidence. All authority flows through the chain above it. All proof flows through the chain below it.

## Target Stack (Integration Contract — Not a Live Call Path)

```
Genesis ──────── emits immutable TaskEnvelopes
   │
Risk Engine ──── optional risk/owner-approval evidence assessment; no grant
   │
GateOne ──────── verifies task, requester, capability, policy, receipt
   │               issues the sole final task-bound authorization
   │
SIA ──────────── validates GateOne receipt; downstream enforcement only
   │
GitSovereign ── receives narrow operation request + verified
   │               authorization receipt + evidence references
   │               returns structured result + commit/tree identifiers
   │
SCAR ─────────── records request, decision, repository identity,
                   result, and evidence references
```

## Required Call Path (Integration In Progress)

1. **Genesis** supplies an immutable task envelope and target repository identity.
2. **Risk Engine** may validate task risk and owner-approval evidence; it cannot grant authority or dispatch.
3. **GateOne** verifies the authenticated requester, Genesis v3 BLAKE3-512 envelope, target, capability, policy, approval, expiry, and replay binding, then issues the sole final authorization receipt.
4. **Sovereignty-AI-Gate** consumes and validates the GateOne receipt and enforces downstream policy/capability scope; it cannot mint or widen authorization.
5. **GitSovereign** receives the exact Genesis v3 envelope/payload and verified GateOne receipt for the narrow repository operation.
6. **Git-Sovereign** returns a structured result and commit/tree identifiers.
7. **SCAR** records the request, decision, repository identity, result, and evidence.

The model router must never invoke Git-Sovereign directly. Every call enters through Genesis, risk/owner-evidence assessment where required, GateOne authorization, downstream receipt validation, and the read-only adapter.

## Default-Deny Contract

- Read-only inspection is the default capability.
- Branch creation requires an explicit repository-scoped capability.
- File writes require path allowlists and explicit approval.
- Push, merge, deletion, deployment, force update, and protected-branch mutation are separate capabilities and require a separate human approval.
- No token or credential is written to SCAR.
- Missing receipt, stale policy epoch, mismatched repository, or unknown operation returns **DENY**.

## Repository Layout

```
Git-Sovereign/
├── README.md                          ← this file
├── docs/
│   ├── PARALLEL12_ADAPTER_CONTRACT.md ← the integration contract
│   └── CRYPTO_PROFILE.md              ← BLAKE3-512 ledger profile
│   └── FIX_DEVICE_ID_FORMAT.md
├── integration/
│   └── sovereignty-pipes/             ← ten-pipe shared integration contract
│       ├── README.md
│       └── company-pipes.json
├── provenance/
│   ├── license-integrity.json
│   └── ownership-manifest.json
├── scar/
│   └── enroll_merkle.jsonl            ← SCAR enrollment seed
├── LICENSES/
│   └── SOVEREIGNTY-LICENSE-2.2.2.md   ← draft license candidate
├── All GitSovereign projects skeleton .zip
└── GitSovereign-updated.zip
```

## Implementation Status

**READ-ONLY ADAPTER IMPLEMENTED — PRODUCTION BINDING NOT YET VERIFIED.**

The append-only evidence ledger is executable and uses BLAKE3-512 with a pinned noble-hashes source commit and known-vector tests. It verifies canonical serialization, sequence, previous-hash linkage, tamper detection, lock handling, and private file permissions.

`backend/git-operation-adapter.js` now implements a narrow read-only Git surface (`status`, `log`, `branch_list`) using `execFile` with fixed argument construction and no shell. Every call requires:
- the existing GateOne CLI verifier, validating the Genesis v3 envelope, exact task payload, raw BLAKE3-512 digest, ML-DSA-87 signature, `git-sovereign` audience, capability, scopes, expiry, and replay state;
- independently verified key metadata with `key_class: "machine"`;
- a durable signed SCAR recorder that returns a BLAKE3-512 event hash and signature and verifies its chain.

The adapter records request and result evidence around each operation. Write, push, merge, delete, force-update, and deployment operations are not exposed.

The GitSovereign BLAKE3 evidence ledger is an integrity hash chain only; it is not a signature, Merkle proof, remote anchor, or authorization authority. The new adapter has unit coverage, but production remains **BLOCKED** until the real GateOne verifier, machine-key metadata provider, signed SCAR recorder, and repository allowlist are bound by the runtime and verified end to end. Tests using injected test doubles do not establish production binding.

## GateOne verifier configuration

The adapter's default verifier invokes the existing GateOne `scripts/verify_authorization_receipt.py` CLI with a bounded subprocess, no shell, and the `git-sovereign` audience. It does not implement a second ML-DSA verifier.

Trusted local provisioning must configure:
- `GATEONE_REPO_ROOT` — absolute path to the existing GateOne checkout.
- `GATEONE_MLDSA87_PUBLIC_KEY_B64` — owner-authorized receipt verification key.
- `GATEONE_TRUST_DB_PATH` — persistent GateOne replay/trust database.
- `OQS_INSTALL_PATH` — liboqs installation path.
- Optional `GATEONE_RECEIPT_VERIFIER_PATH`, `GATEONE_PYTHON`, and `GATEONE_VERIFY_TIMEOUT_SECONDS`.

These values are process configuration and are never accepted from an operation request. Missing trust configuration denies execution. The adapter still requires separately provisioned machine-key metadata, a durable signed SCAR recorder, and a repository allowlist.

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Contract + provenance + SCAR seed |
| `integration/lifecycle-contract-v1-20261222` | GateOne receipt and Genesis v3 runtime binding |
| `agent/license-2.2.2-rollout` | Sovereignty License 2.2.2 staging |
| `agent/sovereignty-pipe-integration` | Company pipe integration boundaries |

## License

Sovereignty License 2.2.2 (draft candidate — see `LICENSES/SOVEREIGNTY-LICENSE-2.2.2.md`).

## Provenance

- Ownership manifest: `provenance/ownership-manifest.json`
- License integrity record: `provenance/license-integrity.json`
- SCAR enrollment seed: `scar/enroll_merkle.jsonl` (**UNSIGNED**; `signed: false`, `entry_hash: pending`)

No credentials. No tokens. No silent uploads. Design intent: authority is explicit, evidence is append-only, and the default answer is no. Runtime capabilities remain limited to the verified components above.

## SSDF enforcement status — 2026-12-29

The policy-hash-boundary branch corrects the SSDF workflow so both `pull_request` and `push` include the exact `main` branch, and runs `scripts/ssdf_control_gate.py` against the checked-out repository. The control gate checks required artifacts, read-only permissions, guard wiring, and the main-branch trigger.

The separate 42-task watchdog remains **BLOCKED** while any control is `UNPROVEN`, `BLOCKED`, or `NOT_RUN`. A structural gate PASS is not SSDF conformance. Earlier [PR #11](https://github.com/AppelJr/GitSovereign/pull/11) and [PR #10](https://github.com/AppelJr/GitSovereign/pull/10) logs show the blocked task states. Do not weaken or relabel them to obtain a green result. [PR #20](https://github.com/AppelJr/GitSovereign/pull/20) remains unmerged pending the newly triggered enforcement run and actual control evidence.

The newly triggered [SSDF Enforcement run 52645397344](https://github.com/AppelJr/GitSovereign/actions/runs/52645397344) confirms that the structural control gate passed, both main-branch triggers were detected, the BLAKE3 known vector and secret scanner passed, and all 12 evidence-ledger tests passed. The separate 42-task watchdog returned **BLOCKED**: tasks remain `UNPROVEN`, `BLOCKED`, or `NOT_RUN`, including a required governance scan directory that is absent. The failing PR check is therefore the expected fail-closed result—not permission to relabel the controls or claim SSDF conformance. [PR #20](https://github.com/AppelJr/GitSovereign/pull/20) remains unmerged.


## SCAR device-signature evidence — 2026-12-29

**Correction: the owner-provided device event is signed and its Ed25519 signature was successfully verified. It must not be described as unsigned, awaiting signature, or signature-unverified.**

Evidence supplied from the owner's iSH terminal:

- Evidence reference: `device-scar-001` (event timestamp `2026-12-11T14:03:00Z`).
- Signature: SSHSIG / Ed25519, namespace `scar`; detached signature file `event.json.sig`.
- Verification: `ssh-keygen -Y verify` returned `Good "scar" signature for Derek` with key fingerprint `SHA256:SJnfIL40HIANkOq52twnHOpAkPMvfVTppFPN8hfDRq0` — **PASS**.
- Event-byte digest: SHA-256 `5f871b11155e1c0f3240766b58960213644a63e1cdd99490f0ab5a86c5af8f25`; `sha256sum -c` returned `event.json: OK` — **PASS**.
- Bundle integrity: `bundle.sha256` verification returned OK for `event.json`, `event.json.sig`, `allowed_signers`, and `verification.txt` — **PASS**.

These results establish the signature and the listed SHA-256 file-integrity checks for the supplied device evidence. They do **not** establish other properties:

| Property | Evidence status |
|---|---|
| Device event Ed25519 signature | **SIGNED / VERIFIED — PASS** |
| Event and bundle SHA-256 integrity checks | **PASS** |
| Provider token/billing measurement | **PENDING_MEASUREMENT** (event payload) |
| Persistent SCAR ledger append/read-back | **NOT_ESTABLISHED** |
| BLAKE3 event hash / chain finalization | **NOT_ESTABLISHED** |
| Merkle inclusion proof | **NOT_ESTABLISHED** |
| ML-DSA-87 signature on this SCAR event | **NOT_ESTABLISHED** |
| ML-DSA-87 + Ed25519 dual-signature on this SCAR event | **NOT_ESTABLISHED** |

Do not transfer the Ed25519 PASS to ledger persistence, BLAKE3, Merkle, ML-DSA-87, or ULPA accounting. Conversely, do not downgrade this verified Ed25519 signature to `UNSIGNED` because those separate controls remain open. GateOne task-authorization ML-DSA-87 evidence is a distinct artifact and is not proof of ML-DSA-87 signing of this SCAR event.

Provenance note: this status records the owner's supplied terminal transcript; it is not a claim that this repository independently re-ran verification or that the event has been appended to a repository ledger. Preserve the original event bytes and signature unchanged.
