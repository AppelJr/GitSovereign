# OpenAI Provider Lane v1.0.0

Independent adapter for the official OpenAI Responses API. This lane is isolated from the xAI/Grok, Anthropic, GitHub, and DuckAI lanes.

## Boundary

- Provider identity: `openai-api` / `openai` / `openai-responses`.
- Output classification is always `UNTRUSTED_PROPOSAL`.
- The provider has no policy, GateOne, Git, deployment, or tool-execution authority.
- No automatic fallback, shared credentials, or shared memory namespace.
- API credentials are never accepted in the request envelope or message content.
- Requests set `store: false`.
- Evidence append is mandatory and fail-closed.
- Live network transport is intentionally disabled. `executeLive()` records a deny event and throws.

## API compatibility

The adapter builds a POST envelope for `https://api.openai.com/v1/responses` with `model`, role/content input messages, `store: false`, and `stream: false`. It normalizes only completed Responses API objects and rejects missing output, identity mismatch, incomplete responses, or credential-like output.

This module does not claim to access ChatGPT's internal inference runtime or the current ChatGPT conversation. It is an OpenAI API integration boundary.

## Runtime wiring

Construct the adapter with a synchronous, durable evidence append function. The Git-Sovereign evidence ledger can be supplied by the host:

```js
const { EvidenceLedger } = require('../../../../backend/evidence/ledger');
const { createOpenAIAdapter } = require('./adapter');

const ledger = new EvidenceLedger();
const adapter = createOpenAIAdapter({
  appendEvidence: (event) => ledger.append(event)
});
```

The path above is relative to this provider directory. The ledger provides local BLAKE3-512 hash chaining; it is not a digital signature, remote anchor, GateOne authorization, or independent SCAR verification.

## Activation status

`IMPLEMENTED_OFFLINE_ONLY_NOT_ACTIVATED`.

Activation requires a separately reviewed transport implementation, owner-approved credential provisioning, per-lane egress policy, task-bound GateOne authorization, durable SCAR receipt verification, and runtime/watchdog tests. No API call is made by this adapter.
