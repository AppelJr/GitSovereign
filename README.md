[![Quart App CI](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/Quart.yml/badge.svg)](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/Quart.yml) [![Python CI](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/python-ci.yml/badge.svg)](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/python-ci.yml) [![CI](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/ci.yml/badge.svg)](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/ci.yml) [![Repository Watchdog](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/repository-watchdog.yml/badge.svg)](https://github.com/Sovereignty-0ne/GitSovereign/actions/workflows/repository-watchdog.yml)
# Git-Sovereign

Target governed repository-operation adapter for the Parallel-12 sovereign stack. The current runtime implements a BLAKE3-512 evidence ledger and an offline OpenAI request/response adapter; it does not yet expose Git repository inspection or mutation endpoints.

Git-Sovereign is **not** an authorization authority. It never decides who may act. It executes narrow, pre-authorized Git operations and returns structured evidence. All authority flows through the chain above it. All proof flows through the chain below it.

## Target Stack (Integration Contract — Not a Live Call Path)

```
Genesis ──────── emits immutable TaskEnvelopes
   │
GateOne ──────── verifies requester + capability
   │
Sovereignty-AI-Gate ─ issues task-bound authorization decision
   │
Risk Engine ──── evaluates operation scope + runtime conditions
   │
Git-Sovereign ── receives narrow operation request + verified
   │               authorization receipt + evidence references
   │               returns structured result + commit/tree identifiers
   │
SCAR ─────────── records request, decision, repository identity,
                   result, and evidence references
```

## Required Call Path (Not Yet Wired)

1. **Genesis** supplies an immutable task envelope and target repository identity.
2. **GateOne** verifies the authenticated requester and capability.
3. **Sovereignty-AI-Gate** issues the task-bound authorization decision.
4. **Risk Engine** evaluates operation scope and runtime conditions.
5. **Git-Sovereign** receives a narrow operation request plus the verified authorization receipt and evidence references.
6. **Git-Sovereign** returns a structured result and commit/tree identifiers.
7. **SCAR** records the request, decision, repository identity, result, and evidence.

The model router must never invoke Git-Sovereign directly. Every call enters through Genesis.

## Default-Deny Contract (Runtime Adapter Not Yet Implemented)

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

<badge color="success">VERIFIED COMPONENT</badge> **BLAKE3-512 evidence ledger**

- Source: `backend/evidence/ledger.js`.
- Current main commit reviewed: `3b9dfe66bf21e8c3d8ecf009c6fc7042ec66ba90`.
- CI run #54: success.
- Evidence-ledger tests: **12 passed, 0 failed**.
- OpenAI provider request/response contract tests: **8 passed, 0 failed**.
- The ledger verifies canonical JSON, official BLAKE3 empty-input vector, sequence, previous-hash linkage, tamper detection, lock handling, symlink rejection, incomplete-record rejection, and private file permissions.
- The ledger is an integrity hash chain only. It is not a digital signature, Merkle proof, remote anchor, GateOne authorization, or independent SCAR verifier.

<badge color="warning">NOT IMPLEMENTED</badge> **Git repository inspection adapter**

- No Git operation API is present in the current runtime.
- Read-only inspection is the intended default capability, but no live `status`, `log`, `diff`, or `show` endpoint is exposed.
- The GateOne task-bound receipt verifier is not integrated into this repository.
- No repository operation is claimed live. The target contract remains non-executable until receipt verification, repository identity binding, operation allowlists, and end-to-end tests are implemented.

**Provider lane status**

- OpenAI request/response adapter: implemented for offline request construction and response normalization; 8 contract tests passed.
- OpenAI live transport: explicitly disabled; `executeLive()` denies with `LIVE_TRANSPORT_NOT_ENABLED`.
- Anthropic, xAI, GitHub, DuckAI lanes: adapter binding required; no live provider call is claimed.
- Unassigned company lanes: fail closed.

**Write and deployment boundary**

Push, merge, file writes, branch deletion, force updates, protected-branch changes, and deployment are not exposed by this repository. These operations require separate owner-authorized capabilities and are outside the current read-only inspection target.

**Other workflow evidence**

- Quart App CI #51: success.
- Python CI #52: success.
- Repository Watchdog #33: success.
- `ci-sovereign.yml` is manual-dispatch only; no run is claimed here.

The current status and evidence boundaries are maintained in [Implementation Status](docs/IMPLEMENTATION_STATUS.md).

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Contract + provenance + SCAR seed |
| `integration/parallel-12` | Parallel-12 adapter contract definition |
| `agent/license-2.2.2-rollout` | Sovereignty License 2.2.2 staging |
| `agent/sovereignty-pipe-integration` | Company pipe integration boundaries |

## License

Sovereignty License 2.2.2 (draft candidate — see `LICENSES/SOVEREIGNTY-LICENSE-2.2.2.md`).

## Provenance

- Ownership manifest: `provenance/ownership-manifest.json`
- License integrity record: `provenance/license-integrity.json`
- SCAR enrollment seed: `scar/enroll_merkle.jsonl` (**UNSIGNED**; `signed: false`, `entry_hash: pending`)

No credentials. No tokens. No silent uploads. Design intent: authority is explicit, evidence is append-only, and the default answer is no. Runtime capabilities remain limited to the verified components above.
