# 5W1H Event Receipt Contract v1

GitSovereign records repository operations and their evidence. Repository inspection is read-only by default; writes require an authorized capability.

Each event uses the shared schema at `schemas/5w1h-event-receipt-v1.schema.json`.

| Field | Meaning |
|---|---|
| who | Actor or accountable process |
| what | Exact repository operation |
| when_utc | UTC RFC 3339 timestamp |
| where | Repository, ref, path, or resource |
| why | Purpose or triggering condition |
| how | Git operation and execution path |

Every receipt also records the task-bound authorization decision and scope, memory/network observability, changed files, result, and evidence references. Unknown observations remain explicit; they are never converted into a successful result.

A PASS requires evidence for the repository operation itself. A digest or schema-valid receipt alone does not establish authorization or successful execution.
