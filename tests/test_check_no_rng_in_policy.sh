#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCANNER="$ROOT/scripts/check_no_rng_in_policy.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

make_fixture() {
  local root="$1"
  for source_root in backend frontend integration scripts; do
    mkdir -p "$root/$source_root"
    printf 'const safe = true;\n' > "$root/$source_root/fixture.js"
  done
}

# backend/policy is intentionally absent: policy authority is external.
# The scanner requires GitSovereign-owned source roots, not that external path.
make_fixture "$TMP/clean"
CLEAN_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP/clean" bash "$SCANNER")"
[[ "$CLEAN_OUTPUT" == *"RNG_SCAN_POLICY_ENGINE=EXTERNAL_NOT_SCANNED"* ]]
[[ "$CLEAN_OUTPUT" == *"RNG_SCAN_RESULT=PASS_NO_NONCRYPTOGRAPHIC_RANDOMNESS_IN_SCOPED_SOURCE"* ]]

printf 'const value = Math.random();\n' > "$TMP/clean/frontend/dashboard.js"
set +e
DETECTED_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP/clean" bash "$SCANNER" 2>&1)"
DETECTED_STATUS=$?
set -e
[[ "$DETECTED_STATUS" -eq 1 ]]
[[ "$DETECTED_OUTPUT" == *"RNG_SCAN_RESULT=FAIL_NONCRYPTOGRAPHIC_RANDOMNESS"* ]]

make_fixture "$TMP/missing"
rm -rf "$TMP/missing/integration"
set +e
MISSING_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP/missing" bash "$SCANNER" 2>&1)"
MISSING_STATUS=$?
set -e
[[ "$MISSING_STATUS" -eq 2 ]]
[[ "$MISSING_OUTPUT" == *"required first-party source root is missing: integration"* ]]

make_fixture "$TMP/empty"
rm -f "$TMP/empty/scripts/fixture.js"
set +e
EMPTY_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP/empty" bash "$SCANNER" 2>&1)"
EMPTY_STATUS=$?
set -e
[[ "$EMPTY_STATUS" -eq 2 ]]
[[ "$EMPTY_OUTPUT" == *"has no scannable source files: scripts"* ]]

printf 'POLICY_RNG_SCANNER_TESTS=PASS scoped_source_clean_detection_missing_and_empty_cases\n'
