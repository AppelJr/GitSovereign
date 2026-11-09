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

The current repository root contains documentation and SCAR artifacts but no
reviewable source adapter API. This branch records the integration contract
without inventing a new executable Git implementation. The adapter remains
BLOCKED until the source module and tests are restored or identified.
