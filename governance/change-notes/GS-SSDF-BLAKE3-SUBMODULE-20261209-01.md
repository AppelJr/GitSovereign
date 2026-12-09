# Change Note — SSDF BLAKE3 submodule checkout repair

- **Change ID:** GS-SSDF-BLAKE3-SUBMODULE-20261209-01
- **Status:** APPLIED — CI VERIFICATION REQUIRED
- **Human authorization:** Explicitly accepted and authorized in this conversation by Human Owner Appel420 / AppelJr.
- **GitHub account constraint:** AppelJr only. All GitHub operations for this change used the AppelJr connection.
- **Repository:** `AppelJr/GitSovereign`
- **Working branch:** `provider/openai-lane-v1.0.0`
- **Protected/default branch:** `main` — read-only; no writes.
- **PR:** https://github.com/AppelJr/GitSovereign/pull/3
- **Machine-side owner key:** NOT_VERIFIED; no separate cryptographic Machine Owner challenge was performed or claimed.

## Failure and diagnosis

The SSDF workflow performed a native shallow checkout of the exact Git commit but did not initialize Git submodules before running `tests/evidence-ledger.test.js`. The ledger imports `../../vendor/noble-hashes/blake3.js`, which is provided by the repository's `vendor/noble-hashes` Git submodule.

Repository evidence:
- `.gitmodules` maps `vendor/noble-hashes` to `https://github.com/paulmillr/noble-hashes.git`.
- The repository pins the submodule to `c8d739c12a1cde9b4431b3f3115a3fa2282479dc`.
- The regular CI workflow already initializes the submodule and checks that exact pin.
- The failing SSDF workflow did neither. Its checkout therefore left the submodule uninitialized, producing Node.js `MODULE_NOT_FOUND`.

## Authorized scope

Only `.github/workflows/ssdf-enforcement.yml` and this change note were changed, on the existing provider lane. No ledger implementation, BLAKE3 source, test assertions, other provider lane, credentials, permissions, or default branch was changed.

## Before state

- Workflow blob SHA: `0bea7aa46685d541d48551a4a7b4563fa661dadf`
- Workflow did exact-SHA checkout but omitted `git submodule update --init --recursive` and the submodule pin check.
- Supplied SSDF CI log: FAIL — Node.js could not resolve `vendor/noble-hashes/blake3.js`; tests did not execute.

## Applied state

Workflow commit:
- `002cd4b3688fdf394c6150491bf1e8f6b5a5cb64`

New workflow blob SHA:
- `ab1e0082c72b0468c1c3e3c20168a3aa37b06693`

The workflow now has a dedicated fail-closed step immediately after the exact-SHA checkout:
1. Runs `git submodule update --init --recursive`.
2. Reads the checked-out submodule HEAD.
3. Requires exact equality with `c8d739c12a1cde9b4431b3f3115a3fa2282479dc`.
4. Requires `vendor/noble-hashes/blake3.js` to exist.
5. Exits nonzero on any mismatch or missing file.

No hash algorithm substitution or dependency download workaround was introduced.

## Diff summary

Added one workflow step to initialize the pinned BLAKE3 submodule, verify its exact commit, and verify the required module file before the evidence-ledger test step.

## Undo

Only on `provider/openai-lane-v1.0.0`, and only after explicit Human Owner instruction:
1. Restore `.github/workflows/ssdf-enforcement.yml` to its exact pre-change content from blob `0bea7aa46685d541d48551a4a7b4563fa661dadf`.
2. Preserve this change note and Git history; do not force-push or reset shared history.
3. If the workflow has newer edits, stop and reconcile rather than overwriting them.
4. Re-run CI after any rollback; do not infer status from an earlier run.

## Redo

Only after explicit Human Owner instruction:
1. Reapply the exact submodule initialization and pin-verification step recorded in commit `002cd4b3688fdf394c6150491bf1e8f6b5a5cb64`.
2. Preserve all unrelated current workflow changes.
3. Run the SSDF workflow and record the new run and commit identifiers.

## Validation

- GitHub workflow file update on the authorized branch: **PASS** (commit SHA returned by GitHub).
- Change note creation: **PENDING at time of workflow commit**.
- Submodule initialization in an actual GitHub Actions run: **NOT_RUN / PENDING**.
- Submodule pin verification in GitHub Actions: **NOT_RUN / PENDING**.
- BLAKE3 ledger test suite after repair: **NOT_RUN / PENDING**.
- SSDF watchdog tests and execution after repair: **NOT_RUN / PENDING**.
- Main/default branch writes: **NONE**.
- Merge/deployment/provider activation: **NOT AUTHORIZED / NOT PERFORMED**.

The repair addresses the observed checkout defect. It is not marked PASS for runtime validation until GitHub Actions executes the changed workflow successfully.
