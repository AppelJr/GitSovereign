# Parallel-12 Git-Sovereign Adapter Contract

## Purpose

Git-Sovereign is the governed repository-operation adapter. It is not an
authorization authority and must not be invoked directly by the model router.

## Required call path

1. Genesis supplies an immutable task envelope and target repository identity.
2. GateOne verifies the authenticated requester, Genesis v3 BLAKE3-512 envelope, target, capability, policy, approval, expiry, and replay binding, then issues the sole final task-bound authorization receipt.
3. Sovereignty-AI-Gate verifies/consumes the GateOne receipt; it is not an independent authorization issuer.
4. Risk Engine returns a typed risk assessment bound to the same task digest and target; its status is not an ALLOW decision.
5. Git-Sovereign receives a narrow operation request plus the verified
   authorization receipt and evidence references.
6. Git-Sovereign returns a structured result and commit/tree identifiers.
7. GateOne signed SCAR records the authorization and execution evidence. GitSovereign's BLAKE3-512 ledger records repository-operation integrity only; it is not a signature or authorization authority.

## Default deny

- Read-only inspection is the intended first capability; it is not currently exposed by a live adapter.
- Branch creation requires an explicit repository-scoped capability.
- File writes require path allowlists and explicit approval.
- Push, merge, deletion, deployment, force update, and protected-branch
  mutation are separate capabilities and require a separate human approval.
- No token or credential is written to SCAR.
- Missing receipt, stale policy epoch, mismatched repository, or unknown
  operation returns DENY.

## Implementation status

The repository contains a BLAKE3-512 append-only evidence ledger in `backend/evidence/ledger.js`. On main commit `3b9dfe66bf21e8c3d8ecf009c6fc7042ec66ba90`, CI run #54 executed 12 ledger tests successfully. The ledger is an integrity hash chain, not a signature, Merkle proof, remote anchor, or authorization system.

The Git operation adapter API and GateOne receipt verifier are **NOT_IMPLEMENTED**. Read-only inspection is the intended first capability, but no live status/log/diff/show endpoint exists. This contract must not be treated as executable or used to route repository operations until a task-bound GateOne receipt verifier, repository identity binding, operation allowlists, and independent end-to-end tests exist.


## GateOne receipt profile

Git-Sovereign must accept only a GateOne-issued `sovereignty.gate.authorization.v1` receipt with:

- BLAKE3-512 digest over the canonical unsigned receipt.
- ML-DSA-87 signature over the 64-byte digest.
- Issuer `gateone`, audience `git-sovereign`, task ID, authorization ID, actor ID, capability ID, explicit scopes, policy hash, issue time, and expiry.
- One-use replay protection per authorization ID and audience.

Genesis provenance is not authorization. A Genesis approval ID, a caller-supplied boolean, or an object exposing `isValidFor()` is not a verified Gate receipt. Git-Sovereign must not issue or modify authority receipts.

## Evidence boundary

The ledger now hashes canonical event bodies with BLAKE3-512 and verifies sequence and previous-hash linkage. It does not sign events, create a Merkle tree, or remotely anchor the head. Those are separate SCAR requirements and must not be inferred from a passing hash-chain test.
