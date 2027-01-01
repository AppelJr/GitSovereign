# Change Note — BLAKE3 dependency build and CI repair

- **Change ID:** GS-SSDF-BLAKE3-SUBMODULE-20261209-01
- **Status:** APPLIED — RUNTIME VERIFICATION PENDING
- **Human authorization:** Explicitly accepted and authorized by Human Owner Appel420 / AppelJr in this conversation.
- **GitHub account:** AppelJr only.
- **Repository:** `AppelJr/GitSovereign`
- **Branch:** `provider/openai-lane-v1.0.0`
- **Base:** `main` (read-only; no direct writes)
- **PR:** https://github.com/AppelJr/GitSovereign/pull/3
- **Machine Owner cryptographic challenge:** NOT_VERIFIED. No separate Machine Owner key proof is claimed.

## Observed failure and corrected diagnosis

The original CI error was `MODULE_NOT_FOUND: ../../vendor/noble-hashes/blake3.js`.

The first repair attempt added submodule initialization and checked for a root-level `blake3.js`. Actual GitHub Actions logs disproved the initial assumption that the submodule was simply uninitialized:
- The pinned submodule was successfully cloned and checked out at `c8d739c12a1cde9b4431b3f3115a3fa2282479dc`.
- The pinned upstream tree contains `src/blake3.ts`, `tsconfig.json`, and `package-lock.json`.
- It does **not** contain the generated root-level `blake3.js` file in the Git commit.
- The upstream package manifest exports `./blake3.js`, and its `build` script runs TypeScript compilation to generate that file from `src`.

Therefore the actual defect was an omitted dependency build step, not a missing submodule checkout or an incorrect BLAKE3 algorithm.

## Applied scope

Only these repository files were changed on the authorized branch:
1. `.github/workflows/ci.yml`
2. `.github/workflows/ssdf-enforcement.yml`
3. This change note.

No BLAKE3 source, ledger implementation, hash algorithm, test assertions, provider adapter, credentials, or branch protection settings were changed by this repair. No other provider lane was changed.

## Workflow changes

Both workflows now:
1. Initialize only `vendor/noble-hashes` (the nested ACVP test-vector submodule is not required by the ledger runtime).
2. Verify the exact submodule commit `c8d739c12a1cde9b4431b3f3115a3fa2282479dc`.
3. Verify the pinned source file and lockfile exist.
4. Run `npm ci --prefix vendor/noble-hashes --ignore-scripts --no-audit --no-fund`, using the pinned submodule lockfile.
5. Run the submodule's declared `npm run build` TypeScript build.
6. Require the generated `vendor/noble-hashes/blake3.js` and run `node --check` on it.
7. Only then execute the BLAKE3-512 evidence-ledger tests.

No SHA-256 fallback, local hand-written BLAKE3, placeholder, or test bypass was introduced.

## Commits and exact file identities

Initial incomplete attempt:
- SSDF workflow commit: `002cd4b3688fdf394c6150491bf1e8f6b5a5cb64`
- Its runtime validation failed because the generated JS artifact was absent. This attempt is superseded by the correction below.

Corrective workflow commits:
- CI workflow commit: `acba747df4b73d4eb99eef7a9ed2fde472219a28`
- SSDF workflow commit: `dbc9f2f4481f5d5884415f68ad7a56b3cd559394`

Pre-correction file blob SHAs:
- `.github/workflows/ci.yml`: `0eebae97b2ca8be2f270c5af685108347763edfc`
- `.github/workflows/ssdf-enforcement.yml`: `ab1e0082c72b0468c1c3e3c20168a3aa37b06693`

The latest branch head and new workflow blob SHAs will be read from GitHub after this note update and recorded in the next validation receipt.

## Actual failed-run evidence

On the preceding branch head `abd05633bad77b07ce7693ba50a871bed94e09b3`, GitHub Actions evaluated the PR merge ref `03dfd4b39b20c1183d3259b90b29022e7775f794`:
- SSDF run `48422704681`: FAIL at the generated-file existence check. The source submodule clone and pin checkout succeeded; watchdog and ledger steps were skipped.
- CI run `48422704736`: OpenAI provider tests PASS (8/8); BLAKE3 ledger test FAIL before assertions because generated `blake3.js` did not exist.
- Python CI: PASS.
- Quart App CI: PASS.

These are recorded as failures, not as successful validation.

## Undo

Only with explicit Human Owner instruction:
1. Restore `.github/workflows/ci.yml` to the pre-correction blob `0eebae97b2ca8be2f270c5af685108347763edfc`.
2. Restore `.github/workflows/ssdf-enforcement.yml` to the pre-correction blob `ab1e0082c72b0468c1c3e3c20168a3aa37b06693`.
3. Preserve this note and all Git history; never force-push or reset shared history.
4. If either workflow has subsequent edits, stop and reconcile instead of overwriting.
5. Re-run CI after rollback.

## Redo

Only with explicit Human Owner instruction:
1. Reapply the two workflow changes from commits `acba747df4b73d4eb99eef7a9ed2fde472219a28` and `dbc9f2f4481f5d5884415f68ad7a56b3cd559394`.
2. Preserve unrelated edits.
3. Run both workflows and record their actual run IDs, logs, and results.

## Validation state

- Workflow file updates accepted by GitHub on the authorized branch: **PASS**.
- Source submodule exact pin observed in prior Actions run: **PASS**.
- Source-only diagnosis verified against pinned upstream tree and package manifest: **PASS**.
- Actual `npm ci` plus TypeScript build in Actions after corrective commits: **NOT_RUN / PENDING**.
- Generated BLAKE3 module validation after corrective commits: **NOT_RUN / PENDING**.
- BLAKE3-512 evidence-ledger tests after corrective commits: **NOT_RUN / PENDING**.
- SSDF watchdog tests and policy execution after corrective commits: **NOT_RUN / PENDING**.
- Main/default branch writes: **NONE**.
- Merge, deployment, and provider activation: **NOT PERFORMED**.

Do not mark the repair green until the corrected Actions jobs complete and the ledger tests execute successfully.


## Validation receipt — PR head bd4656eb375f06f6f282fa6f58b869fa9f925a29

GitHub Actions ran against the PR head after the corrective workflow changes:
- CI run `48423336072`: **PASS**. The build step passed, OpenAI provider lane tests passed, and the BLAKE3-512 evidence-ledger test step passed.
- Python CI run `48423336062`: **PASS**.
- Quart App CI run `48423336714`: **PASS**.
- SSDF Enforcement run `48423336089`: **FAIL / POLICY BLOCKED**, not a BLAKE3 failure. Submodule pin verification, TypeScript build, watchdog syntax, four watchdog unit tests, and all twelve evidence-ledger tests passed. The final SSDF policy evaluation returned `SSDF_WATCHDOG_RESULT=BLOCKED` under draft policy `0.1.0-DRAFT`, with required tasks marked `UNPROVEN`, `BLOCKED`, or `NOT_RUN`. The fail-closed workflow correctly exited nonzero.
- BLAKE3 official empty-input digest test: **PASS**.
- BLAKE3-512 output-length assertion: **PASS**.
- Evidence-ledger suite: **12 passed, 0 failed**.
- OpenAI provider suite: **8 passed, 0 failed**.

The BLAKE3 module-resolution defect is resolved and its tests execute successfully. Overall SSDF compliance is not certified; the watchdog's outstanding policy evidence remains a separate blocker. No task states were altered to force a pass.

Latest observed PR state at receipt time:
- PR #3 remains **OPEN** and **NOT MERGED**.
- GitHub reports `mergeable=true` but `mergeable_state=unstable`.
- Main/default branch writes: **NONE**.
- Deployment and provider activation: **NOT PERFORMED**.
