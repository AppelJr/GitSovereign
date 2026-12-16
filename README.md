[![Quart App CI](https://github.com/AppelJr/Git-Sovereign/actions/workflows/Quart.yml/badge.svg)](https://github.com/AppelJr/Git-Sovereign/actions/workflows/Quart.yml) [![Python CI](https://github.com/AppelJr/Git-Sovereign/actions/workflows/python-ci.yml/badge.svg)](https://github.com/AppelJr/Git-Sovereign/actions/workflows/python-ci.yml) [![CI](https://github.com/AppelJr/Git-Sovereign/actions/workflows/ci.yml/badge.svg)](https://github.com/AppelJr/Git-Sovereign/actions/workflows/ci.yml) [![Repository Watchdog](https://github.com/AppelJr/Git-Sovereign/actions/workflows/repository-watchdog.yml/badge.svg)](https://github.com/AppelJr/Git-Sovereign/actions/workflows/repository-watchdog.yml)
# Git-Sovereign

Governed repository-operation adapter for the Parallel-12 sovereign stack.

Git-Sovereign is **not** an authorization authority. It never decides who may act. It executes narrow, pre-authorized Git operations and returns structured evidence. All authority flows through the chain above it. All proof flows through the chain below it.

## The Stack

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

## Required Call Path

1. **Genesis** supplies an immutable task envelope and target repository identity.
2. **GateOne** verifies the authenticated requester and capability.
3. **Sovereignty-AI-Gate** issues the task-bound authorization decision.
4. **Risk Engine** evaluates operation scope and runtime conditions.
5. **Git-Sovereign** receives a narrow operation request plus the verified authorization receipt and evidence references.
6. **Git-Sovereign** returns a structured result and commit/tree identifiers.
7. **SCAR** records the request, decision, repository identity, result, and evidence.

The model router must never invoke Git-Sovereign directly. Every call enters through Genesis.

## Default Deny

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

**PARTIALLY IMPLEMENTED — Git operations remain BLOCKED.**

The append-only evidence ledger is executable and now uses BLAKE3-512 with a pinned noble-hashes source commit and known-vector tests. It verifies canonical serialization, sequence, previous-hash linkage, tamper detection, lock handling, and private file permissions.

The Git operation adapter API is still absent. No repository operation is claimed live, and the BLAKE3 ledger is not a signature, Merkle proof, remote anchor, or authorization authority. The adapter remains BLOCKED until a real GateOne receipt verifier, operation-specific capabilities, path allowlists, and end-to-end tests exist.

A contract that pretends to be implemented is worse than one that admits the source is missing. BLOCKED forces the restore before anyone routes through it.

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
- SCAR enrollment: `scar/enroll_merkle.jsonl`

No credentials. No tokens. No silent uploads. Authority is explicit, evidence is append-only, and the default answer is no.


## Device SCAR Evidence Update — 2026-12-15

A December 2026 iSH recovery session recorded a device-side Ed25519 evidence chain. The captured terminal evidence includes successful OpenSSH verification of the `scar-event.json` signature for signer `Derek` under namespace `scar`, plus a tamper test that rejected a modified event. The event and attribution receipt signatures were reported verified in the recovery session. The owner reports that final-seal signature verification was also executed earlier in shell history; the supplied final-seal excerpt captures the SHA3-512 digests and final status output, but not the verifier's `Good "scar" signature` line itself.

Final-seal manifest SHA3-512:

```text
2bea057829a468bd92f502bcd94bc44896c4d211ffea8caa86d27a67672c749cb0306353c278da80a501715ad5b6f4ec7e6d88a352db081ebfe1b4bcf0ce8471
```

Final-seal signature-file SHA3-512:

```text
cb85d1540363e30d1fb693a839d0b0995a054ae3abdf5166d79c962107d54633fef1e7b6c79c43f44d221f2ba002461fbda925209412fd8cee02797b0406c902
```

The recovery dump reports `operations.jsonl` as 21 valid JSON records, including the owner-requested shell-recovery event. These device-side signatures and digests establish evidence for the named artifacts only. They do **not** by themselves prove that this repository's runtime emits signed SCAR records, that a remote/Merkle anchor exists, or that the separate recovery delivery archive was completed. Preserve those distinctions in repository-specific implementation and release claims. The device recovery record also reports `commands.history` absent at its configured path and `scarlog.sh` not persisted; those remain open recovery-tooling items.
