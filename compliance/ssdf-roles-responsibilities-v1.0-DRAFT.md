# GitSovereign Security Roles and Responsibilities v1.0-DRAFT

**Status:** Role model draft; assignments and training records not independently verified.
**Scope:** AppelJr/GitSovereign.

| Role | Accountable duties | Explicit exclusions | Evidence required |
|---|---|---|---|
| Human Owner | Root authority; approves policy, exceptions, merge, release, deployment, disclosure | No inferred consent from CI or model output | Signed, scoped decision with timestamp and scope |
| Repository Administrator | Maintains repository settings, access, rulesets, secrets | Cannot substitute for owner release decision | Settings export, access review, change record |
| Maintainer | Proposes scoped branch changes and remediation | No direct main/deployment authority absent explicit grant | Commit, PR, test evidence |
| Security Reviewer | Independently reviews threat model, dependencies, vulnerabilities, and high-risk changes | Cannot self-certify work they authored | Reviewer identity, review scope, findings and disposition |
| CI Runner | Executes pinned checks against exact source SHA | No authority to approve, merge, deploy, or change policy | Workflow run, job logs, artifact digests |
| Gate / Authorization Service | Verifies identity, capability, policy, lease, receipt, and replay state | Does not own source provenance or human authority | Signed decision receipt and verifier result |
| Execution Adapter | Performs only explicitly authorized Git operations | No policy or authority decisions | Operation receipt bound to request and result |
| Evidence Verifier | Independently validates chain, signatures, provenance, and retention | Does not create authority by recording an event | Verification report and key identity |

## Separation-of-duties rules
- A contributor cannot be the sole independent reviewer of their own change.
- A model, provider, coordinator, CI runner, checklist, or evidence ledger is not an authority root.
- Authentication proves identity; authorization proves permission; provenance records origin/process. They remain separate.
- Merge, release, and deployment are separate decisions.
- Unassigned roles remain unassigned. No staffing or training completion is implied by this matrix.

## Training and assignment register
No named security-review roster, completed training record, or staffed vulnerability-response rotation is asserted by this document. Record those only after the relevant people and records exist.
