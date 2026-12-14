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
│   ├── CRYPTO_PROFILE.md              ← BLAKE3-512 ledger profile
│   ├── DEPLOYMENT.md                  ← domain + TLS path to live PWA
│   └── FIX_DEVICE_ID_FORMAT.md
├── frontend/                          ← local PWA shell (dashboard, builder, voice, evidence)
├── backend/
│   └── evidence/ledger.js             ← append-only BLAKE3-512 evidence ledger
├── integration/
│   └── sovereignty-pipes/             ← ten-pipe shared integration contract
├── provenance/
│   ├── license-integrity.json
│   └── ownership-manifest.json
├── scar/
│   └── enroll_merkle.jsonl            ← SCAR enrollment seed
├── tests/
│   └── evidence-ledger.test.js
└── LICENSES/
    └── SOVEREIGNTY-LICENSE-2.2.2.md
```

## Implementation Status (2026-12-14)

| Component | Status |
| --- | --- |
| Evidence ledger (`backend/evidence/ledger.js`) | **LIVE** — BLAKE3-512, canonical serialization, sequence + previous-hash chain, lock, 0o600 permissions, known-vector tests |
| Frontend PWA shell (`frontend/`) | **PRESENT** — dashboard, builder, voice, repos, evidence views; local/offline mode |
| Deployment docs (`docs/DEPLOYMENT.md`) | **PRESENT** — domain → DNS → Certbot/own CA → nginx |
| Git operation adapter API | **BLOCKED** — no live repo mutate path until GateOne receipt verifier, path allowlists, and end-to-end tests exist |
| Public HTTPS installable PWA | **OWNER ACTION** — requires your domain, DNS, and real cert; cannot be issued from this repository alone |

The ledger is an integrity mechanism, not a signature, remote anchor, or authorization authority. Git ops stay blocked until the gate path is real. That is accurate status, not a permanent “not ready” label on finished work.

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Contract + provenance + SCAR seed |
| `integration/parallel-12` | Parallel-12 adapter contract definition |
| `agent/license-2.2.2-rollout` | Sovereignty License 2.2.2 staging |
| `agent/sovereignty-pipe-integration` | Company pipe integration boundaries |
| `docs/readme-status-accuracy-20261214` | Status table aligned to current code |

## License

Sovereignty License 2.2.2 (draft candidate — see `LICENSES/SOVEREIGNTY-LICENSE-2.2.2.md`).

## Provenance

- Ownership manifest: `provenance/ownership-manifest.json`
- License integrity record: `provenance/license-integrity.json`
- SCAR enrollment: `scar/enroll_merkle.jsonl`

No credentials. No tokens. No silent uploads. Authority is explicit, evidence is append-only, and the default answer is no.
