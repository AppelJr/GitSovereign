# Git-Sovereign Cryptographic Profile

## Evidence ledger

- Hash algorithm: BLAKE3-512.
- Output: 64 bytes / 128 lowercase hexadecimal characters.
- Canonicalization: recursively sorted JSON object keys; compact JSON serialization; UTF-8.
- Event link: each event contains its sequence number, previous event hash, timestamp, event body, and current event hash.
- Default path: `backend/evidence/evidence.log.blake3-512.jsonl`.
- File and lock permissions: owner-only (0600); ledger directory owner-only (0700).

## Implementation source

The ledger uses the pure-JavaScript BLAKE3 implementation from `paulmillr/noble-hashes` version `2.5.0`, pinned as a Git submodule at commit `c8d739c12a1cde9b4431b3f3115a3fa2282479dc`. The upstream annotated tag `2.5.0` is signed and GitHub reports the tag signature as verified.

- Upstream: https://github.com/paulmillr/noble-hashes
- Pinned source: `vendor/noble-hashes`
- License: MIT (upstream license file is retained in the submodule).

## Migration boundary

The new default file name is deliberately separate from the historical `evidence.log.jsonl` path. Existing SHA-256 ledgers are not rewritten or silently reinterpreted. Preserve them as legacy evidence and verify them with the matching historical verifier. New BLAKE3-512 events are appended only to the versioned BLAKE3 ledger.

## What this proves — and does not prove

A passing ledger verification proves the local canonical hash chain is internally consistent. It does not prove:

- ML-DSA-87 or Falcon signatures over the ledger;
- a Merkle root or inclusion proof;
- a remote timestamp or independent anchor;
- hardware-backed anti-rollback protection;
- GateOne authorization for repository operations.

Genesis v3 task digests are raw 128-character lowercase BLAKE3-512 hex; SHA-256 task digests and prefixed aliases are rejected. GateOne authorization receipts are verified through the existing GateOne CLI using BLAKE3-512 + ML-DSA-87 and the `git-sovereign` audience. Git-Sovereign remains an execution adapter, never an authority. Production remains BLOCKED until the owner-provisioned GateOne trust configuration, machine-key provider, durable signed SCAR recorder, and independent end-to-end binding are verified.
