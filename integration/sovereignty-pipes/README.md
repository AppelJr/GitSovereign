# Sovereignty Company Pipes — Integration Contract

This repository participates in `SOVEREIGNTY_COMPANY_PIPES/1.0`. This is a shared contract and wiring map, not proof runtime adapters are active. Each lane remains fail-closed until its real adapter, task-bound authorization, egress policy, tests, and SCAR receipt pass.

- Ten isolated company pipes; five identities named, five unassigned and unable to execute.
- DevAssist420 is a separate translator/coordinator, never authority.
- GateOne and Sovereignty-AI-Gate own authorization/policy decisions.
- Honeypot is isolated from production credentials and trusted data.
- Watchdog is independent and read-only.
- SCAR records attributed, append-only evidence.
- LOCAL/HYBRID/ONLINE require explicit policy and per-lane egress allowlists.

No pipe is marked live by this file. Unknown identity, missing contracts, failed syntax/tests, stale source SHA, or missing authorization means DENY.

## OpenAI provider lane

The OpenAI Responses API adapter now exists at `providers/openai/adapter.js`, with its identity manifest and offline contract tests. Registry state is `IMPLEMENTED_OFFLINE_ONLY_NOT_ACTIVATED`. The adapter builds and validates Responses API envelopes, enforces the OpenAI-specific identity and credential boundary, sets `store: false`, and requires synchronous durable evidence append. Live HTTP transport remains disabled; no OpenAI API key is stored or used by this repository change. See [the lane README](providers/openai/README.md).

## Current Genesis / GateOne handoff boundary

Genesis v3 defines the BLAKE3-512 + ML-DSA-87 task envelope. GateOne verifies that envelope and can issue a short-lived signed authorization receipt after an ALLOW decision when an owner-controlled signer callback is supplied. Sovereignty-AI-Gate verifies the receipt and applies its task-bound route policy. DevAssist420 has a local receipt verifier and one-use replay ledger.

Git-Sovereign does not yet contain a Git operation adapter or receipt verifier. The contract remains **BLOCKED** for all Git operations. The BLAKE3-512 evidence ledger is implemented, but it is not a substitute for GateOne authorization or an immutable SCAR/Merkle anchor.

## Dual-owner change governance

All repository participants are bound by [Dual-Owner, Lane-Isolated Change Governance](../../governance/DUAL-OWNER-CHANGE-CONTROL.md). Repository access is capability, not permission. The default is no action without explicit task-scoped authorization. Each agent stays on its own branch; protected/default branches are never write targets. Every mutation requires a two-sided review record with the exact before/after state, diff, undo, redo, validation evidence, and Human Owner acceptance. This PR's scope is limited to the OpenAI lane and the governance contract; it does not authorize merge, main-branch changes, or live provider activation.
