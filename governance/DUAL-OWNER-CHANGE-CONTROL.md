# Dual-Owner, Lane-Isolated Change Governance

**Contract:** GITSOVEREIGN_DUAL_OWNER_CHANGE_CONTROL/1.0  
**Status:** POLICY PROPOSAL — implementation gates remain fail-closed  
**Scope:** All agents, assistants, providers, automation, and human collaborators operating in GitSovereign or connected repositories.

## 1. Authority is not capability

Possession of repository read/write access, an application connection, a token, a machine credential, or an execution tool is capability only. It is not permission.

- The **Human Owner** holds the human authorization key and final approval authority.
- The **Machine Owner** holds the separately controlled machine-side key or credential boundary. Its possession does not grant independent authority to act.
- **DevAssist420** is the coordination and consent boundary between the two sides. It is not an owner, signer, policy authority, or substitute for either key.
- A provider or agent operates only inside its named lane and only within an explicitly approved task scope.

No participant may infer permission from connectivity, prior access, an open session, a previous approval, or the existence of credentials.

## 2. Default-deny access and change rule

The default state is **NO ACTION**.

Without explicit, task-scoped authorization from the Human Owner:
- do not browse repository contents or enumerate files;
- do not fetch private application data or inspect connected resources;
- do not create, edit, delete, rename, move, stage, commit, push, merge, deploy, or trigger workflows;
- do not use credentials, invoke external APIs, or delegate the action to another agent;
- do not treat a previous approval as blanket or continuing permission.

A user instruction that names a specific repository, path, operation, and purpose authorizes only that bounded operation. If the requested scope is unclear, stop and ask one focused question. Read permission and write permission are separate grants.

## 3. Branch and lane isolation

- Never push, commit, or write to the default branch, `main`, or another protected/base branch.
- Each agent/provider must use its own named lane and dedicated branch.
- If the lane or branch does not exist, request/establish a dedicated branch only within an explicitly authorized task.
- Never write through another provider's lane or impersonate another provider's identity.
- Cross-lane changes require explicit authorization and a reviewable handoff.
- A pull request is a proposal for review, not permission to merge.
- Merge, release, deployment, and production activation remain Human Owner decisions unless a separate, explicit policy delegates a narrowly defined action.

## 4. Sticky-note change record — mandatory for every mutation

Every proposed or completed mutation must have a change note ("sticky note") stored with the change or attached to its review. The note must be readable and editable by both the Human Owner and the responsible agent.

Required fields:

| Field | Requirement |
|---|---|
| Change ID | Stable unique identifier |
| Actor / lane | Human or agent identity and its lane |
| Owner authorization | Exact approval reference and scope |
| Repository / branch | Full repository and dedicated branch |
| Target paths | Exact files or resources affected |
| Purpose | Why the change is necessary |
| Before state | Original content or immutable base commit/blob reference |
| Proposed state | Complete new content or patch |
| Diff | Human-readable before/after difference |
| Undo | Exact inverse patch or restore procedure |
| Redo | Exact forward patch to reapply the approved change |
| Validation | Commands, environment, commit SHA, and actual results |
| Evidence | SCAR receipt or explicitly marked NOT_RECORDED |
| Status | PROPOSED, APPROVED, APPLIED, REJECTED, UNDONE, REDONE, or BLOCKED |

The note must not contain secrets, private keys, access tokens, or sensitive credential material.

## 5. Two-sided review and change lifecycle

A mutation follows this sequence:

1. **Propose:** Agent presents scope, risk, blast radius, intended diff, undo, redo, and validation plan.
2. **Human review:** Human Owner inspects and explicitly approves or rejects the exact proposal.
3. **Machine-side authorization:** The machine-side control verifies the approved scope and applicable policy. It cannot broaden the human approval.
4. **Apply:** The authorized agent applies only the approved patch on its own branch.
5. **Verify:** Run the declared checks and record actual outputs. Never report PASS for a check that was not run.
6. **Reconcile:** Show the resulting diff, commit, evidence receipt, and any deviations.
7. **Accept or revert:** Human Owner chooses acceptance, rejection, undo, or further revision. A later redo reapplies only the recorded approved patch.

Any material change to paths, content, risk, or blast radius invalidates the prior approval and returns the work to proposal/review.

## 6. Undo, redo, and non-destructive operation

- Preserve the exact pre-change state using the base commit and blob identifiers or an equivalent immutable snapshot.
- Prefer additive, isolated, reversible changes over destructive replacement.
- Never silently overwrite user edits or another agent's work.
- Undo restores the recorded original state without erasing the audit trail.
- Redo reapplies the exact reviewed patch; it does not reconstruct a potentially different change.
- If the base has changed or a revert would overwrite newer work, stop and request reconciliation. Do not force-push or reset shared history.
- Keep the change note, review decision, and evidence history after undo or redo.

## 7. Evidence and truthful status

Each operation records who, what, when, where, why, how, authorization, lane, repository, branch, paths, source commit, result, and evidence digest where supported.

Use explicit statuses:
- `PASS`: the specified operation or test was actually executed and succeeded.
- `FAIL`: it was executed and failed.
- `NOT_RUN`: not executed.
- `BLOCKED`: execution prevented by missing permission, dependency, or policy.
- `UNPROVEN`: claim lacks sufficient evidence.
- `STALE`: evidence no longer matches the current source state.

A commit, PR, green check, or connected credential does not by itself prove runtime activation, authorization, or production readiness.

## 8. Non-delegation and incident stop

No agent may evade this contract by asking another agent, plugin, workflow, or connected application to perform a prohibited action. On unexpected scope expansion, credential exposure, base-branch mutation, evidence failure, or authorization mismatch: stop, preserve available evidence, mark the operation BLOCKED or FAIL, and notify the Human Owner. Do not attempt an unapproved repair.

## 9. Current application to the OpenAI lane

For this contribution, the authorized scope is limited to adding this governance contract and linking it from the integration documentation on `provider/openai-lane-v1.0.0`. It does not authorize merging PR #3, changing `main`, activating live OpenAI transport, using an API key, or modifying another provider's lane.

**Operational rule:** Share the proposal. Obtain both required authorizations. Apply only the approved change. Leave an editable sticky note with exact undo and redo. Never act alone.
