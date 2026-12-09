# Parallel-12 Git-Sovereign Adapter Contract

## Purpose

Git-Sovereign is the governed repository-operation adapter. It is not an
authorization authority and must not be invoked directly by the model router.

## Required call path

1. Genesis supplies an immutable task envelope and target repository identity.
2. GateOne verifies the authenticated requester and capability.
3. Sovereignty-AI-Gate issues the task-bound authorization decision.
4. Risk Engine evaluates operation scope and runtime conditions.
5. Git-Sovereign receives a narrow operation request plus the verified
   authorization receipt and evidence references.
6. Git-Sovereign returns a structured result and commit/tree identifiers.
7. SCAR records the request, decision, repository identity, result, and evidence.

## Default deny

- Read-only inspection is the default capability.
- Branch creation requires an explicit repository-scoped capability.
- File writes require path allowlists and explicit approval.
- Push, merge, deletion, deployment, force update, and protected-branch
  mutation are separate capabilities and require a separate human approval.
- No token or credential is written to SCAR.
- Missing receipt, stale policy epoch, mismatched repository, or unknown
  operation returns DENY.

## Implementation status

The repository contains a reviewable BLAKE3-512 append-only evidence ledger in `backend/evidence/ledger.js`, with known-vector and tamper-detection tests. The ledger is an integrity hash chain, not a signature, Merkle proof, remote anchor, or authorization system.

The Git operation adapter API is still absent. This branch does not invent Git execution endpoints or claim a working repository-operation adapter. Git operations remain **BLOCKED** until the real adapter is restored or implemented with task-bound GateOne receipt verification, path allowlists, operation-specific capabilities, and independent tests.


## GateOne receipt profile

Git-Sovereign must accept only a GateOne-issued `sovereignty.gate.authorization.v1` receipt with:

- BLAKE3-512 digest over the canonical unsigned receipt.
- ML-DSA-87 signature over the 64-byte digest.
- Issuer `gateone`, audience `git-sovereign`, task ID, authorization ID, actor ID, capability ID, explicit scopes, policy hash, issue time, and expiry.
- One-use replay protection per authorization ID and audience.

Genesis provenance is not authorization. A Genesis approval ID, a caller-supplied boolean, or an object exposing `isValidFor()` is not a verified Gate receipt. Git-Sovereign must not issue or modify authority receipts.

## Evidence boundary

The ledger now hashes canonical event bodies with BLAKE3-512 and verifies sequence and previous-hash linkage. It does not sign events, create a Merkle tree, or remotely anchor the head. Those are separate SCAR requirements and must not be inferred from a passing hash-chain test.
