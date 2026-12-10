# Change Note — Dual-owner governance contract

- **Change ID:** GS-OPENAI-GOV-20261209-01
- **Actor / lane:** OpenAI provider lane / `provider/openai-lane-v1.0.0`
- **Owner authorization:** User instruction in this conversation: “Add this to GitSovereign” followed by the dual-owner, lane-isolation, sticky-note, undo/redo governance requirements. Scope is limited to adding the governance contract and linking it from the integration README.
- **Machine-side authorization:** NOT_VERIFIED. The repository connector credential was used only to apply the explicitly requested branch-scoped file changes; no separate machine-owner cryptographic key challenge was executed or claimed.
- **Repository:** `AppelJr/GitSovereign`
- **Base branch:** `main` (read-only; no writes made there)
- **Working branch:** `provider/openai-lane-v1.0.0`
- **Base commit:** `8fee5531ac8e92c3228f0a19d2c5cdac60eb5237`
- **Resulting branch head at note creation:** `f54aa19c78f765eae727ea309d2b8270bec7f093`
- **Target paths:**
  - `governance/DUAL-OWNER-CHANGE-CONTROL.md` (new)
  - `integration/sovereignty-pipes/README.md` (updated)

## Purpose

Record the Human Owner / Machine Owner separation, DevAssist420 coordination boundary, default-deny rule, provider lane isolation, no-main rule, and two-sided editable change-note lifecycle with exact undo/redo expectations.

## Before state

- Base commit: `8fee5531ac8e92c3228f0a19d2c5cdac60eb5237`
- Governance document: absent at base commit.
- Integration README prior blob on the working branch before the governance link: `14eaa75525640f416672bafb27ec85144f4e3b18`.
- Integration README original blob at initial branch integration: `47ecf6d879b7c4a972625db00d08d723ab1763a3`.

## Applied state

- Governance document added in commit `23b27c97abe09e65d069fb81779717e947f276e3`.
- Integration README linked to the governance document in commit `f54aa19c78f765eae727ea309d2b8270bec7f093`.
- Current README blob after update: `02a5a505f9ff4f06876ad63ebb1136c33a9ba17f`.
- PR: https://github.com/AppelJr/GitSovereign/pull/3

## Diff summary

- Add one governance policy document.
- Add one governance link and scope statement to the integration README.
- No application runtime, provider adapter, credentials, workflow permissions, default branch, or other provider lane was changed by this governance-only contribution.

## Undo

On the same working branch, and only after explicit Human Owner instruction:
1. Delete `governance/DUAL-OWNER-CHANGE-CONTROL.md` using its current blob SHA.
2. Restore `integration/sovereignty-pipes/README.md` from base commit `8fee5531ac8e92c3228f0a19d2c5cdac60eb5237` (or restore the exact recorded pre-link content from blob `14eaa75525640f416672bafb27ec85144f4e3b18` if retaining other lane changes is required).
3. Preserve this note and the Git history. Do not force-push or reset shared history.
4. If the README has since changed, stop and reconcile instead of overwriting newer edits.

## Redo

Only after explicit Human Owner instruction:
1. Re-add the exact governance document content from the recorded change commit `23b27c97abe09e65d069fb81779717e947f276e3`.
2. Reapply the governance section to the current integration README without overwriting unrelated newer changes.
3. Run the applicable validation and record the new commit SHA and evidence. Do not assume the old test result applies to the new commit.

## Validation and evidence

- File writes on the dedicated branch: **PASS** (GitHub returned commit SHAs above).
- PR remains open: **PASS** (observed through GitHub).
- Main/default branch writes: **NONE**.
- Governance policy runtime enforcement: **NOT_RUN / NOT_IMPLEMENTED**. This is a written contract, not an active authorization mechanism.
- Machine-owner key challenge: **NOT_VERIFIED**.
- SCAR receipt: **NOT_RECORDED** in this change note.
- CI for the resulting head: **NOT_RUN / PENDING_VERIFICATION** at note creation.
- No merge, deployment, provider activation, or live API call was performed.

## Status

**APPLIED — REVIEW REQUIRED.** The Human Owner retains acceptance, rejection, undo, redo, and merge authority.
